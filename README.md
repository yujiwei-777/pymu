# PyMu 音乐推荐与音频分析系统

[![Verify](https://github.com/yujiwei-777/pymu/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/yujiwei-777/pymu/actions/workflows/verify.yml)

PyMu 是一套面向音乐发现与音频分析的全栈应用。访客可以直接试听并展开实时波形。登录后，用户可以评分、收藏，在曲目详情里查看推荐理由，或在「为你推荐」里浏览个性化乐单。

项目起源于寒假实习小组作业。本仓库记录后续的架构重构、功能修复和自动化验证，提供三首可在本地生成的合成曲目，方便复现演示。

[功能概览](#功能概览) · [快速开始](#快速开始) · [系统架构](#系统架构) · [API 示例](#api-示例) · [配置与可选功能](#配置与可选功能) · [测试与 CI](#测试与-ci) · [常见问题](#常见问题)

| [首页与曲目试听](docs/home.png) | [实时波形与播放控制](docs/waveform.png) |
| --- | --- |
| ![首页展示三首合成曲目和底部播放器](docs/home.png) | ![播放器显示 44.1 kHz 采样率下的 46.4 毫秒波形](docs/waveform.png) |

## 技术栈

| 层次 | 技术与用途 |
| --- | --- |
| 用户端与管理端 | Vue 3、Pinia、Vue Router、Element Plus、Vite，两个前端独立构建，共用 Flask API |
| 接口与存储 | Python、Flask-RESTX、JWT、SQLAlchemy，默认 SQLite，可切换 MySQL 和 MinIO |
| 推荐系统 | ItemCF、稀疏倒排索引、余弦相似度，结合评分与浏览、评论、点赞、收藏信号 |
| 音频处理 | Web Audio API 和 Canvas 绘制实时波形，SoundFile 和 NumPy FFT 生成上传文件的频谱预览 |
| 可选推理 | PyTorch 与 librosa 用于曲风分类，独立 worker 调用 MDX23 分离人声和伴奏 |
| 自动化验证 | unittest、GitHub Actions，覆盖后端测试和双前端构建 |

## 功能概览

| 模块 | 功能 | 额外依赖 |
| --- | --- | --- |
| 曲库与播放器 | 按分类或关键词查找曲目、分页、播放、拖动进度和展开实时波形 | 无 |
| 曲目互动与推荐 | 点赞、收藏、1–5 星评分、个性化乐单、热门曲目 | 无 |
| 社区与管理 | 发帖、回复和点赞，后台管理曲目、分类、用户与社区内容 | 使用 CLI 创建管理员 |
| 音频频谱预览 | 上传 WAV、MP3、FLAC 或 OGG，查看波形、FFT 频谱、采样率和时长 | 无 |
| 曲风识别 | 上传音频，查看曲风预测和各类别分值。配置曲库后附带相似曲目 | PyTorch、librosa 和分类模型权重 |
| 人声与伴奏分离 | 上传音频、排队处理、查看任务状态、试听分离结果 | 独立 worker、MDX23 运行环境和权重 |
| AI 自博弈 | 接入兼容聊天接口，执行生成、评估和多轮迭代 | 外部模型服务 |
| Android | 通过 uni-app WebView 访问用户端 | HBuilderX 和可访问的 PyMu 后端 |

## 快速开始

需要 Git、Python 3.12 和 Node.js 22（含 npm）。默认使用 SQLite 和本地文件存储，安装基础依赖即可体验曲库、社区和频谱预览。

### Windows PowerShell

```powershell
git clone https://github.com/yujiwei-777/pymu.git
Set-Location pymu

python -m venv .venv
.venv/Scripts/python.exe -m pip install -r backend/requirements.txt

npm --prefix '前端/frontend-user' ci
npm --prefix '前端/frontend-user' run build
npm --prefix '前端/frontend-admin' ci
npm --prefix '前端/frontend-admin' run build

Set-Location backend
../.venv/Scripts/python.exe -m flask --app run init-db
../.venv/Scripts/python.exe -m flask --app run seed-db
../.venv/Scripts/python.exe -m flask --app run seed-demo
../.venv/Scripts/python.exe run.py
```

### macOS / Linux

```bash
git clone https://github.com/yujiwei-777/pymu.git
cd pymu

python3.12 -m venv .venv
.venv/bin/python -m pip install -r backend/requirements.txt

npm --prefix '前端/frontend-user' ci
npm --prefix '前端/frontend-user' run build
npm --prefix '前端/frontend-admin' ci
npm --prefix '前端/frontend-admin' run build

cd backend
../.venv/bin/python -m flask --app run init-db
../.venv/bin/python -m flask --app run seed-db
../.venv/bin/python -m flask --app run seed-demo
../.venv/bin/python run.py
```

| 入口 | 地址 |
| --- | --- |
| 用户端 | [127.0.0.1:5000](http://127.0.0.1:5000/) |
| 管理端 | [127.0.0.1:5000/static/admin/index.html](http://127.0.0.1:5000/static/admin/index.html) |
| Swagger API 文档 | [127.0.0.1:5000/api/docs](http://127.0.0.1:5000/api/docs) |
| 服务健康检查 | [127.0.0.1:5000/api/health](http://127.0.0.1:5000/api/health) |

### 演示路线

1. 在首页点击《夜航》封面右下角的播放按钮，展开底部播放器，观察实时波形。无需注册或安装模型。
2. 注册后给《夜航》评分或收藏，查看「为你推荐」和「我的收藏」。新曲库缺少共同反馈时会按热度补位。可用另一个账号同时给《夜航》和《街角回声》评分，再查看《夜航》的关联推荐。
3. 打开「AI音频分析」页面的频谱分析功能，上传 `backend/app/static/uploads/pymu-demo-night.wav`，查看波形、频谱和音频元数据。
4. 如需体验后台，在另一终端进入 `backend/`，执行下方命令创建管理员。命令会交互提示设置密码，至少 8 个字符。

```powershell
../.venv/Scripts/python.exe -m flask --app run create-admin admin admin@example.com
```

macOS / Linux 使用 `../.venv/bin/python`。`seed-demo` 可重复执行，同一批曲目只写入一次。可在管理后台添加自己的曲目和封面。

## 系统架构

```mermaid
flowchart LR
    Android["Android WebView"] --> User["Vue 用户端"]
    User --> API["Flask REST API"]
    Admin["Vue 管理端"] --> API
    API --> Catalog["曲库、社区与账号"]
    API --> Recs["协同过滤"]
    Catalog --> DB[("SQLite 或 MySQL")]
    Recs --> DB
    API --> Media["本地文件或 MinIO"]
    API --> Preview["SoundFile 与 NumPy FFT"]
    API --> Queue[("SQLite 分离任务队列")]
    Worker["分离 worker"] --> Queue
    Worker --> MDX["MDX23 推理子进程"]
    MDX --> Results["任务结果目录"]
    Results --> API
```

| 目录 | 职责 |
| --- | --- |
| [backend/app/api](backend/app/api/) | HTTP 路由、请求校验和 Swagger 接口文档 |
| [backend/app/models](backend/app/models/) | SQLAlchemy 模型和实体关系 |
| [backend/app/services](backend/app/services/) | 曲目互动、推荐、分离任务和演示数据 |
| [backend/app/nn](backend/app/nn/) · [模型](模型/) | 曲风推理、GTZAN 数据加载和训练脚本 |
| [前端/frontend-user](前端/frontend-user/) · [前端/frontend-admin](前端/frontend-admin/) | Vue 3、Pinia、Vue Router 和 Element Plus |
| [安卓端](安卓端/) | uni-app WebView |

### 关键实现

- **推荐计算**由[推荐服务](backend/app/services/recommend_service.py)聚合用户反馈，显式评分覆盖同一首曲目的隐式分值。[排序模块](backend/app/services/ranking.py)按曲目索引听众，只对有共同听众的曲目累加点积，计算向量长度时保留全部听众。假设两首歌各有两位听众，权重相同且只有一人重合，余弦相似度应为 0.5。这个边界条件由[单元测试](backend/tests/test_ranking.py)覆盖。
- **两种推荐场景**共用相似度计算。个人乐单按相似度加权预测偏好，同分优先选择累计相似度更高的曲目，再按热度补位，已互动曲目排在最后。曲目详情优先展示相似曲目，再补充同类和热门曲目，补位项的相似度为 `null`。当前按请求构建内存索引，适合演示规模，交互量增长后可将相邻曲目计算移到离线任务。
- **播放与频谱**采用两条处理路径。[全局播放器](前端/frontend-user/src/components/PlayerBar.vue)跨页面保留状态，用实际采样率换算波形横轴。在 44.1 kHz 下，2,048 个采样点覆盖约 46.4 毫秒。[频谱接口](backend/app/api/audio_analyzer.py)只解码上传文件的前 2,048 个采样点，完整时长从音频元数据读取。
- **分离流程**。上传后返回 `job_id`，提交后状态从 `idle` 进入 `queued`。独立 worker 原子领取队列中的任务，进入 `running`，最终标记为 `finished` 或 `failed`。Web 进程重启后仍能读取任务状态。每个任务使用独立目录保存输入和输出。[分离服务](backend/app/services/separation.py)

## API 示例

以下命令使用 Bash 语法，从仓库根目录执行。先完成演示数据初始化并保持后端运行。

```bash
curl -fsS http://127.0.0.1:5000/api/health
curl -fsS 'http://127.0.0.1:5000/api/items?page=1&per_page=10'

curl -fsS -F 'file=@backend/app/static/uploads/pymu-demo-night.wav' \
  http://127.0.0.1:5000/api/audio-analyzer/upload
```

频谱接口返回 `success`、`wave_data`、`spec_data`、`sample_rate`、`channels` 和 `duration`。请同时检查 HTTP 状态与响应中的 `success`。

| 方法 | 路径 | 用途 |
| --- | --- | --- |
| POST | `/api/auth/register` · `/api/auth/login` | 注册、登录并获取访问令牌和刷新令牌 |
| POST | `/api/auth/refresh` | 携带刷新令牌获取新的访问令牌 |
| GET | `/api/items/<id>` | 查询曲目、媒体地址和当前账户的互动状态 |
| POST | `/api/items/<id>/rate` | 提交 JSON `{"rating": 5}` |
| GET | `/api/user/collections` · `/api/recommend/personalized` | 获取收藏列表和个性化乐单 |
| GET | `/api/recommend/item-based/<id>` | 返回关联曲目，`recommendation_reason` 区分协同过滤 `collaborative`、同类 `genre` 和热门 `popular` |
| POST | `/api/music-nn/upload-analyze` | 以表单字段 `audio_file` 上传音频并识别曲风 |
| POST | `/api/audio-separate/upload` · `/api/audio-separate/separate` | 以表单字段 `audio` 上传，随后通过 `job_id` 提交 |
| GET | `/api/audio-separate/status` · `/api/audio-separate/download` | 通过 `job_id` 查状态，完成后获取播放链接 |

受保护接口使用 `Authorization: Bearer <access_token>`。续期接口在同一请求头中使用 `refresh_token`。完整请求和响应定义见本地 Swagger。

## 配置与可选功能

后端从 `backend/.env` 读取配置，默认值和可填字段见 [配置示例](backend/.env.example)。指定本地路径时可使用绝对路径，方便 Web 与 worker 从不同终端启动。

| 变量 | 默认或用途 |
| --- | --- |
| `FLASK_HOST`、`FLASK_PORT` | `127.0.0.1`、`5000` |
| `DATABASE_URL`、`DB_*` | 优先读取 `DATABASE_URL`，其次按 `DB_HOST` 等配置连接 MySQL，默认使用 `backend/pymu.sqlite3` |
| `UPLOAD_FOLDER` | 默认 `backend/app/static/uploads/`，存放本地上传文件和生成的演示音频 |
| `SECRET_KEY`、`JWT_SECRET_KEY` | 固定随机值可让服务重启后继续使用原浏览器会话和 JWT |
| `MINIO_ENDPOINT`、`MINIO_ACCESS_KEY`、`MINIO_SECRET_KEY`、`MINIO_PUBLIC_BASE` | 配置后台媒体上传的对象存储，以及浏览器可访问的媒体地址 |
| `SEPARATION_ROOT`、`MDX_PYTHON`、`MDX_CPU`、`MDX_TIMEOUT` | 任务目录、推理 Python、CPU 模式和超时秒数，默认超时 `1800` 秒 |

切换到 MySQL 前，先创建使用 `utf8mb4` 的数据库，配置连接参数，再对该数据库运行 `init-db` 和所需的初始化命令。

### 曲风识别

在仓库根目录执行 `.venv/Scripts/python.exe -m pip install -r backend/requirements-model.txt`，macOS / Linux 使用 `.venv/bin/python`。将有权使用的权重放到 `backend/app/nn/best_model_cuda.pth`，也可通过 `MUSIC_MODEL_PATH` 指定路径。若需要试听和推荐 GTZAN 曲目，还需提供 `features_30_sec_final.csv` 和 `GTZAN/genres_original/`。对应路径可通过 `MUSIC_ANNOTATIONS` 和 `MUSIC_AUDIO_DIR` 配置。

### 人声与伴奏分离

1. 安装 FFmpeg，在独立 Python 环境安装 [MDX23 依赖](backend/app/MDX23-v2-2.5-barbara/requirements.txt)，并按设备选择 `onnxruntime` 或 `onnxruntime-gpu`。
2. 按上游要求配置权重。`MDX_PYTHON` 指向独立环境的 Python 可执行文件，CPU 推理可设 `MDX_CPU=true`。
3. 保持 Web 服务运行，在另一终端进入 `backend/` 并启动 worker。

```powershell
../.venv/Scripts/python.exe -m flask --app run separation-worker
```

macOS / Linux 使用 `../.venv/bin/python`。Web 与 worker 必须共用 `SEPARATION_ROOT`，默认是 `backend/instance/separation/`。该队列按单机设计，一次执行一个任务。页面显示排队位置，失败后可在原音频保留期间点击「重试分离」。CLI 加 `--once` 可处理至多一个排队任务后退出。模型文件、来源和运行条件见 [MVSep-MDX23 说明](backend/app/MDX23-v2-2.5-barbara/README.md)。

### AI 自博弈与 Android

AI 自博弈通过 `AI_BASE_URL` 连接 Open WebUI 或兼容的聊天接口。按服务要求设置 `AI_JWT_TOKEN` 或 `AI_API_KEY`，具体模型可用 `DEEPSEEK_MODEL`、`KIMI_MODEL` 和 `DOUBAO_MODEL` 指定。

Android 端用 HBuilderX 打开 [安卓端](安卓端/)。模拟器默认通过 `10.0.2.2:5000` 访问开发机。真机联调时，把 [WebView 地址](安卓端/config.js) 指向可达的后端，并根据网络环境设置 `FLASK_HOST`。

## 测试与 CI

在 `backend/` 目录运行后端测试。

```powershell
../.venv/Scripts/python.exe -m unittest discover -s tests -v
```

CI 在 Linux 上执行后端测试，并使用 `npm ci` 分别安装和构建两套前端。测试覆盖登录续期、曲库搜索与分页、点赞收藏和评分、推荐补位、社区、媒体读取、音频频谱以及分离队列状态流转。分离队列测试使用模拟推理，实际模型的耗时、输出质量和 GPU 兼容性需要在目标环境测量。[CI 运行记录](https://github.com/yujiwei-777/pymu/actions/workflows/verify.yml)

## 常见问题

| 现象 | 检查方式 |
| --- | --- |
| 访问首页跳到了 Swagger | 确认用户端已执行 `npm run build`，且 `backend/app/static/user/index.html` 已生成 |
| 管理端无法登录 | 用 `create-admin` 建立管理员账号，并确认命令与 Web 服务使用同一个业务数据库 |
| 首页没有演示曲目 | 在正在使用的数据库上执行 `init-db`、`seed-db` 和 `seed-demo`，检查 `UPLOAD_FOLDER` 中是否生成 WAV |
| 后端启动时提示端口已用 | 修改 `backend/.env` 中的 `FLASK_PORT`。若使用 Vite 开发服务器，同时配置 `VITE_BACKEND_URL` |
| 分离任务一直排队 | 确认 worker 正在运行，且两个进程共用 `SEPARATION_ROOT` |
| 分离失败 | 查看任务目录中的 `worker.log`，检查推理解释器、FFmpeg、依赖和模型权重 |

开发前端时，分别在两个前端目录运行 `npm run dev`，默认端口为 `5001` 和 `5002`。Vite 将 `/api` 和 `/static` 请求代理到 Flask。后端地址有变化时，在对应前端目录的 `.env.local` 中设置 `VITE_BACKEND_URL`。

## 来源与许可

仓库包含项目源码和演示数据生成脚本。原始数据库、媒体、训练集、模型权重和服务凭据由各运行环境独立管理。仓库根目录目前未声明统一许可证。第三方组件及模型遵循其上游条款，来源见 [MVSep-MDX23 组件文档](backend/app/MDX23-v2-2.5-barbara/README.md)。
