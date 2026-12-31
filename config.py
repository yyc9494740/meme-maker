"""应用配置"""
import os


class Config:
    HOST = os.getenv("MEME_HOST", "0.0.0.0")
    PORT = int(os.getenv("MEME_PORT", "8081"))

    # 大模型（OpenAI 兼容端点；LLM_API_URL 可填 host:port 或完整 URL，代码内部拼接 /v1/...）
    # 云端可用魔搭免费 API-Inference：LLM_API_URL=https://api-inference.modelscope.cn
    LLM_API_URL = os.getenv("LLM_API_URL", "http://192.168.1.6:8080")
    LLM_MODEL = os.getenv("LLM_MODEL", "swift-1.5-iq3_xxs")
    LLM_API_KEY = os.getenv("LLM_API_KEY", "")
    LLM_ENABLED = os.getenv("LLM_ENABLED", "1") == "1"
    LLM_TIMEOUT = int(os.getenv("LLM_TIMEOUT", "120"))

    # 创空间运行时 /mnt/workspace 是持久化卷（存在则优先写入，重启不丢数据），否则回退 /output
    _DEFAULT_OUTPUT = "/mnt/workspace/memes" if os.path.isdir("/mnt/workspace") else "/output"
    OUTPUT_DIR = os.getenv("MEME_OUTPUT_DIR", _DEFAULT_OUTPUT)
    STATIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "static")

    # 中文字体候选（按顺序探测，Path.exists 检查）
    FONT_CANDIDATES = [
        "/usr/share/fonts/truetype/wqy/wqy-microhei.ttc",
        "/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
        "/usr/share/fonts/truetype/arphic/uming.ttc",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ]
