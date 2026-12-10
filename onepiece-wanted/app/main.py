import asyncio
import logging
import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from .config import load_config, logger
from .database import init_db, get_history, save_generation
from .telegram_handler import build_application
from .face_engine import detect_faces

# Global variable to hold the telegram application
telegram_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie : démarrage DB + bot Telegram (si token) + serveur web."""
    global telegram_app

    # Construction et démarrage du bot Telegram seulement si token fourni
    config = load_config()

    # Masquer les clés dans les logs
    safe_config = config.copy()
    for key in ["telegram_bot_token", "gemini_api_key", "openrouter_api_key"]:
        if safe_config.get(key):
            safe_config[key] = "********"
    logger.info(f"Configuration chargée (clés masquées) : {safe_config}")

    # Initialisation de la base de données
    init_db(config)
    logger.info("Base de données initialisée")

    token = config.get("telegram_bot_token", "")
    if token and token.strip():
        telegram_app = build_application()
        await telegram_app.initialize()
        await telegram_app.start()
        await telegram_app.updater.start_polling()
        logger.info("Bot Telegram démarré (polling)")
    else:
        logger.warning("Aucun token Telegram fourni - bot non démarré (mode interface web uniquement)")

    yield

    # Arrêt propre
    logger.info("Arrêt de l'addon...")
    if telegram_app:
        await telegram_app.updater.stop()
        await telegram_app.stop()
        await telegram_app.shutdown()


app = FastAPI(title="One Piece Wanted Poster Generator", lifespan=lifespan)

# Dossier web
web_dir = os.path.join(os.path.dirname(__file__), "..", "web")
static_dir = os.path.join(web_dir, "static")
templates_dir = os.path.join(web_dir, "templates")

if os.path.exists(static_dir):
    app.mount("/static", StaticFiles(directory=static_dir), name="static")
    logger.info(f"Statiques servis depuis {static_dir}")


# Page d'accueil de l'interface Ingress HAOS
@app.get("/", response_class=HTMLResponse)
async def home_page():
    index_path = os.path.join(templates_dir, "index.html")
    if os.path.exists(index_path):
        with open(index_path, "r", encoding="utf-8") as f:
            return HTMLResponse(content=f.read())
    return HTMLResponse(content="<h1>One Piece Wanted Poster Generator</h1><p>Add-on opérationnel !</p>")


# Récupération de l'historique des affiches (avec fix Ingress root_path)
@app.get("/api/history")
async def api_history():
    try:
        config = load_config()
        from .database import get_db_path
        db_path = get_db_path(config)
        logger.info(f"Demande d'historique - DB utilisée: {db_path}")

        if not db_path.exists():
            logger.warning(f"DB non trouvée à {db_path}, tentative d'initialisation")
            init_db(config)

        history = get_history(config)
        logger.info(f"Historique récupéré: {len(history)} génération(s)")

        # Convertir les chemins pour le client (supprimer le préfixe /share/wanted_posters/)
        safe_history = []
        for gen in history:
            safe_gen = dict(gen)
            if gen.get('poster_path'):
                safe_gen['poster_filename'] = os.path.basename(gen['poster_path'])
                safe_gen['poster_url'] = f"/api/posters/{os.path.basename(gen['poster_path'])}"
            safe_history.append(safe_gen)

        return {"generations": safe_history, "count": len(history)}
    except Exception as e:
        logger.exception(f"Erreur lors de la récupération de l'historique: {e}")
        return {"generations": [], "count": 0, "error": str(e)}


# Upload de template personnalisé via l'interface web
@app.post("/api/upload_template")
async def upload_template(template: UploadFile = File(...)):
    config = load_config()
    save_folder = config.get("save_folder", "/share/wanted_posters")
    os.makedirs(save_folder, exist_ok=True)
    
    # Accepter PNG, JPG, WEBP
    if template.content_type not in ["image/png", "image/jpeg", "image/jpg", "image/webp"]:
        return {"error": f"Format non supporté: {template.content_type}. Utilisez PNG, JPG ou WEBP."}
    
    contents = await template.read()
    # Nom de fichier propre
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in template.filename)
    template_path = os.path.join(save_folder, f"template_{safe_name}")
    
    with open(template_path, "wb") as f:
        f.write(contents)
    
    logger.info(f"Template uploadé: {template_path} ({len(contents)} bytes)")
    return {
        "message": f"Template '{safe_name}' uploadé avec succès",
        "path": template_path,
        "filename": safe_name,
        "size": len(contents)
    }


# Liste des templates disponibles
@app.get("/api/templates")
async def list_templates():
    config = load_config()
    save_folder = config.get("save_folder", "/share/wanted_posters")
    templates = []
    if os.path.exists(save_folder):
        for fname in os.listdir(save_folder):
            if fname.lower().startswith("template_") and fname.lower().endswith((".png", ".jpg", ".jpeg", ".webp")):
                fpath = os.path.join(save_folder, fname)
                templates.append({
                    "filename": fname,
                    "path": fpath,
                    "size": os.path.getsize(fpath),
                    "url": f"/api/posters/{fname}"
                })
    return {"templates": templates, "count": len(templates)}


# Servir les affiches et templates générés
@app.get("/api/posters/{filename}")
async def serve_poster(filename: str):
    config = load_config()
    save_folder = config.get("save_folder", "/share/wanted_posters")
    # Sécurité: empêcher traversal
    safe_filename = os.path.basename(filename)
    file_path = os.path.join(save_folder, safe_filename)
    
    if not os.path.exists(file_path):
        return {"error": "Fichier non trouvé"}
    
    # Déterminer le type MIME
    ext = os.path.splitext(safe_filename)[1].lower()
    media_type = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp"
    }.get(ext, "application/octet-stream")
    
    return FileResponse(file_path, media_type=media_type)


# Endpoint de génération manuelle depuis l'interface web
@app.post("/api/generate_web")
async def generate_web(image: UploadFile = File(...), name: str = Form("")):
    config = load_config()
    save_folder = config.get("save_folder", "/share/wanted_posters")
    os.makedirs(save_folder, exist_ok=True)
    contents = await image.read()
    import tempfile
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name
    try:
        from .composer import compose_wanted
        from .ai_analyzer import analyze_bounty
        pirate_name = name.strip() or "Pirate Inconnu"
        ai_result = analyze_bounty(contents, pirate_name, config)
        bounty = ai_result.get("bounty_amount", 100)
        epithet = ai_result.get("epithet", "Pirate")
        crime = ai_result.get("crime_motive", "Non répertorié")
        template_path = config.get("template_path", "")
        poster_path = os.path.join(save_folder, f"web_{os.urandom(8).hex()}.png")
        compose_wanted(tmp_path, pirate_name, bounty, poster_path, template_path=template_path if template_path else None, apply_vintage=config.get("apply_vintage_filter", True))
        init_db(config)
        save_generation("web", pirate_name, bounty, epithet, crime, tmp_path, poster_path, "done", config)
        poster_filename = os.path.basename(poster_path)
        return {"status": "success", "name": pirate_name, "bounty_amount": bounty, "epithet": epithet, "crime_motive": crime, "poster_url": f"/api/posters/{poster_filename}", "poster_path": poster_path}
    except Exception as e:
        logger.error(f"Erreur génération web: {e}")
        return {"error": str(e)}
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


@app.post("/detect_faces")
async def detect_faces_api(image: UploadFile = File(...)):
    contents = await image.read()
    with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tmp:
        tmp.write(contents)
        tmp_path = tmp.name
    try:
        boxes = detect_faces(tmp_path)
    finally:
        os.remove(tmp_path)
    logger.debug(f"Détecté {len(boxes)} visages dans l'image uploadée")
    return {"faces": boxes, "count": len(boxes)}


# Health check endpoint
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "onepiece-wanted"}


if __name__ == "__main__":
    uvicorn.run("app.main:app", host="0.0.0.0", port=8099, log_level="debug")
