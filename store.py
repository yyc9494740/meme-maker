"""生成历史与自定义模板的持久化索引（JSON 落盘，线程安全）"""
import json
import os
import threading
import time
import uuid


def _new_id():
    return f"{int(time.time() * 1000)}-{uuid.uuid4().hex[:4]}"


class Store:
    """OUTPUT_DIR 下的 history.json / templates.json 索引"""

    MAX_HISTORY = 500

    def __init__(self, root: str):
        self.root = root
        self.lock = threading.Lock()
        self.hist_file = os.path.join(root, "history.json")
        self.tpl_file = os.path.join(root, "templates.json")
        for sub in ("memes", "templates", "custom"):
            os.makedirs(os.path.join(root, sub), exist_ok=True)

    # ---------- 底层读写 ----------
    def _load(self, path):
        try:
            with open(path, encoding="utf-8") as f:
                data = json.load(f)
            return data if isinstance(data, list) else []
        except Exception:
            return []

    def _save(self, path, data):
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        os.replace(tmp, path)

    # ---------- 生成历史 ----------
    def add_history(self, url: str, kind: str, **meta) -> dict:
        rec = {"id": _new_id(), "ts": round(time.time(), 3), "url": url,
               "kind": kind, "fav": False}
        rec.update({k: v for k, v in meta.items() if v})
        with self.lock:
            data = self._load(self.hist_file)
            data.append(rec)
            self._save(self.hist_file, data[-self.MAX_HISTORY:])
        return rec

    def list_history(self, limit: int = 60, fav_only: bool = False):
        with self.lock:
            data = self._load(self.hist_file)
        if fav_only:
            data = [r for r in data if r.get("fav")]
        return list(reversed(data[-limit:]))

    def get_history(self, hid: str):
        return next((r for r in self._load(self.hist_file) if r.get("id") == hid), None)

    def toggle_fav(self, hid: str):
        with self.lock:
            data = self._load(self.hist_file)
            for r in data:
                if r.get("id") == hid:
                    r["fav"] = not r.get("fav", False)
                    self._save(self.hist_file, data)
                    return r
        return None

    def delete_history(self, hid: str):
        """删除索引项并返回其图片路径（由调用方删文件）"""
        with self.lock:
            data = self._load(self.hist_file)
            target = [r for r in data if r.get("id") == hid]
            if not target:
                return None
            data = [r for r in data if r.get("id") != hid]
            self._save(self.hist_file, data)
        return target[0].get("url")

    # ---------- 自定义模板 ----------
    def list_templates(self):
        with self.lock:
            return self._load(self.tpl_file)

    def add_template(self, label: str, filename: str) -> dict:
        rec = {"id": f"u{uuid.uuid4().hex[:8]}", "label": label, "file": filename,
               "ts": round(time.time(), 3)}
        with self.lock:
            data = self._load(self.tpl_file)
            data.append(rec)
            self._save(self.tpl_file, data[-200:])
        return rec

    def get_template(self, tid: str):
        return next((t for t in self._load(self.tpl_file) if t.get("id") == tid), None)

    def delete_template(self, tid: str):
        with self.lock:
            data = self._load(self.tpl_file)
            target = [t for t in data if t.get("id") == tid]
            if not target:
                return None
            data = [t for t in data if t.get("id") != tid]
            self._save(self.tpl_file, data)
        return target[0].get("file")
