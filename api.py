"""FastAPI 接口层"""
import io
import os
import time
import uuid
from typing import List

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, Response
from PIL import Image, UnidentifiedImageError

import core
from config import Config
from llm import LLMClient
from store import Store

router = APIRouter()
llm = LLMClient()
store = Store(Config.OUTPUT_DIR)

for _sub in ("memes", "templates", "custom"):
    os.makedirs(os.path.join(Config.OUTPUT_DIR, _sub), exist_ok=True)


def _save(img: Image.Image, subdir="memes", ext="PNG") -> str:
    fname = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}.{'png' if ext == 'PNG' else 'gif'}"
    path = os.path.join(Config.OUTPUT_DIR, subdir, fname)
    img.save(path, ext)
    return f"/output/{subdir}/{fname}"


def _url_to_path(url: str) -> str:
    """把 /output/xxx 形式的 URL 安全解析为本地路径（禁止越出输出目录）"""
    if not url.startswith("/output/"):
        raise HTTPException(400, "只能引用本站生成的图片")
    root = os.path.realpath(Config.OUTPUT_DIR)
    path = os.path.realpath(os.path.join(root, url[len("/output/"):]))
    if not path.startswith(root + os.sep) or not os.path.isfile(path):
        raise HTTPException(404, "图片不存在")
    return path


def _open_url(url: str) -> Image.Image:
    try:
        return Image.open(_url_to_path(url)).convert("RGB")
    except UnidentifiedImageError:
        raise HTTPException(400, "图片文件已损坏")


def _render_base(template: str) -> Image.Image:
    """内置模板 id 直接绘制；自定义模板（u 前缀）读取上传的图"""
    tpl = store.get_template(template)
    if tpl:
        path = os.path.join(Config.OUTPUT_DIR, "custom", tpl["file"])
        if not os.path.isfile(path):
            raise HTTPException(404, "自定义模板文件已丢失")
        return Image.open(path).convert("RGB")
    return core.render_template(template)


def _style(top_text, bottom_text, center_text, font_size, text_color, outline_color):
    return dict(top=top_text, bottom=bottom_text, center=center_text,
                font_size=font_size, color=text_color, outline=outline_color)


def _finish(img: Image.Image, filt: str, style: dict) -> Image.Image:
    """滤镜 → 加字，返回成品图"""
    img = core.apply_filter(img, filt)
    return core.overlay_text(img, **style)


@router.get("/api/health")
def health():
    return {
        "status": "ok",
        "version": "2.1",
        "llm_enabled": llm.enabled,
        "llm_url": llm.base,
        "llm_model": llm.model,
        "llm_online": llm.online() if llm.enabled else False,
        "templates": len(core.TEMPLATES) + len(store.list_templates()),
        "history": len(store.list_history(limit=10 ** 6)),
    }


# ---------------- 模板（内置 + 自定义） ----------------

@router.get("/api/templates")
def templates():
    out = []
    for name, (label, fn) in core.TEMPLATES.items():
        path = os.path.join(Config.OUTPUT_DIR, "templates", f"{name}.png")
        if not os.path.exists(path):
            fn().save(path, "PNG")
        out.append({"id": name, "label": label, "custom": False,
                    "url": f"/output/templates/{name}.png"})
    for t in store.list_templates():
        if os.path.isfile(os.path.join(Config.OUTPUT_DIR, "custom", t["file"])):
            out.append({"id": t["id"], "label": t["label"], "custom": True,
                        "url": f"/output/custom/{t['file']}"})
    return {"templates": out}


@router.post("/api/templates/upload")
def template_upload(file: UploadFile = File(...), label: str = Form("")):
    try:
        img = Image.open(io.BytesIO(file.file.read())).convert("RGB")
    except UnidentifiedImageError:
        raise HTTPException(400, "无法识别的图片文件")
    if max(img.size) > 2000:
        img.thumbnail((2000, 2000))
    fname = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}.png"
    img.save(os.path.join(Config.OUTPUT_DIR, "custom", fname), "PNG")
    tpl = store.add_template(label.strip() or (file.filename or "自定义模板")[:20], fname)
    return {"ok": True, "id": tpl["id"], "label": tpl["label"],
            "url": f"/output/custom/{fname}"}


@router.delete("/api/templates/{tpl_id}")
def template_delete(tpl_id: str):
    fname = store.delete_template(tpl_id)
    if not fname:
        raise HTTPException(404, "模板不存在（内置模板不可删除）")
    path = os.path.join(Config.OUTPUT_DIR, "custom", fname)
    if os.path.isfile(path):
        os.remove(path)
    return {"ok": True}


# ---------------- 生成 ----------------

@router.post("/api/meme/create")
def create(template: str = Form("blank"), top_text: str = Form(""),
           bottom_text: str = Form(""), center_text: str = Form(""),
           font_size: int = Form(64), text_color: str = Form("#FFFFFF"),
           outline_color: str = Form("#000000"), filt: str = Form("none")):
    img = _render_base(template)
    img = _finish(img, filt, _style(top_text, bottom_text, center_text,
                                    font_size, text_color, outline_color))
    url = _save(img)
    store.add_history(url, "create", template=template, top=top_text,
                      bottom=bottom_text, center=center_text, font_size=font_size,
                      filter=filt if filt != "none" else "")
    return {"ok": True, "url": url}


@router.post("/api/meme/upload")
def upload(file: UploadFile = File(...), top_text: str = Form(""),
           bottom_text: str = Form(""), center_text: str = Form(""),
           font_size: int = Form(64), text_color: str = Form("#FFFFFF"),
           outline_color: str = Form("#000000"), filt: str = Form("none")):
    try:
        img = Image.open(io.BytesIO(file.file.read())).convert("RGB")
    except UnidentifiedImageError:
        raise HTTPException(400, "无法识别的图片文件")
    if max(img.size) > 2000:
        img.thumbnail((2000, 2000))
    img = _finish(img, filt, _style(top_text, bottom_text, center_text,
                                    font_size, text_color, outline_color))
    url = _save(img)
    store.add_history(url, "upload", top=top_text, bottom=bottom_text,
                      center=center_text, font_size=font_size,
                      filter=filt if filt != "none" else "")
    return {"ok": True, "url": url}


@router.post("/api/meme/preview")
def preview(file: UploadFile = File(None), template: str = Form("blank"),
            top_text: str = Form(""), bottom_text: str = Form(""),
            center_text: str = Form(""), font_size: int = Form(64),
            text_color: str = Form("#FFFFFF"), outline_color: str = Form("#000000"),
            filt: str = Form("none")):
    """实时预览：渲染同款效果但不入库、不落盘"""
    if file is not None:
        try:
            img = Image.open(io.BytesIO(file.file.read())).convert("RGB")
        except UnidentifiedImageError:
            raise HTTPException(400, "无法识别的图片文件")
        if max(img.size) > 2000:
            img.thumbnail((2000, 2000))
    else:
        img = _render_base(template)
    img = _finish(img, filt, _style(top_text, bottom_text, center_text,
                                    font_size, text_color, outline_color))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return Response(content=buf.getvalue(), media_type="image/png",
                    headers={"Cache-Control": "no-store"})


@router.post("/api/meme/text")
def text(text: str = Form(...), font_size: int = Form(88)):
    img = core.text_meme(text, font_size=font_size)
    url = _save(img)
    store.add_history(url, "text", center=text, font_size=font_size)
    return {"ok": True, "url": url}


@router.post("/api/meme/batch")
def meme_batch(theme: str = Form(...), count: int = Form(6)):
    """一键出套装：大模型按主题配文，逐条按情绪关键词自动匹配模板批量出图入库"""
    theme = theme.strip()
    if not theme:
        raise HTTPException(400, "主题不能为空")
    count = max(2, min(count, 12))
    suggestions = llm.suggest(theme, count)
    items = []
    for s in suggestions:
        top, bottom = s.get("top", ""), s.get("bottom", "")
        tpl = core.pick_template(top + " " + bottom)
        img = _render_base(tpl)
        img = core.overlay_text(img, top=top, bottom=bottom, font_size=56)
        url = _save(img)
        store.add_history(url, "batch", template=tpl, top=top, bottom=bottom,
                          theme=theme)
        items.append({"url": url, "template": tpl, "top": top, "bottom": bottom})
    return {"ok": True, "source": "llm" if llm.enabled else "fallback",
            "theme": theme, "items": items}


# ---------------- 拼接 / GIF / 贴纸 ----------------

@router.post("/api/meme/compose")
def compose(ids: str = Form(...), mode: str = Form("vertical"),
            cols: int = Form(2), gap: int = Form(16)):
    """把已生成的作品拼成上下对比条或九宫格"""
    picked = [i.strip() for i in ids.split(",") if i.strip()]
    if len(picked) < 2:
        raise HTTPException(400, "至少选择 2 张作品")
    if len(picked) > 12:
        picked = picked[:12]
    imgs = []
    for hid in picked:
        rec = store.get_history(hid)
        if not rec:
            raise HTTPException(404, f"作品 {hid} 不存在")
        imgs.append(_open_url(rec["url"]))
    if mode == "grid":
        out = core.compose_grid(imgs, cols=max(1, min(cols, 4)), gap=gap)
    else:
        out = core.compose_vertical(imgs, gap=gap)
    url = _save(out)
    store.add_history(url, "compose", center=f"{mode} x{len(imgs)}")
    return {"ok": True, "url": url, "count": len(imgs)}


@router.post("/api/meme/gif")
def gif(files: List[UploadFile] = File(...), duration: int = Form(600)):
    """多张图合成循环 GIF（逐帧播放）"""
    frames = []
    for f in files:
        try:
            img = Image.open(io.BytesIO(f.file.read())).convert("RGB")
        except UnidentifiedImageError:
            raise HTTPException(400, f"{f.filename} 不是有效图片")
        if max(img.size) > 1200:
            img.thumbnail((1200, 1200))
        frames.append(img)
    if len(frames) < 2:
        raise HTTPException(400, "GIF 至少需要 2 帧")
    frames = core._normalize(frames)
    fname = f"{int(time.time() * 1000)}_{uuid.uuid4().hex[:6]}.gif"
    path = os.path.join(Config.OUTPUT_DIR, "memes", fname)
    core.save_gif(frames, path, duration=max(80, min(duration, 5000)))
    url = f"/output/memes/{fname}"
    store.add_history(url, "gif", center=f"GIF x{len(frames)}")
    return {"ok": True, "url": url, "frames": len(frames)}


@router.post("/api/meme/sticker")
def sticker(url: str = Form(...), size: int = Form(240), bg: str = Form("#FFFFFF")):
    """导出微信贴纸尺寸（默认 240x240 正方形）"""
    img = core.fit_sticker(_open_url(url), size=max(64, min(size, 1024)), bg=bg)
    out = _save(img)
    store.add_history(out, "sticker", center=f"贴纸 {size}")
    return {"ok": True, "url": out}


# ---------------- 历史 ----------------

@router.get("/api/history")
def history(limit: int = 60, fav: int = 0):
    return {"history": store.list_history(limit=max(1, min(limit, 200)),
                                          fav_only=bool(fav))}


@router.post("/api/history/{hid}/fav")
def history_fav(hid: str):
    rec = store.toggle_fav(hid)
    if not rec:
        raise HTTPException(404, "作品不存在")
    return {"ok": True, "fav": rec["fav"]}


@router.delete("/api/history/{hid}")
def history_delete(hid: str):
    url = store.delete_history(hid)
    if not url:
        raise HTTPException(404, "作品不存在")
    try:
        os.remove(_url_to_path(url))
    except HTTPException:
        pass
    return {"ok": True}


# ---------------- 大模型 ----------------

@router.get("/api/llm/models")
def llm_models():
    try:
        return {"ok": True, "models": llm.models()}
    except Exception as e:
        return JSONResponse({"ok": False, "error": str(e)}, status_code=502)


@router.post("/api/llm/suggest")
def llm_suggest(theme: str = Form(...), count: int = Form(6)):
    return {"ok": True, "source": "llm" if llm.enabled else "fallback",
            "suggestions": llm.suggest(theme, count)}
