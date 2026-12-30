"""FastAPI 接口层"""
import io
import time
import uuid

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image, UnidentifiedImageError

import core
from config import Config
from llm import LLMClient

router = APIRouter()
llm = LLMClient()

import os
os.makedirs(os.path.join(Config.OUTPUT_DIR, "memes"), exist_ok=True)
os.makedirs(os.path.join(Config.OUTPUT_DIR, "templates"), exist_ok=True)


def _save(img: Image.Image, subdir="memes") -> str:
    fname = f"{int(time.time()*1000)}_{uuid.uuid4().hex[:6]}.png"
    path = os.path.join(Config.OUTPUT_DIR, subdir, fname)
    img.save(path, "PNG")
    return f"/output/{subdir}/{fname}"


@router.get("/api/health")
def health():
    return {
        "status": "ok",
        "llm_enabled": llm.enabled,
        "llm_url": llm.base,
        "llm_model": llm.model,
        "llm_online": llm.online() if llm.enabled else False,
    }


@router.get("/api/templates")
def templates():
    out = []
    for name, (label, fn) in core.TEMPLATES.items():
        path = os.path.join(Config.OUTPUT_DIR, "templates", f"{name}.png")
        if not os.path.exists(path):
            fn().save(path, "PNG")
        out.append({"id": name, "label": label, "url": f"/output/templates/{name}.png"})
    return {"templates": out}


@router.post("/api/meme/create")
def create(template: str = Form("blank"), top_text: str = Form(""),
           bottom_text: str = Form(""), center_text: str = Form(""),
           font_size: int = Form(64), text_color: str = Form("#FFFFFF"),
           outline_color: str = Form("#000000")):
    img = core.render_template(template)
    img = core.overlay_text(img, top_text, bottom_text, center_text,
                            font_size, text_color, outline_color)
    url = _save(img)
    return {"ok": True, "url": url}


@router.post("/api/meme/upload")
def upload(file: UploadFile = File(...), top_text: str = Form(""),
           bottom_text: str = Form(""), center_text: str = Form(""),
           font_size: int = Form(64), text_color: str = Form("#FFFFFF"),
           outline_color: str = Form("#000000")):
    try:
        img = Image.open(io.BytesIO(file.file.read())).convert("RGB")
    except UnidentifiedImageError:
        raise HTTPException(400, "无法识别的图片文件")
    if max(img.size) > 2000:
        img.thumbnail((2000, 2000))
    img = core.overlay_text(img, top_text, bottom_text, center_text,
                            font_size, text_color, outline_color)
    url = _save(img)
    return {"ok": True, "url": url}


@router.post("/api/meme/text")
def text(text: str = Form(...), font_size: int = Form(88)):
    img = core.text_meme(text, font_size=font_size)
    url = _save(img)
    return {"ok": True, "url": url}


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
