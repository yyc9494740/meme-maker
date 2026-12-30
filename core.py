"""表情包渲染引擎：内置模板绘制 + 文字叠加"""
import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from config import Config

W, H = 640, 640


def find_font():
    for p in Config.FONT_CANDIDATES:
        if Path(p).exists():
            return p
    raise RuntimeError("未找到可用字体，请安装中文字体（如 fonts-wqy-microhei）")


FONT_PATH = find_font()


def get_font(size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(FONT_PATH, size, index=0)
    except TypeError:
        return ImageFont.truetype(FONT_PATH, size)


def wrap_text(text: str, font, max_width: int):
    """按像素宽度逐字换行（适配中文，无空格分词）"""
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if font.getlength(cur + ch) <= max_width:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines or [""]


def _draw_block(draw, text, font, y, color, stroke_color, stroke_w, max_width, line_gap=6):
    lines = wrap_text(text, font, max_width)
    asc, desc = font.getmetrics()
    lh = asc + desc
    for ln in lines:
        draw.text((W // 2, y), ln, font=font, fill=color,
                  stroke_width=stroke_w, stroke_fill=stroke_color, anchor="ma")
        y += lh + line_gap
    return y


def overlay_text(img: Image.Image, top="", bottom="", center="",
                 font_size=64, color="#FFFFFF", outline="#000000") -> Image.Image:
    img = img.convert("RGB")
    draw = ImageDraw.Draw(img)
    font = get_font(font_size)
    sw = max(2, font_size // 14)
    margin = 16
    max_w = W - margin * 2

    if top:
        _draw_block(draw, top, font, margin, color, outline, sw, max_w)

    if bottom:
        lines = wrap_text(bottom, font, max_w)
        asc, desc = font.getmetrics()
        lh = asc + desc
        y = H - margin - len(lines) * (lh + 6)
        _draw_block(draw, bottom, font, y, color, outline, sw, max_w)

    if center:
        lines = wrap_text(center, font, max_w)
        asc, desc = font.getmetrics()
        total = len(lines) * (asc + desc + 6)
        y = (H - total) // 2
        _draw_block(draw, center, font, y, color, outline, sw, max_w)

    return img


# ---------------- 内置模板 ----------------

def _canvas(bg="#FFFFFF"):
    return Image.new("RGB", (W, H), bg)


def _face(img, face_color, eyes="dots", mouth="smile", brows=None,
          tears=False, sunglasses=False, blush=False):
    d = ImageDraw.Draw(img)
    cx, cy, r = W // 2, H // 2, 240
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=face_color,
              outline="#222222", width=8)
    ex1, ex2 = cx - 90, cx + 90
    ey = cy - 60
    if sunglasses:
        d.rounded_rectangle([ex1 - 55, ey - 35, ex1 + 55, ey + 35], radius=18, fill="#111111")
        d.rounded_rectangle([ex2 - 55, ey - 35, ex2 + 55, ey + 35], radius=18, fill="#111111")
        d.line([ex1 + 55, ey, ex2 - 55, ey], fill="#111111", width=10)
    elif eyes == "dots":
        for ex in (ex1, ex2):
            d.ellipse([ex - 22, ey - 22, ex + 22, ey + 22], fill="#222222")
    elif eyes == "closed":
        for ex in (ex1, ex2):
            d.arc([ex - 30, ey - 20, ex + 30, ey + 30], 200, 340, fill="#222222", width=10)
    elif eyes == "wide":
        for ex in (ex1, ex2):
            d.ellipse([ex - 34, ey - 34, ex + 34, ey + 34], fill="#FFFFFF", outline="#222222", width=6)
            d.ellipse([ex - 14, ey - 14, ex + 14, ey + 14], fill="#222222")

    if brows == "angry":
        d.line([ex1 - 45, ey - 65, ex1 + 35, ey - 40], fill="#222222", width=14)
        d.line([ex2 + 45, ey - 65, ex2 - 35, ey - 40], fill="#222222", width=14)
    elif brows == "worried":
        d.line([ex1 - 45, ey - 45, ex1 + 35, ey - 65], fill="#222222", width=14)
        d.line([ex2 + 45, ey - 45, ex2 - 35, ey - 65], fill="#222222", width=14)

    my = cy + 90
    if mouth == "smile":
        d.arc([cx - 110, my - 60, cx + 110, my + 70], 20, 160, fill="#222222", width=14)
    elif mouth == "flat":
        d.line([cx - 80, my + 10, cx + 80, my + 10], fill="#222222", width=14)
    elif mouth == "frown":
        d.arc([cx - 100, my - 40, cx + 100, my + 90], 200, 340, fill="#222222", width=14)
    elif mouth == "open":
        d.ellipse([cx - 60, my - 30, cx + 60, my + 60], fill="#222222")
    elif mouth == "grin":
        d.pieslice([cx - 110, my - 70, cx + 110, my + 70], 20, 160, fill="#222222")
        d.rectangle([cx - 90, my - 12, cx + 90, my + 8], fill="#FFFFFF")

    if tears:
        for ex in (ex1, ex2):
            d.ellipse([ex - 12, ey + 40, ex + 12, ey + 90], fill="#7EC8E3")
    if blush:
        for ex in (ex1 - 20, ex2 + 20):
            d.ellipse([ex - 35, ey + 45, ex + 35, ey + 80], fill="#F4A7B9")
    return img


def tpl_smile():
    return _face(_canvas("#FFF7E6"), "#FFD93D", eyes="dots", mouth="grin")


def tpl_cool():
    return _face(_canvas("#EAF6FF"), "#FFD93D", mouth="smile", sunglasses=True)


def tpl_angry():
    return _face(_canvas("#FFECEC"), "#FF6B6B", eyes="wide", mouth="open", brows="angry")


def tpl_cry():
    return _face(_canvas("#EFF6FF"), "#9BB8E8", eyes="closed", mouth="frown", tears=True)


def tpl_flat():
    return _face(_canvas("#F5F5F5"), "#E8E8E8", eyes="dots", mouth="flat", brows="worried")


def tpl_happy_blush():
    return _face(_canvas("#FFF0F5"), "#FFC94D", eyes="closed", mouth="grin", blush=True)


def tpl_gradient():
    img = Image.new("RGB", (1, H))
    top, bot = (94, 78, 222), (240, 96, 149)
    px = img.load()
    for y in range(H):
        t = y / (H - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    return img.resize((W, H))


def tpl_blank():
    return _canvas("#FFFFFF")


TEMPLATES = {
    "smile": ("笑脸", tpl_smile),
    "cool": ("酷", tpl_cool),
    "angry": ("生气", tpl_angry),
    "cry": ("哭哭", tpl_cry),
    "flat": ("无语", tpl_flat),
    "blush": ("害羞", tpl_happy_blush),
    "gradient": ("渐变", tpl_gradient),
    "blank": ("空白", tpl_blank),
}


def render_template(name: str) -> Image.Image:
    fn = TEMPLATES.get(name, tpl_blank)[1]
    return fn()


def text_meme(text: str, bg="#111318", color="#FFFFFF", font_size=88):
    img = _canvas(bg)
    font = get_font(font_size)
    draw = ImageDraw.Draw(img)
    lines = wrap_text(text, font, W - 60)
    asc, desc = font.getmetrics()
    total = len(lines) * (asc + desc + 10)
    y = (H - total) // 2
    for ln in lines:
        draw.text((W // 2, y), ln, font=font, fill=color)
        y += asc + desc + 10
    return img
