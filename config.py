"""应用配置"""
import os


class Config:
    HOST = os.getenv("MEME_HOST", "0.0.0.0")
    PORT = int(os.getenv("MEME_PORT", "8081"))

    # 本地大模型（OpenAI 兼容端点，只填 host:port，代码内部拼接 /v1/...）
    LLM_API_URL = os.getenv("LLM_API_URL", "http://192.168.1.6:8080")
    LLM_MODEL = os.getenv("LLM_MODEL", "swift-1.5-iq3_xxs")
    LLM_ENABLED = os.getenv("LLM_ENABLED", "1") == "1"
    LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))

    OUTPUT_DIR = os.getenv("MEME_OUTPUT_DIR", "/output")
    STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

    # 中文字体候选（按顺序探测，Path.exists 检查）
    FONT_CANDIDATES = [
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
