"""表情包渲染引擎：内置模板绘制 + 文字叠加 + 滤镜 + 多图拼接 / GIF / 贴纸导出"""
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps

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


def _draw_block(draw, text, font, y, cx, color, stroke_color, stroke_w, max_width, line_gap=6):
    lines = wrap_text(text, font, max_width)
    asc, desc = font.getmetrics()
    lh = asc + desc
    for ln in lines:
        draw.text((cx, y), ln, font=font, fill=color,
                  stroke_width=stroke_w, stroke_fill=stroke_color, anchor="ma")
        y += lh + line_gap
    return y


def overlay_text(img: Image.Image, top="", bottom="", center="",
                 font_size=64, color="#FFFFFF", outline="#000000") -> Image.Image:
    """按图片自身尺寸叠加文字（任意尺寸图片均可居中排版）"""
    img = img.convert("RGB")
    w, h = img.size
    draw = ImageDraw.Draw(img)
    font = get_font(font_size)
    sw = max(2, font_size // 14)
    margin = max(8, int(w * 0.025))
    max_w = w - margin * 2
    cx = w // 2
    asc, desc = font.getmetrics()
    lh = asc + desc + 6

    if top:
        _draw_block(draw, top, font, margin, cx, color, outline, sw, max_w)

    if bottom:
        n = len(wrap_text(bottom, font, max_w))
        _draw_block(draw, bottom, font, h - margin - n * lh, cx, color, outline, sw, max_w)

    if center:
        n = len(wrap_text(center, font, max_w))
        _draw_block(draw, center, font, (h - n * lh) // 2, cx, color, outline, sw, max_w)

    return img


# ---------------- 滤镜效果（作用于底图，文字后叠加保持清晰） ----------------

FILTERS = {
    "none": "无",
    "gray": "黑白",
    "pixel": "马赛克",
    "saturate": "高饱和",
    "blur": "模糊",
    "retro": "复古",
    "invert": "负片",
}


def apply_filter(img: Image.Image, name: str) -> Image.Image:
    """按名称对底图应用滤镜；未知名称原样返回"""
    if not name or name == "none" or name not in FILTERS:
        return img
    img = img.convert("RGB")
    w, h = img.size
    if name == "gray":
        return ImageOps.grayscale(img).convert("RGB")
    if name == "invert":
        return ImageOps.invert(img)
    if name == "pixel":  # 马赛克：先缩样再 nearest 放大
        cell = max(4, min(w, h) // 28)
        small = img.resize((max(1, w // cell), max(1, h // cell)), Image.BOX)
        return small.resize((w, h), Image.NEAREST)
    if name == "saturate":
        return ImageEnhance.Color(img).enhance(1.9)
    if name == "blur":
        return img.filter(ImageFilter.GaussianBlur(radius=max(2, min(w, h) // 90)))
    if name == "retro":  # 复古 sepia：灰度映射到暖棕双色调
        gray = ImageOps.grayscale(img)
        out = ImageOps.colorize(gray, "#3a2a18", "#f6e7c6")
        return ImageEnhance.Contrast(out).enhance(1.05)
    return img


# ---------------- 文案 → 模板自动匹配（一键套装用） ----------------

EMOTION_TPL = [
    (("哭", "泪", "难", "惨", "破防", "emo", "委屈", "心碎"), "cry"),
    (("裂", "崩", "疯", "炸", "无语问", "谢了"), "boom"),
    (("生气", "气死", "怒", "火大", "烦", "暴躁", "火气"), "angry"),
    (("困", "睡", "累", "乏", "摸鱼"), "sleepy"),
    (("惊", "震惊", "！？", "?!", "意外"), "wow"),
    (("想", "疑", "？", "?", "思考"), "think"),
    (("无语", "服了", "汗", "躺"), "flat"),
    (("羞", "喜欢", "爱", "心动", "比心"), "blush"),
    (("阴阳", "嘲讽", "哦，", "呵呵", "就这"), "smug"),
    (("酷", "帅", "淡定", "稳", "赢"), "cool"),
    (("棒", "牛", "赞", "冲", "加油", "开心", "快乐", "笑", "嗨", "爽", "元气", "满满"), "smile"),
]

DEFAULT_TPL = "smile"


def pick_template(text: str) -> str:
    """按文案关键词匹配情绪模板，命中不了用默认笑脸"""
    t = text or ""
    for keys, tpl in EMOTION_TPL:
        if any(k in t for k in keys):
            return tpl
    return DEFAULT_TPL


# ---------------- 内置模板 ----------------

def _canvas(bg="#FFFFFF", size=(W, H)):
    return Image.new("RGB", size, bg)


def _face(img, face_color, eyes="dots", mouth="smile", brows=None,
          tears=False, sunglasses=False, blush=False, sweat=False, crack=False):
    d = ImageDraw.Draw(img)
    w, h = img.size
    cx, cy, r = w // 2, h // 2, int(min(w, h) * 0.375)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=face_color,
              outline="#222222", width=max(4, r // 30))
    u = r / 240.0  # 相对 640 画布的比例因子

    def S(v):  # 按比例换算并取整：PIL 坐标与线宽必须是整数
        return int(round(v * u))

    ex1, ex2 = cx - S(90), cx + S(90)
    ey = cy - S(60)

    if sunglasses:
        for ex in (ex1, ex2):
            d.rounded_rectangle([ex - S(55), ey - S(35), ex + S(55), ey + S(35)],
                                radius=max(1, S(18)), fill="#111111")
        d.line([ex1 + S(55), ey, ex2 - S(55), ey], fill="#111111", width=max(1, S(10)))
    elif eyes == "dots":
        for ex in (ex1, ex2):
            d.ellipse([ex - S(22), ey - S(22), ex + S(22), ey + S(22)], fill="#222222")
    elif eyes == "closed":
        for ex in (ex1, ex2):
            d.arc([ex - S(30), ey - S(20), ex + S(30), ey + S(30)], 200, 340,
                  fill="#222222", width=max(1, S(10)))
    elif eyes == "wide":
        for ex in (ex1, ex2):
            d.ellipse([ex - S(34), ey - S(34), ex + S(34), ey + S(34)],
                      fill="#FFFFFF", outline="#222222", width=max(1, S(6)))
            d.ellipse([ex - S(14), ey - S(14), ex + S(14), ey + S(14)], fill="#222222")
    elif eyes == "side":  # 斜眼 / 思考
        for ex in (ex1, ex2):
            d.ellipse([ex - S(32), ey - S(32), ex + S(32), ey + S(32)],
                      fill="#FFFFFF", outline="#222222", width=max(1, S(6)))
            d.ellipse([ex - S(24), ey - S(30), ex + S(4), ey - S(2)], fill="#222222")
    elif eyes == "sleepy":
        for ex in (ex1, ex2):
            d.line([ex - S(30), ey, ex + S(30), ey], fill="#222222", width=max(1, S(10)))

    if brows == "angry":
        d.line([ex1 - S(45), ey - S(65), ex1 + S(35), ey - S(40)], fill="#222222", width=max(1, S(14)))
        d.line([ex2 + S(45), ey - S(65), ex2 - S(35), ey - S(40)], fill="#222222", width=max(1, S(14)))
    elif brows == "worried":
        d.line([ex1 - S(45), ey - S(45), ex1 + S(35), ey - S(65)], fill="#222222", width=max(1, S(14)))
        d.line([ex2 + S(45), ey - S(45), ex2 - S(35), ey - S(65)], fill="#222222", width=max(1, S(14)))
    elif brows == "single":  # 单边挑眉（阴阳怪气）
        d.line([ex1 - S(45), ey - S(40), ex1 + S(40), ey - S(40)], fill="#222222", width=max(1, S(14)))
        d.line([ex2 - S(40), ey - S(78), ex2 + S(45), ey - S(58)], fill="#222222", width=max(1, S(14)))

    my = cy + S(90)
    if mouth == "smile":
        d.arc([cx - S(110), my - S(60), cx + S(110), my + S(70)], 20, 160,
              fill="#222222", width=max(1, S(14)))
    elif mouth == "flat":
        d.line([cx - S(80), my + S(10), cx + S(80), my + S(10)], fill="#222222", width=max(1, S(14)))
    elif mouth == "frown":
        d.arc([cx - S(100), my - S(40), cx + S(100), my + S(90)], 200, 340,
              fill="#222222", width=max(1, S(14)))
    elif mouth == "open":
        d.ellipse([cx - S(60), my - S(30), cx + S(60), my + S(60)], fill="#222222")
    elif mouth == "grin":
        d.pieslice([cx - S(110), my - S(70), cx + S(110), my + S(70)], 20, 160, fill="#222222")
        d.rectangle([cx - S(90), my - S(12), cx + S(90), my + S(8)], fill="#FFFFFF")
    elif mouth == "smirk":  # 撇嘴
        d.arc([cx - S(90), my - S(40), cx + S(30), my + S(60)], 300, 420,
              fill="#222222", width=max(1, S(14)))
    elif mouth == "wave":  # 波浪嘴（为难）
        pts = [(cx + S(-80 + i * 20), my + S(10 + (12 if i % 2 else -12)))
               for i in range(9)]
        d.line(pts, fill="#222222", width=max(1, S(12)), joint="curve")

    if tears:
        for ex in (ex1, ex2):
            d.ellipse([ex - S(12), ey + S(40), ex + S(12), ey + S(90)], fill="#7EC8E3")
    if blush:
        for ex in (ex1 - S(20), ex2 + S(20)):
            d.ellipse([ex - S(35), ey + S(45), ex + S(35), ey + S(80)], fill="#F4A7B9")
    if sweat:  # 额头汗滴
        d.ellipse([cx + S(120), cy - S(190), cx + S(150), cy - S(120)], fill="#7EC8E3")
    if crack:  # 裂开
        d.line([(cx - S(10), cy - S(235)), (cx + S(25), cy - S(150)),
                (cx - S(30), cy - S(70)), (cx + S(20), cy + S(20)),
                (cx - S(15), cy + S(110)), (cx + S(10), cy + S(230))],
               fill="#222222", width=max(6, S(10)))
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


def tpl_wow():
    return _face(_canvas("#FFF9E6"), "#FFC94D", eyes="wide", mouth="open", brows="worried")


def tpl_smug():
    return _face(_canvas("#F1FFF0"), "#B6E39C", eyes="dots", mouth="smirk", brows="single")


def tpl_sleepy():
    img = _face(_canvas("#F0F0FF"), "#C7CEEA", eyes="sleepy", mouth="wave", sweat=True)
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.text((w * 0.82, h * 0.16), "Z", font=get_font(int(h * 0.16)),
           fill="#8E9BE3", anchor="mm")
    d.text((w * 0.90, h * 0.06), "z", font=get_font(int(h * 0.10)),
           fill="#8E9BE3", anchor="mm")
    return img


def tpl_think():
    img = _face(_canvas("#FFF4F0"), "#FFB997", eyes="side", mouth="flat")
    d = ImageDraw.Draw(img)
    w, h = img.size
    d.text((w * 0.86, h * 0.18), "?", font=get_font(int(h * 0.18)),
           fill="#E07A5F", anchor="mm")
    return img


def tpl_boom():
    return _face(_canvas("#FFE8E8"), "#F49D7A", eyes="wide", mouth="open",
                 brows="angry", crack=True)


def tpl_thumb():
    img = _canvas("#F2FFF4")
    d = ImageDraw.Draw(img)
    w, h = img.size
    cx, cy = w // 2, h // 2
    d.rounded_rectangle([cx - 120, cy - 20, cx + 150, cy + 150], radius=40,
                        fill="#FFD93D", outline="#222222", width=8)
    d.rounded_rectangle([cx - 60, cy - 190, cx + 40, cy + 20], radius=45,
                        fill="#FFD93D", outline="#222222", width=8)
    d.rounded_rectangle([cx - 190, cy - 10, cx - 110, cy + 140], radius=25,
                        fill="#FFC94D", outline="#222222", width=8)
    return img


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
    "wow": ("惊讶", tpl_wow),
    "smug": ("阴阳", tpl_smug),
    "sleepy": ("困", tpl_sleepy),
    "think": ("思考", tpl_think),
    "boom": ("裂开", tpl_boom),
    "thumb": ("点赞", tpl_thumb),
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


# ---------------- 多图拼接 / GIF / 贴纸 ----------------

def _normalize(imgs, target_w=640):
    out = []
    for im in imgs:
        im = im.convert("RGB")
        if im.width != target_w:
            im = im.resize((target_w, max(1, int(im.height * target_w / im.width))))
        out.append(im)
    return out


def compose_vertical(imgs, gap=16, bg="#22252B") -> Image.Image:
    """上下对比 / 长条拼接"""
    imgs = _normalize(imgs)
    w = imgs[0].width
    h = sum(im.height for im in imgs) + gap * (len(imgs) - 1)
    canvas = Image.new("RGB", (w, h), bg)
    y = 0
    for im in imgs:
        canvas.paste(im, (0, y))
        y += im.height + gap
    return canvas


def compose_grid(imgs, cols=2, gap=16, bg="#22252B", cell=320) -> Image.Image:
    """九宫格 / 多格拼图（等比缩放到 cell 宽）"""
    imgs = _normalize(imgs, target_w=cell)
    rows = (len(imgs) + cols - 1) // cols
    ch = max(im.height for im in imgs)
    canvas = Image.new("RGB", (cols * cell + (cols + 1) * gap,
                              rows * ch + (rows + 1) * gap), bg)
    for i, im in enumerate(imgs):
        r, c = divmod(i, cols)
        canvas.paste(im, (gap + c * (cell + gap), gap + r * (ch + gap)))
    return canvas


def save_gif(frames, path: str, duration=600, loop=0) -> str:
    frames = [f.convert("P", palette=Image.ADAPTIVE) for f in frames]
    frames[0].save(path, save_all=True, append_images=frames[1:],
                   duration=duration, loop=loop, optimize=True)
    return path


def fit_sticker(img: Image.Image, size=240, bg="#FFFFFF") -> Image.Image:
    """微信贴纸：等比缩放后居中贴到正方形画布"""
    img = img.convert("RGB")
    img.thumbnail((size, size))
    canvas = Image.new("RGB", (size, size), bg)
    canvas.paste(img, ((size - img.width) // 2, (size - img.height) // 2))
    return canvas
