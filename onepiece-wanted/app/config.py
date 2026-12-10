import json
import logging
import os
from pathlib import Path
from typing import Any, Dict

# Configuration du logger détaillée
logging.basicConfig(
    level=logging.DEBUG,
    format="[%(asctime)s] %(levelname)s - %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)

DEFAULTS: Dict[str, Any] = {
    "telegram_bot_token": "",
    "allowed_chat_ids": [],
    "ai_provider": "gemini",
    "gemini_api_key": "",
    "openrouter_api_key": "",
    "openrouter_model": "google/gemini-2.0-flash-exp:free",
    "apply_vintage_filter": True,
    "save_folder": "/share/wanted_posters",
    "template_path": "",
    "database_path": "/data/one_piece_wanted.db",
}

def load_config() -> Dict[str, Any]:
    """Charge la configuration depuis /data/options.json (HAOS) ou les valeurs par défaut."""
    cfg_path = Path("/data/options.json")
    logger.debug(f"Chargement de la configuration depuis {cfg_path}")
    if cfg_path.exists():
        try:
            with open(cfg_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            merged = dict(DEFAULTS)
            merged.update(data)
            # Ensure allowed_chat_ids is a list
            if "allowed_chat_ids" in merged:
                if isinstance(merged["allowed_chat_ids"], str):
                    try:
                        merged["allowed_chat_ids"] = json.loads(merged["allowed_chat_ids"])
                    except Exception:
                        # Try comma-separated fallback
                        merged["allowed_chat_ids"] = [cid.strip() for cid in merged["allowed_chat_ids"].split(",") if cid.strip()]
                elif not isinstance(merged["allowed_chat_ids"], list):
                    merged["allowed_chat_ids"] = []
            return merged
        except Exception as e:
            logger.error(f"Erreur lecture options.json : {e}")
    logger.debug("Pas de fichier options.json, utilisation des variables d'environnement")
    env_map = {
        "TELEGRAM_BOT_TOKEN": "telegram_bot_token",
        "ALLOWED_CHAT_IDS": "allowed_chat_ids",
        "AI_PROVIDER": "ai_provider",
        "GEMINI_API_KEY": "gemini_api_key",
        "OPENROUTER_API_KEY": "openrouter_api_key",
        "OPENROUTER_MODEL": "openrouter_model",
        "APPLY_VINTAGE_FILTER": "apply_vintage_filter",
        "SAVE_FOLDER": "save_folder",
        "DATABASE_PATH": "database_path",
    }
    result = dict(DEFAULTS)
    for env_key, cfg_key in env_map.items():
        if env_key in os.environ:
            val = os.environ[env_key]
            if cfg_key == "allowed_chat_ids":
                try:
                    result[cfg_key] = json.loads(val)
                except Exception:
                    result[cfg_key] = [cid.strip() for cid in val.split(",") if cid.strip()]
            elif cfg_key == "apply_vintage_filter":
                result[cfg_key] = val.lower() in ("1", "true", "yes", "on")
            else:
                result[cfg_key] = val
    return result


