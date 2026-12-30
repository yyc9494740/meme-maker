# 表情包工厂 (Meme Maker)

本地部署的表情包制作 Web 应用：FastAPI 后端 + 原生前端，接入本地 OpenAI 兼容大模型一键配文。

## 界面预览

![表情包工厂 UI](docs/ui.png)

## 功能
- **8 个内置模板**：笑脸 / 酷 / 生气 / 哭哭 / 无语 / 害羞 / 渐变 / 空白
- **大模型一键配文**：输入主题，本地大模型生成上下句梗文案（OpenAI 兼容 `/v1/chat/completions`，兼容 Ollama `/v1`）
- **上传自己的图片**：照片 / 表情包加字
- **样式控制**：上 / 下 / 中心文字、字号、文字色、描边色，逐字中文换行
- **纯文字大字报**模式、生成历史、下载

## 快速开始

```bash
pip install fastapi uvicorn pillow python-multipart requests
python3 run.py
# 打开 http://<主机IP>:8081
```

## 配置（环境变量）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `MEME_HOST` | `0.0.0.0` | 监听地址 |
| `MEME_PORT` | `8081` | 端口 |
| `LLM_API_URL` | `http://192.168.1.6:8080` | 本地大模型地址（只填 host:port，代码内部拼接 `/v1`） |
| `LLM_MODEL` | `swift-1.5-iq3_xxs` | 模型名 |
| `LLM_ENABLED` | `1` | 关闭后仅用内置文案 |
| `MEME_OUTPUT_DIR` | `/output` | 图片输出目录 |

## API

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/health` | GET | 健康检查 + 大模型在线状态 |
| `/api/templates` | GET | 模板列表 |
| `/api/meme/create` | POST | 生成表情包（multipart：template / top_text / bottom_text / center_text / font_size / color / stroke） |
| `/api/meme/upload` | POST | 上传图片加字 |
| `/api/llm/suggest` | POST | 大模型文案建议（multipart：theme / count） |

## 注意
- 中文渲染需安装中文字体（如 `fonts-wqy-zenhei`），代码按候选路径自动探测
- 大模型不可用时自动降级为内置文案，不影响出图
