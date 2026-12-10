import base64
import json
import random
import time
from typing import Any, Dict

import httpx
import logging
logger = logging.getLogger(__name__)



# Offline humor fallback data
_EPITHETS = [
    "Le Dévoreur de Goûters",
    "Le Furtif des Chaussettes Dépareillées",
    "Le Terreur des Files d'Attente",
    "Le Pirate du Dimanche",
    "Le Roi des Siestes Volées",
    "L'Insaisissable Chasseur de Promos",
    "Le Fléau des Derniers Morceaux de Pizza",
    "Le Fantôme du Frigo",
    "Le Grand Stratège du Canapé",
    "L'Empereur des Toasts Brûlés",
]

_CRIMES = [
    "Recherché pour avoir vidé le frigo en pleine nuit sans laisser de trace.",
    "Accusé d'avoir volé la dernière part de gâteau et nié avec un sourire inquiétant.",
    "Coupable d'avoir monopolisé la télécommande pendant un marathon de séries.",
    "Recherché pour avoir ri trop fort à un meme pendant une réunion de la Marine.",
    "Accusé d'avoir commandé un dessert et refusé de partager.",
    "Coupable d'avoir mis de la musique entraînante à 3 heures du matin.",
    "Recherché pour avoir dit 'juste cinq minutes' et dormi trois heures.",
    "Accusé d'avoir mangé les fraises du capitaine sans autorisation.",
    "Coupable d'avoir volé une chaise au QG de la Marine pour s'asseoir au soleil.",
    "Recherché pour avoir défié un amiral à un duel de roche-papier-ciseaux et gagné par triche.",
]

def _offline_analysis(name: str) -> Dict[str, Any]:
    epithet = random.choice(_EPITHETS)
    crime = random.choice(_CRIMES)
    bounty = random.choice([
        100, 500, 1000, 5_000, 10_000, 50_000,
        150_000, 300_000, 500_000, 1_000_000, 3_000_000, 10_000_000,
        30_000_000, 50_000_000, 100_000_000, 500_000_000,
    ])
    return {
        "bounty_amount": bounty,
        "epithet": epithet,
        "crime_motive": crime,
        "name": name,
        "source": "offline",
    }

def _build_prompt(name: str) -> str:
    return (
        f"Tu es un officier du QG de la Marine dans l'univers One Piece. "
        f"On te fournit une photo et un nom. Analyse la photo (expression, style, "
        f"vibe) et le nom pour inventer une prime de recherche (bounty) humoristique "
        f"et un motif d'accusation absurde mais crédible dans l'univers One Piece. "
        f"Le montant doit être un entier en Berrys entre 50 et 5 000 000 000. "
        f"Réponds STRICTEMENT en JSON valide avec les clés: "
        f'"bounty_amount" (entier), "epithet" (surnom court), "crime_motive" (phrase). '
        f"Le nom du pirate est: {name!r}."
    )

def analyze_bounty(image_bytes: bytes, name: str, config: Dict[str, Any],
                   max_retries: int = 4) -> Dict[str, Any]:
    provider = config.get("ai_provider", "gemini")
    if provider == "offline":
        return _offline_analysis(name)

    image_b64 = base64.b64encode(image_bytes).decode("utf-8")
    attempt = 0
    last_error = None

    while attempt < max_retries:
        try:
            if provider == "gemini":
                key = config.get("gemini_api_key", "").strip()
                if not key:
                    return _offline_analysis(name)
                result = _call_gemini(image_b64, name, key)
            elif provider == "openrouter":
                key = config.get("openrouter_api_key", "").strip()
                if not key:
                    return _offline_analysis(name)
                model = config.get("openrouter_model", "google/gemini-2.0-flash-exp:free")
                result = _call_openrouter(image_b64, name, key, model)
            else:
                return _offline_analysis(name)

            if result.get("bounty_amount") and result.get("epithet") and result.get("crime_motive"):
                result["name"] = name
                result["source"] = provider
                return result
            last_error = "Réponse IA incomplète"
        except httpx.HTTPStatusError as e:
            last_error = f"HTTP {e.response.status_code}"
            if e.response.status_code == 429:
                wait = min(60, 5 * (2 ** attempt))
                time.sleep(wait)
            elif e.response.status_code in (401, 403):
                break
        except Exception as e:
            last_error = str(e)

        attempt += 1
        if attempt < max_retries:
            time.sleep(min(30, 2 ** attempt))

    result = _offline_analysis(name)
    result["error"] = last_error
    return result
def _extract_json(text: str) -> Dict[str, Any]:
    text = text.strip()
    if text.startswith("`"):
        text = text.strip("`")
        if text.startswith("json"):
            text = text[4:]
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end != -1 and end > start:
        text = text[start:end + 1]
    try:
        data = json.loads(text)
    except Exception:
        return {}
    if not isinstance(data, dict):
        return {}
    out = {}
    if isinstance(data.get("bounty_amount"), (int, float)):
        out["bounty_amount"] = int(data["bounty_amount"])
    if isinstance(data.get("epithet"), str):
        out["epithet"] = data["epithet"]
    if isinstance(data.get("crime_motive"), str):
        out["crime_motive"] = data["crime_motive"]
    return out

def _call_gemini(image_b64: str, name: str, api_key: str) -> Dict[str, Any]:
    # Utiliser le nom de modèle actuel (gemini-1.5-flash-latest ou gemini-1.5-flash-002)
    url = (
        "https://generativelanguage.googleapis.com/v1beta/models/"
        f"gemini-1.5-flash-latest:generateContent?key={api_key}"
    )
    payload = {
        "contents": [{
            "parts": [
                {"text": _build_prompt(name)},
                {"inline_data": {"mime_type": "image/jpeg", "data": image_b64}},
            ]
        }],
        "generationConfig": {"temperature": 0.9, "maxOutputTokens": 512},
    }
    with httpx.Client(timeout=60) as client:
        r = client.post(url, json=payload)
        # Log détaillé en cas d'erreur
        if r.status_code != 200:
            logger.error(f"Gemini API error {r.status_code}: {r.text}")
        r.raise_for_status()
        data = r.json()
    text = ""
    for cand in data.get("candidates", []):
        for part in cand.get("content", {}).get("parts", []):
            if "text" in part:
                text += part["text"]
    return _extract_json(text)

def _call_openrouter(image_b64: str, name: str, api_key: str, model: str) -> Dict[str, Any]:
    url = "https://openrouter.ai/api/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "text", "text": _build_prompt(name)},
                {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{image_b64}"}},
            ],
        }],
        "temperature": 0.9,
        "max_tokens": 512,
    }
    with httpx.Client(timeout=90) as client:
        r = client.post(url, headers=headers, json=payload)
        r.raise_for_status()
        data = r.json()
    text = data["choices"][0]["message"]["content"]
    return _extract_json(text)
