"""入口：启动 FastAPI 服务"""
import os
import shutil

import uvicorn
from fastapi import FastAPI
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from api import router
from config import Config

os.makedirs(Config.OUTPUT_DIR, exist_ok=True)
os.makedirs(os.path.join(Config.OUTPUT_DIR, "memes"), exist_ok=True)

# 把前端 HTML 同步到 /output，保证 /output/meme_maker.html 可访问
src = os.path.join(Config.STATIC_DIR, "meme_maker.html")
dst = os.path.join(Config.OUTPUT_DIR, "meme_maker.html")
if os.path.exists(src):
    shutil.copyfile(src, dst)

app = FastAPI(title="表情包工厂", version="1.0")
app.include_router(router)
app.mount("/output", StaticFiles(directory=Config.OUTPUT_DIR), name="output")


@app.get("/")
def index():
    return RedirectResponse("/output/meme_maker.html")


@app.get("/meme_maker.html")
def page():
    return FileResponse(dst)


if __name__ == "__main__":
    uvicorn.run(app, host=Config.HOST, port=Config.PORT)
