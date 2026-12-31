"""本地大模型接入（OpenAI 兼容 /v1 端点）"""
import re

import requests

from config import Config

FALLBACK_CAPTIONS = [
    ("我太难了", "谁不是呢"),
    ("上班使我快乐", "假的"),
    ("今天也要加油", "鸭！"),
    ("摸鱼时间", "请勿打扰"),
    ("钱包空空", "心里也空空"),
    ("精神状态", "已读乱回"),
]


class LLMClient:
    def __init__(self):
        self.base = Config.LLM_API_URL.rstrip("/")
        self.model = Config.LLM_MODEL
        self.enabled = Config.LLM_ENABLED
        self.headers = {"Authorization": f"Bearer {Config.LLM_API_KEY}"} if Config.LLM_API_KEY else {}

    def models(self):
        r = requests.get(f"{self.base}/v1/models", timeout=15, headers=self.headers)
        r.raise_for_status()
        return [m.get("id") for m in r.json().get("data", [])]

    def online(self) -> bool:
        try:
            self.models()
            return True
        except Exception:
            return False

    def chat(self, messages, temperature=0.9, max_tokens=600):
        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
            "stream": False,
        }
        r = requests.post(f"{self.base}/v1/chat/completions", json=payload,
                          timeout=Config.LLM_TIMEOUT, headers=self.headers)
        r.raise_for_status()
        data = r.json()
        return data["choices"][0]["message"]["content"]

    def suggest(self, theme: str, count: int = 6):
        """围绕主题生成表情包配文，返回 [{top, bottom, caption}]"""
        if not self.enabled:
            return [{"top": t, "bottom": b, "caption": ""} for t, b in FALLBACK_CAPTIONS[:count]]
        prompt = (
            f"你是表情包文案助手。围绕主题「{theme}」写 {count} 条搞笑、口语化的表情包配文。\n"
            "严格输出要求：每行一条，每条形如：上文字|下文字\n"
            "上下文字各不超过10个字，不要编号，不要解释，不要输出其他内容。"
        )
        try:
            out = self.chat([
                {"role": "system", "content": "你是表情包配文生成器，严格遵守输出格式。"},
                {"role": "user", "content": prompt},
            ])
        except Exception:
            return [{"top": t, "bottom": b, "caption": ""} for t, b in FALLBACK_CAPTIONS[:count]]
        return self._parse(out, count)

    @staticmethod
    def _parse(out: str, count: int):
        items = []
        for line in out.splitlines():
            line = line.strip().strip("[]{}")
            if not line:
                continue
            line = re.sub(r"^\s*\d+[\.、\)]\s*", "", line)
            if "|" in line:
                parts = line.split("|", 1)
                top = parts[0].strip(" \"'“”‘’")
                bottom = parts[1].strip(" \"'“”‘’") if len(parts) > 1 else ""
            else:
                top, bottom = line.strip(" \"'“”‘’"), ""
            if top:
                items.append({"top": top[:20], "bottom": bottom[:20], "caption": ""})
            if len(items) >= count:
                break
        if not items:
            items = [{"top": t, "bottom": b, "caption": ""} for t, b in FALLBACK_CAPTIONS[:count]]
        return items
