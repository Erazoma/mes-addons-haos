import os
from typing import Optional

from PIL import Image, ImageDraw, ImageFont, ImageOps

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
    else:
        # Fallback: create a parchment-like template
        W, H = 1200, 1700
        poster = Image.new("RGB", (W, H), (222, 200, 160))
        draw = ImageDraw.Draw(poster)
        draw.rectangle([20, 20, W - 20, H - 20], outline=(80, 50, 30), width=8)
        draw.rectangle([40, 40, W - 40, H - 40], outline=(120, 80, 50), width=3)

    W, H = poster.size

    # Photo area (inside the poster frame)
    photo_x = int(W * 0.15)
    photo_y = int(H * 0.18)
    photo_w = int(W * 0.70)
    photo_h = int(H * 0.50)

    face = Image.open(face_image_path).convert("RGB")
    face = ImageOps.exif_transpose(face)
    face = ImageOps.fit(face, (photo_w, photo_h) , method=Image.LANCZOS)
    poster.paste(face, (photo_x, photo_y))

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

    # Optional vintage look
    if apply_vintage:
        overlay = Image.new("RGBA", poster.size, (120, 90, 50, 20))
        poster = Image.alpha_composite(poster.convert("RGBA"), overlay).convert("RGB")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    poster.save(output_path, format="PNG", quality=95)
    return output_path
