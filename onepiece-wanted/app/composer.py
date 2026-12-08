import os
import logging
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

logger = logging.getLogger(__name__)

DEFAULT_TEMPLATE = os.path.join(os.path.dirname(__file__), "..", "assets", "templates", "wanted_template.png")

def _load_font(size: int) -> ImageFont.ImageFont:
    candidates = [
        os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "onepiece_font.ttf"),
        os.path.join(os.path.dirname(__file__), "..", "assets", "fonts", "bounty_font.ttf"),
        "C:\\Windows\\Fonts\\timesbd.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf",
    ]
    for path in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue
    return ImageFont.load_default()

def _fit_text(draw: ImageDraw.ImageDraw, text: str, max_width: int, start_size: int) -> ImageFont.ImageFont:
    size = start_size
    while size > 12:
        font = _load_font(size)
        bbox = draw.textbbox((0, 0), text, font=font)
        if (bbox[2] - bbox[0]) <= max_width:
            return font
        size -= 4
    return _load_font(12)

def compose_wanted(face_image_path: str, name: str, bounty: int,
                   output_path: str, template_path: Optional[str] = None,
                   apply_vintage: bool = True) -> str:
    template_path = template_path or DEFAULT_TEMPLATE
    if os.path.exists(template_path):
        poster = Image.open(template_path).convert("RGB")
        logger.debug(f"Template chargé depuis {template_path}")
    else:
        # Fallback: create a parchment-like template
        W, H = 1200, 1700
        poster = Image.new("RGB", (W, H), (222, 200, 160))
        draw = ImageDraw.Draw(poster)
        draw.rectangle([20, 20, W - 20, H - 20], outline=(80, 50, 30), width=8)
        draw.rectangle([40, 40, W - 40, H - 40], outline=(120, 80, 50), width=3)
        logger.warning(f"Template non trouvé, utilisation du fallback par défaut")

    W, H = poster.size

    # Photo area (inside the poster frame)
    photo_x = int(W * 0.15)
    photo_y = int(H * 0.18)
    photo_w = int(W * 0.70)
    photo_h = int(H * 0.50)

    try:
        face = Image.open(face_image_path).convert("RGB")
        face = ImageOps.exif_transpose(face)
        face = ImageOps.fit(face, (photo_w, photo_h), method=Image.LANCZOS)
        poster.paste(face, (photo_x, photo_y))
        logger.debug(f"Visage incrusté depuis {face_image_path}")
    except Exception as e:
        logger.error(f"Erreur lors du traitement du visage: {e}")
        raise

    draw = ImageDraw.Draw(poster)

    # WANTED header
    title_font = _load_font(int(H * 0.10))
    title = "WANTED"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.03)), title, fill=(90, 20, 20), font=title_font)

    # DEAD OR ALIVE
    sub_font = _load_font(int(H * 0.035))
    sub = "DEAD OR ALIVE"
    bbox = draw.textbbox((0, 0), sub, font=sub_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.14)), sub, fill=(60, 30, 20), font=sub_font)

    # Name below photo
    name_font = _fit_text(draw, name, int(W * 0.85), int(H * 0.065))
    bbox = draw.textbbox((0, 0), name, font=name_font)
    tw = bbox[2] - bbox[0]
    name_y = photo_y + photo_h + int(H * 0.02)
    draw.text(((W - tw) / 2, name_y), name, fill=(30, 20, 10), font=name_font)

    # Bounty amount
    bounty_str = f"{bounty:,}-"
    bounty_font = _load_font(int(H * 0.075))
    bbox = draw.textbbox((0, 0), bounty_str, font=bounty_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.86)), bounty_str, fill=(110, 20, 20), font=bounty_font)

    # Berry symbol
    symbol_font = _load_font(int(H * 0.045))
    draw.text((int(W * 0.13), int(H * 0.86)), "฿", fill=(110, 20, 20), font=symbol_font)

    # Optional vintage look - FIX: use Image.blend instead of alpha_composite
    if apply_vintage:
        try:
            # Create vintage overlay as RGB to avoid alpha_composite issues
            overlay = Image.new("RGB", poster.size, (120, 90, 50))
            # Blend with 15% opacity
            poster = Image.blend(poster, overlay, 0.15)
            logger.debug("Filtre vintage appliqué")
        except Exception as e:
            logger.warning(f"Erreur filtre vintage, ignoré: {e}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    # Save as PNG without quality parameter (PNG is lossless)
    poster.save(output_path, format="PNG")
    logger.info(f"Affiche générée: {output_path} ({W}x{H})")
    
    # Verify the file exists and is valid
    if os.path.exists(output_path):
        try:
            with Image.open(output_path) as img:
                img.verify()
            logger.debug("Fichier PNG validé")
        except Exception as e:
            logger.error(f"Fichier PNG invalide: {e}")
            raise
    else:
        logger.error(f"Fichier non créé: {output_path}")
        raise FileNotFoundError(f"Fichier non créé: {output_path}")
    
    return output_path
