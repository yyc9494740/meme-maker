---
chinese_name: 表情包工厂
sdk: docker
license: mit
---

# 表情包工厂 (Meme Maker)

![CI](https://github.com/yyc9494740/meme-maker/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10-blue)
![FastAPI](https://img.shields.io/badge/FastAPI-%E2%9C%94-009688)
![Pillow](https://img.shields.io/badge/Pillow-%E2%9C%94-yellowgreen)
![License](https://img.shields.io/badge/license-MIT-green)

本地部署的表情包制作 Web 应用：**FastAPI 后端 + 原生前端**，接入本地 OpenAI 兼容大模型一键配文。零前端框架、零构建步骤，`python3 run.py` 即可跑起来。

## 界面预览

![表情包工厂 UI](docs/ui.png)

## 功能

- **14 个内置手绘模板**：笑脸 / 酷 / 生气 / 哭哭 / 无语 / 害羞 / 惊讶 / 阴阳 / 困 / 思考 / 裂开 / 点赞 / 渐变 / 空白
- **自定义模板**：上传自己的底图作为模板，持久化保存，可删除
- **大模型一键配文**：输入主题，本地大模型生成上下句梗文案（OpenAI 兼容 `/v1/chat/completions`，兼容 Ollama `/v1`），不可用时自动降级内置文案
- **🎁 一键出套装**：输入主题直接批量出图——大模型配文后逐条按情绪关键词自动匹配模板（难→哭哭、摸鱼→困、裂→裂开…），一次生成整套表情包并全部入库
- **滤镜特效**：黑白 / 马赛克 / 高饱和 / 模糊 / 复古 / 负片，作用于底图、文字后叠加保持清晰，实时预览同步生效
- **上传自己的图片**：照片 / 表情包加字
- **样式控制**：上 / 下 / 中心文字、字号、文字色、描边色，逐字中文换行
- **实时预览画布**：置顶吸附，输入文字 / 点模板即时刷新（服务端同款渲染，不入库）；「生成表情包」才存入作品库
- **纯文字大字报**、**多作品拼图**（上下对比条 / 九宫格）、**多帧 GIF**、**微信贴纸导出**（默认 240×240）
- **生成历史**：自动记录、收藏、删除，JSON 持久化重启不丢

## 快速开始

### 直接运行

```bash
pip install fastapi uvicorn pillow python-multipart requests
# 中文渲染需要中文字体（Debian/Ubuntu）：
sudo apt-get install -y fonts-wqy-zenhei

python3 run.py
# 打开 http://<主机IP>:8081
```

### Docker

```bash
docker build -t meme-maker .
docker run -d --name meme-maker -p 7860:7860 \
  -e LLM_API_URL=http://host.docker.internal:8080 \
  -v meme-output:/output \
  meme-maker
```

镜像按魔搭创空间要求监听 `7860`（平台规定端口不可改；8080 被平台进程占用）。

### 部署到魔搭创空间

已上线：**[yyc9494740/meme-maker](https://www.modelscope.cn/studios/yyc9494740/meme-maker)**（Docker SDK · 免费 CPU · 公开）。

仓库可直接推送到 **Docker SDK** 创空间（Docker 类型需绑定阿里云账号并完成实名认证，见[官方文档](https://modelscope.cn/docs/studios/docker)）：

1. 在 [modelscope.cn/studios](https://www.modelscope.cn/studios) 创建创空间，SDK 选 **Docker**
2. 把本目录代码推送到创空间仓库 `master` 分支（git 地址形如 `https://oauth2:<Access Token>@www.modelscope.cn/studios/<用户名>/<空间名>.git`；token 用 credential helper 传入，别写进 remote URL）
3. 创空间「设置 → 环境变量」：配文大模型二选一——`LLM_ENABLED=0` 只用内置文案；或接魔搭免费 [API-Inference](https://www.modelscope.cn/docs/model-service/API-Inference/intro)：设 `LLM_API_URL=https://api-inference.modelscope.cn`、`LLM_MODEL=模型页完整 ID`（如 `Qwen/Qwen3.8-Flash-Next`），魔搭 Token 存**密钥（Secrets）**`LLM_API_KEY`，`LLM_ENABLED=1`。免费额度每日有限，超限时配文自动回退内置文案
4. 点「上线」，在设置页查看构建 / 运行日志

**更新已上线的空间**：创空间仓库历史独立，推「单提交快照」最稳（全量历史推送可能被服务端断开，且平台禁止 force push）：

```bash
git remote add modelscope https://www.modelscope.cn/studios/<用户名>/meme-maker.git
C=$(git commit-tree master^{tree} -p "$(git ls-remote modelscope master | cut -f1)" -m "deploy: 更新")
git push modelscope "$C:master"
curl -X POST "https://www.modelscope.cn/openapi/v1/studios/<用户名>/meme-maker/deploy" \
  -H "Authorization: Bearer <Access Token>"   # 或用设置页「重启创空间」按钮
```

数据自动写入持久化卷 `/mnt/workspace`（创空间重启不丢作品、模板）；本地 Docker 运行仍用 `/output`。

## 配置（环境变量）

| 变量 | 默认值 | 说明 |
|---|---|---|
| `MEME_HOST` | `0.0.0.0` | 监听地址 |
| `MEME_PORT` | `8081`（Docker 镜像内为 `7860`） | 端口 |
| `LLM_API_URL` | `http://192.168.1.6:8080` | 大模型地址（host:port 或完整 URL，代码内部拼接 `/v1`；云端可用 `https://api-inference.modelscope.cn`） |
| `LLM_MODEL` | `swift-1.5-iq3_xxs` | 模型名（魔搭 API-Inference 需模型页完整 ID，如 `Qwen/Qwen3.8-Flash-Next`） |
| `LLM_API_KEY` | 空 | API 密钥（`Bearer` 头发送；云端接魔搭免费 API-Inference 时必填，存创空间 Secrets） |
| `LLM_ENABLED` | `1` | 设为 `0` 关闭大模型，仅用内置文案 |
| `LLM_TIMEOUT` | `120` | 大模型请求超时（秒） |
| `MEME_OUTPUT_DIR` | `/output`；创空间检测到 `/mnt/workspace` 时自动改用 `/mnt/workspace/memes` | 图片输出目录 |

## API

### 页面

| 端点 | 说明 |
|---|---|
| `GET /` | 主界面（`static/meme_maker.html`） |

### 模板

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/templates` | GET | 模板列表（内置 + 自定义） |
| `/api/templates/upload` | POST | 上传自定义模板（multipart：file / label） |
| `/api/templates/{tpl_id}` | DELETE | 删除自定义模板 |

### 生成

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/meme/create` | POST | 模板加字（template / top_text / bottom_text / center_text / font_size / text_color / outline_color / filt） |
| `/api/meme/upload` | POST | 上传图片加字（multipart：file + 样式参数） |
| `/api/meme/preview` | POST | 实时预览（同 create / upload 参数，仅渲染返回 PNG，不入库不落盘） |
| `/api/meme/text` | POST | 纯文字大字报（text / font_size） |
| `/api/meme/batch` | POST | 一键出套装（theme / count；大模型配文 + 情绪关键词自动匹配模板，批量出图入库） |
| `/api/meme/compose` | POST | 拼图（ids 逗号分隔 / mode=vertical\|grid / cols / gap） |
| `/api/meme/gif` | POST | 多帧 GIF（files 多文件 / duration 每帧毫秒） |
| `/api/meme/sticker` | POST | 贴纸导出（url / size / bg） |

### 历史

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/history` | GET | 生成历史（limit / fav=1 只看收藏） |
| `/api/history/{hid}/fav` | POST | 切换收藏 |
| `/api/history/{hid}` | DELETE | 删除记录及文件 |

### 大模型 / 系统

| 端点 | 方法 | 说明 |
|---|---|---|
| `/api/health` | GET | 健康检查 + 大模型在线状态 |
| `/api/llm/models` | GET | 大模型可用模型列表 |
| `/api/llm/suggest` | POST | 文案建议（multipart：theme / count） |

## 项目结构

```
├── run.py        # 入口：FastAPI 应用 + 静态文件 + /output 挂载
├── api.py        # 全部 REST 路由
├── core.py       # Pillow 绘图：模板、加字、拼图、GIF、贴纸
├── llm.py        # OpenAI 兼容客户端 + 内置文案降级
├── store.py      # 历史 / 自定义模板 JSON 持久化
├── config.py     # 环境变量配置 + 中文字体探测
├── static/       # 前端单页（原生 HTML/CSS/JS）
├── docs/         # 文档与截图
└── Dockerfile
```

## 注意

- 中文渲染需安装中文字体（如 `fonts-wqy-zenhei`），代码按候选路径自动探测
- 大模型不可用时自动降级为内置文案，不影响出图
- CI（GitHub Actions）每次 push 自动跑冒烟测试：起服务 → 健康检查 → 出图校验

## 开源协议

[MIT](LICENSE) © 2026 yyc9494740