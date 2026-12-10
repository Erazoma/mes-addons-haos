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


def _letterbox(image: Image.Image, target_size: tuple[int, int]) -> Image.Image:
    """Resize image preserving aspect ratio, pad with letterbox to fill target_size."""
    target_w, target_h = target_size
    img_w, img_h = image.size

    # Calculate scale to fit within target while preserving aspect ratio
    scale = min(target_w / img_w, target_h / img_h)
    new_w = int(img_w * scale)
    new_h = int(img_h * scale)

    # Resize image
    resized = image.resize((new_w, new_h), Image.LANCZOS)

    # Create new image with target size (filled with a neutral color - matching template background)
    letterboxed = Image.new("RGB", (target_w, target_h), (245, 235, 210))

    # Paste centered
    paste_x = (target_w - new_w) // 2
    paste_y = (target_h - new_h) // 2
    letterboxed.paste(resized, (paste_x, paste_y))

    return letterboxed


def compose_wanted(face_image_path: str, name: str, bounty: int,
                   output_path: str, template_path: Optional[str] = None,
                   apply_vintage: bool = True) -> str:
    template_path = template_path or DEFAULT_TEMPLATE
    if os.path.exists(template_path):
        poster = Image.open(template_path).convert("RGB")
        logger.debug(f"Template chargé depuis {template_path}")
    else:
        # Fallback: créer un template One Piece intégré de haute qualité
        W, H = 1200, 1700
        # Fond parchemin vieilli One Piece
        poster = Image.new("RGB", (W, H), (232, 213, 164))
        draw = ImageDraw.Draw(poster)

        # Bordures décoratives doubles
        draw.rectangle([30, 30, W - 30, H - 30], outline=(139, 69, 19), width=12)
        draw.rectangle([50, 50, W - 50, H - 50], outline=(210, 180, 140), width=4)
        draw.rectangle([70, 70, W - 70, H - 70], outline=(139, 69, 19), width=2)

        # Texture grain parchemin (bruit léger)
        import random
        random.seed(42)
        for _ in range(15000):
            x = random.randint(0, W - 1)
            y = random.randint(0, H - 1)
            c = random.randint(200, 245)
            poster.putpixel((x, y), (c, c - 20, c - 40))

        # Zone photo avec cadre décoratif
        photo_x = int(W * 0.10)
        photo_y = int(H * 0.18)
        photo_w = int(W * 0.80)
        photo_h = int(H * 0.50)
        draw.rectangle([photo_x - 10, photo_y - 10, photo_x + photo_w + 10, photo_y + photo_h + 10],
                       outline=(139, 69, 19), width=6)
        draw.rectangle([photo_x - 5, photo_y - 5, photo_x + photo_w + 5, photo_y + photo_h + 5],
                       outline=(210, 180, 140), width=2)
        draw.rectangle([photo_x, photo_y, photo_x + photo_w, photo_y + photo_h],
                       fill=(245, 235, 210), outline=(139, 69, 19), width=3)

        logger.warning(f"Template non trouvé, utilisation du fallback One Piece intégré")

    W, H = poster.size

    # Photo area (à l'intérieur du cadre du template ou zone par défaut)
    photo_x = int(W * 0.10)
    photo_y = int(H * 0.18)
    photo_w = int(W * 0.80)
    photo_h = int(H * 0.50)

    try:
        face = Image.open(face_image_path).convert("RGB")
        face = ImageOps.exif_transpose(face)
        # Letterbox: resize preserving aspect ratio, pad to fill target area
        face = _letterbox(face, (photo_w, photo_h))
        poster.paste(face, (photo_x, photo_y))
        logger.debug(f"Visage incrusté depuis {face_image_path}")
    except Exception as e:
        logger.error(f"Erreur lors du traitement du visage: {e}")
        raise

    draw = ImageDraw.Draw(poster)

    # WANTED header - typographie imposante
    title_font = _load_font(int(H * 0.10))
    title = "WANTED"
    bbox = draw.textbbox((0, 0), title, font=title_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.02)), title, fill=(139, 0, 0), font=title_font)

    # DEAD OR ALIVE
    sub_font = _load_font(int(H * 0.04))
    sub = "DEAD OR ALIVE"
    bbox = draw.textbbox((0, 0), sub, font=sub_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.125)), sub, fill=(101, 67, 33), font=sub_font)

    # Name below photo
    name_font = _fit_text(draw, name, int(W * 0.85), int(H * 0.06))
    bbox = draw.textbbox((0, 0), name, font=name_font)
    tw = bbox[2] - bbox[0]
    name_y = photo_y + photo_h + int(H * 0.02)
    draw.text(((W - tw) / 2, name_y), name, fill=(30, 20, 10), font=name_font)

    # Bounty amount - style One Piece
    bounty_str = f"{bounty:,}-"
    bounty_font = _load_font(int(H * 0.08))
    bbox = draw.textbbox((0, 0), bounty_str, font=bounty_font)
    tw = bbox[2] - bbox[0]
    draw.text(((W - tw) / 2, int(H * 0.85)), bounty_str, fill=(139, 0, 0), font=bounty_font)

    # Berry symbol
    symbol_font = _load_font(int(H * 0.05))
    draw.text((int(W * 0.10), int(H * 0.85)), "฿", fill=(139, 0, 0), font=symbol_font)

    # Optional vintage look - léger sépia
    if apply_vintage:
        try:
            overlay = Image.new("RGB", poster.size, (160, 120, 60))
            poster = Image.blend(poster, overlay, 0.08)
            logger.debug("Filtre vintage appliqué")
        except Exception as e:
            logger.warning(f"Erreur filtre vintage, ignoré: {e}")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    poster.save(output_path, format="PNG")
    logger.info(f"Affiche générée: {output_path} ({W}x{H})")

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
