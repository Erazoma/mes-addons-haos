import os
import logging
from typing import Any, Dict

from telegram import Update, InputFile
from telegram.ext import Application, CommandHandler, MessageHandler, ContextTypes, filters

from .config import load_config
from .ai_analyzer import analyze_bounty
from .face_engine import detect_faces, crop_face
from .composer import compose_wanted
from .database import init_db, save_generation

logger = logging.getLogger(__name__)

CONFIG = load_config()
SAVE_FOLDER = CONFIG.get("save_folder", "/share/wanted_posters")


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🏴‍☠️ Bienvenue, pirate !\n"
        "Envoie-moi une photo avec le nom du pirate en légende (caption) "
        "pour générer son affiche WANTED One Piece.\n"
        "Exemple de légende : Alexis \"Le Furtif\""
    )


async def photo_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    chat_id = str(message.chat_id)

    # Filter by allowed_chat_ids if configured
    allowed_raw = CONFIG.get("allowed_chat_ids", [])
    if isinstance(allowed_raw, str):
        allowed = [x.strip() for x in allowed_raw.split(",") if x.strip()]
    else:
        allowed = allowed_raw or []
    if allowed and chat_id not in allowed:
        await message.reply_text("Accès refusé.")
        return

    name = (message.caption or "").strip() or "Pirate Inconnu"

    # Download photo
    photo = message.photo[-1]
    file = await context.bot.get_file(photo.file_id)
    photo_bytes = await file.download_as_bytearray()

    await message.reply_text("🕵️‍♂️ Analyse du pirate par le QG de la Marine en cours...")

    # IA analysis
    ai_result = analyze_bounty(bytes(photo_bytes), name, CONFIG)
    bounty = ai_result.get("bounty_amount", 100)
    epithet = ai_result.get("epithet", "Pirate")
    crime = ai_result.get("crime_motive", "Non répertorié")

    # Save input photo temporarily
    face_path = os.path.join(SAVE_FOLDER, f"input_{chat_id}_{name.replace(' ', '_')}.png")
    os.makedirs(SAVE_FOLDER, exist_ok=True)
    with open(face_path, "wb") as f:
        f.write(bytes(photo_bytes))

    # Compose poster
    poster_path = os.path.join(SAVE_FOLDER, f"wanted_{chat_id}_{name.replace(' ', '_')}.png")
    try:
        compose_wanted(face_path, name, bounty, poster_path,
                       template_path=CONFIG.get("template_path", ""),
                       apply_vintage=CONFIG.get("apply_vintage_filter", True))
    except Exception as e:
        logger.error(f"Composer error: {e}")
        await message.reply_text(f"Erreur lors de la création de l'affiche: {e}")
        return

    # Save DB
    try:
        init_db(CONFIG)
        save_generation(chat_id, name, bounty, epithet, crime, face_path, poster_path, "done", CONFIG)
    except Exception as e:
        logger.error(f"DB error: {e}")

    caption = (
        f"🏴‍☠️ AFFICHE WANTED - One Piece\n\n"
        f"Nom : {name} {epithet}\n"
        f"Prime : {bounty:,} Berrys\n"
        f"Motif : {crime}"
    )

    # Send photo + document with error handling
    try:
        # Verify file exists and is readable
        if not os.path.exists(poster_path):
            raise FileNotFoundError(f"Fichier affiche introuvable: {poster_path}")
        
        file_size = os.path.getsize(poster_path)
        logger.info(f"Envoi de l'affiche: {poster_path} ({file_size} bytes)")
        
        # Read file content as bytes
        with open(poster_path, "rb") as f:
            file_bytes = f.read()
        
        # Send as photo (with caption)
        await message.reply_photo(InputFile(file_bytes, filename=f"wanted_{name.replace(' ', '_')}.png"), caption=caption)
        # Send as document (full quality)
        await message.reply_document(InputFile(file_bytes, filename=f"wanted_{name.replace(' ', '_')}.png"))
        
    except Exception as e:
        logger.error(f"Erreur envoi Telegram: {e}")
        # Try sending as document only if photo failed
        try:
            with open(poster_path, "rb") as f:
                file_bytes = f.read()
            await message.reply_document(InputFile(file_bytes, filename=f"wanted_{name.replace(' ', '_')}.png"), caption=caption)
        except Exception as e2:
            logger.error(f"Échec envoi document: {e2}")
            await message.reply_text(f"❌ Erreur lors de l'envoi de l'affiche: {e}")
        return

    await message.reply_text("💾 L'affiche a été sauvegardée dans le dossier partagé HAOS.")


def build_application() -> Application:
    token = CONFIG.get("telegram_bot_token", "")
    logger.info(f"Construction de l'application Telegram avec le token : {token[:10] if token else 'vide'}...")
    application = Application.builder().token(token).build()
    
    # Register handlers
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.PHOTO, photo_handler))
    
    return application
