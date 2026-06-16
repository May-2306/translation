# 🇹🇭 ThaiDub.AI — 中译泰视频配音平台

一键将中文视频翻译并配音成泰语，支持 10 种不同声音角色。专为出海泰国市场的内容创作者和电商企业设计。

## ✨ 功能特点

- **🎯 中译泰翻译** — 基于 OpenAI GPT-4o-mini，高质量翻译
- **🎤 10 种泰语声音角色** — 推销员、主持人、温柔女声、深沉男声、卡通音等
- **🎬 视频配音** — 一键替换视频音轨为泰语配音
- **⚡ 异步处理** — 上传后立即返回，后台处理，可随时查看进度
- **💰 灵活收费** — 免费试用 + 按月订阅 + 按次付费
- **🐳 Docker 部署** — 支持 Railway 等云平台一键部署

## 🏗️ 技术栈

| 组件 | 技术 |
|------|------|
| 后端框架 | Python FastAPI |
| 翻译引擎 | OpenAI GPT-4o-mini |
| 语音合成 | Microsoft Edge TTS (免费) |
| 视频处理 | FFmpeg |
| 前端 | 纯 HTML/CSS/JS (零依赖) |
| 任务队列 | asyncio (无需额外基础设施) |
| 部署 | Docker / Railway |

## 🚀 快速开始

### 前置要求

1. **Python 3.9+**
2. **FFmpeg** — [下载安装](https://ffmpeg.org/download.html) 并添加到 PATH
3. **OpenAI API Key** — 在 [platform.openai.com](https://platform.openai.com) 注册获取

### 本地运行

```bash
# 1. 进入项目目录
cd thai-dubbing

# 2. 配置环境变量
cp backend/.env.example backend/.env
# 编辑 backend/.env，填入你的 OPENAI_API_KEY

# 3. 安装依赖
pip install -r backend/requirements.txt

# 4. 启动服务
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

Windows 用户可直接双击 `start.bat` 一键启动。

### 访问

- **网页**: http://localhost:8000
- **API 文档**: http://localhost:8000/docs

## 🎭 声音角色

| 角色 | 类型 | 性别 | 免费/付费 |
|------|------|------|----------|
| 🎯 推销员男声 | 专业 | 男 | 免费 |
| 🛍️ 销售员女声 | 专业 | 女 | 免费 |
| 🎤 主持人男声 | 专业 | 男 | Pro |
| 🎙️ 主持人女声 | 专业 | 女 | Pro |
| 🌸 温柔女声 | 情感 | 女 | Pro |
| 🎭 深沉男声 | 专业 | 男 | Pro |
| ✨ 活泼女声 | 休闲 | 女 | Pro |
| 👴 老年男声 | 角色 | 男 | Business |
| 👵 老年女声 | 角色 | 女 | Business |
| 🎪 可爱卡通声 | 角色 | 女 | Business |

所有声音均通过 Edge TTS 泰语神经网络声音 + 音高/语速调整生成。

## 📡 API 接口

| 端点 | 方法 | 说明 |
|------|------|------|
| `/api/voices` | GET | 获取所有声音角色 |
| `/api/translate` | POST | 中译泰翻译 |
| `/api/tts-preview` | POST | 试听声音（返回 MP3） |
| `/api/dub` | POST | 提交配音任务（异步） |
| `/api/status/{task_id}` | GET | 查询配音进度 |
| `/api/download/{task_id}` | GET | 下载配音视频 |
| `/api/usage/check` | POST | 查询使用配额 |

完整 API 文档请访问 `/docs` (Swagger UI)。

## 💰 收费方案

| 功能 | 免费 | Pro (¥49/月) | Business (¥199/月) |
|------|------|-------------|-------------------|
| 每日使用次数 | 2 次 | 无限 | 无限 |
| 可用声音角色 | 2 种 | 7 种 | 全部 10 种 |
| 视频水印 | 有 | 无 | 无 |
| 单视频时长限制 | 5 分钟 | 30 分钟 | 60 分钟 |
| 文件大小限制 | 50MB | 200MB | 500MB |
| API 访问 | ❌ | ❌ | ✅ |

按次付费：**¥5/次**（无需订阅）

## ☁️ 部署到 Railway

[![Deploy on Railway](https://railway.app/button.svg)](https://railway.app/template/new)

### 手动部署

```bash
# 1. 安装 Railway CLI
npm install -g @railway/cli

# 2. 登录
railway login

# 3. 在 Railway 仪表板设置环境变量
#    OPENAI_API_KEY=sk-xxx
#    ENVIRONMENT=production

# 4. 部署
railway up
```

Railway 会自动检测 `railway.json` 和 `Dockerfile` 构建部署。

### Railway 注意事项

- 文件存储在临时存储中，24 小时后自动清理
- 后台任务不受 5 分钟 HTTP 超时限制
- 单个实例即可运行，无需额外数据库

## 💡 变现建议

1. **免费引流** — 免费用户每天 2 次，体验后自然转化
2. **内容创作者** — Pro 套餐适合 YouTube/TikTok 泰国出海创作者
3. **电商团队** — 泰语直播带货、商品介绍视频批量配音
4. **教育机构** — 泰语学习课件配音
5. **联盟营销** — 推荐返佣，推广给跨境卖家

## 📁 项目结构

```
thai-dubbing/
├── backend/
│   ├── app.py                 # FastAPI 主入口
│   ├── config.py              # 环境变量配置
│   ├── models.py              # 数据模型
│   ├── voice_personas.py      # 10 种声音角色定义
│   ├── services/
│   │   ├── translator.py      # OpenAI 翻译
│   │   ├── tts_engine.py      # Edge TTS 配音
│   │   ├── video_processor.py # FFmpeg 视频处理
│   │   ├── task_manager.py    # 异步任务管理
│   │   └── usage_tracker.py   # 用量跟踪(SQLite)
│   ├── routes/
│   │   ├── voices.py
│   │   ├── translate.py
│   │   ├── tts.py
│   │   ├── dub.py
│   │   └── usage.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html
│   ├── css/style.css
│   └── js/app.js
├── start.bat                  # Windows 一键启动
├── start.sh                   # macOS/Linux 启动
├── railway.json               # Railway 配置
├── .env.example               # 环境变量模板
└── README.md
```

## 🔧 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `OPENAI_API_KEY` | OpenAI API 密钥 | — |
| `ENVIRONMENT` | 运行环境 | `development` |
| `MAX_FILE_SIZE_MB` | 最大文件大小 | 200 |
| `FREE_DAILY_USES` | 免费每日次数 | 2 |
| `WATERMARK_ENABLED` | 是否启用免费版水印 | true |

## ❓ 常见问题

**Q: 翻译质量如何？**
A: 基于 GPT-4o-mini，中译泰质量在同价位中最佳。每次翻译成本约 ¥0.01。

**Q: 支持多长时间的视���？**
A: 免费版最长 5 分钟，Pro 版 30 分钟，Business 版 60 分钟。

**Q: 配音后的音频和视频时长不匹配怎么办？**
A: 系统会自动以较短者为准截断（使用 FFmpeg -shortest 参数）。

**Q: 我需要什么 API Key？**
A: 需要 OpenAI API Key，在 platform.openai.com 注册获取。

## 📄 许可证

MIT License © 2025 ThaiDub.AI
