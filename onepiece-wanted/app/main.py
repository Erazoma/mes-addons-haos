import asyncio
import logging
import os
import tempfile
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File
from fastapi.responses import HTMLResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from .config import load_config, logger
from .database import init_db, get_history
from .telegram_handler import build_application
from .face_engine import detect_faces

# Global variable to hold the telegram application
telegram_app = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestion du cycle de vie : démarrage DB + bot Telegram (si token) + serveur web."""
    global telegram_app
    
    # Initialisation de la base de données
    init_db()
    logger.info("Base de données initialisée")
    
    # Construction et démarrage du bot Telegram seulement si token fourni
    config = load_config()
    
    # Masquer les clés dans les logs
    safe_config = config.copy()
    for key in ["telegram_bot_token", "gemini_api_key", "openrouter_api_key"]:
        if safe_config.get(key):
            safe_config[key] = "********"
    logger.info(f"Configuration chargée (clés masquées) : {safe_config}")
    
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


# Récupération de l'historique des affiches
@app.get("/api/history")
async def api_history():
    history = get_history()
    return {"generations": history, "count": len(history)}


# Endpoint de détection de visage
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
