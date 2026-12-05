# PyMu · 音乐推荐与音频分析系统

PyMu 是一个可在本地完整体验基础功能的音乐应用，包含曲库、在线播放、个性化推荐、评论收藏和管理后台。音频工具支持波形与频谱分析，也可接入曲风识别和人声分离模型。

**Python 3.12 · Flask / SQLAlchemy · Vue 3 / Pinia / Vite · SQLite / MySQL · NumPy / SoundFile**

[快速体验](#快速体验) · [系统架构](#系统架构) · [工程改进](#工程改进) · [测试与验证](#测试与验证)

## 快速体验

需要 Python 3.12 和 Node.js 22。以下命令在仓库根目录的 PowerShell 中执行。

```powershell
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

在 macOS 或 Linux 上，从仓库根目录使用 `.venv/bin/python` 安装依赖。执行 `cd backend` 后，使用 `../.venv/bin/python` 运行 Flask 命令和 `run.py`。

| 入口 | 用途 |
| --- | --- |
| [用户端](http://127.0.0.1:5000/) | 首页展示三首脚本合成的演示曲目。注册后可打开曲目详情、试听、评分和收藏 |
| [管理端](http://127.0.0.1:5000/static/admin/index.html) | 查看统计、管理曲库和社区内容。另开终端，在 `backend/` 下执行 `../.venv/Scripts/python.exe -m flask --app run create-admin admin admin@example.com` 设置账号密码 |
| [Swagger](http://127.0.0.1:5000/api/docs) | 查看 API 并试发请求 |

演示只需要本地 SQLite 和生成的 WAV 文件。在用户端的音频分析工具里，可上传 `backend/app/static/uploads/` 中的演示 WAV 查看波形和频谱。

## 系统架构

```mermaid
flowchart LR
    User["Vue 用户端 / Android WebView"] --> API["Flask REST API"]
    Admin["Vue 管理端"] --> API
    API --> Catalog["曲库、社区、账号与推荐"]
    Catalog --> DB[("SQLite / MySQL")]
    API --> Media["本地媒体 / 可选 MinIO"]
    API --> Preview["波形与 FFT 频谱"]
    API --> Queue[("SQLite 分离任务队列")]
    Worker["独立分离进程"] --> Queue
    Worker --> MDX["MDX23 推理子进程"]
    API --> Results["每个任务的音频结果目录"]
    MDX --> Results
```

| 代码入口 | 职责 |
| --- | --- |
| [应用工厂](backend/app/__init__.py) · [CLI](backend/app/cli.py) | 装配配置、数据库、鉴权与 API。提供初始化、演示和后台任务命令 |
| [HTTP 接口](backend/app/api/) · [数据模型](backend/app/models/) | 请求校验、响应格式与数据库实体 |
| [推荐服务](backend/app/services/recommend_service.py) | 聚合行为和显式评分，按物品余弦相似度预测兴趣。无交互记录时回退到热门曲目 |
| [分离任务](backend/app/services/separation.py) | 持久化排队、原子领取、任务超时与结果目录隔离 |
| [用户端](前端/frontend-user/) · [管理端](前端/frontend-admin/) · [安卓端](安卓端/) | 面向听众和管理员的界面，安卓端通过 WebView 复用用户端 |

## 工程改进

项目起源于寒假实习小组作业，本仓库记录后续维护和架构重构。

- **缩小运行依赖**。基础服务使用 SQLite、本地文件和 SoundFile。模型、对象存储和外部 AI 服务按需接入。
- **把长任务移出 Web 进程**。分离接口记录任务，独立进程通过 SQLite 原子领取。上传和结果按任务隔离，Web 重启后可以继续查询已保存的状态。
- **减少无效工作**。曲库查询预加载分类并加上稳定分页顺序。播放器复用 AudioContext，收起后停止绘制。频谱预览只解码绘图需要的前 2,048 个采样点。
- **让演示可复现**。CLI 生成三首可播放的样例，回归测试验证登录续期、推荐分页、音频访问和任务生命周期。GitHub Actions 构建两套 Vue 应用并运行后端测试。

## 可选能力

将 [配置示例](backend/.env.example) 复制为 `backend/.env` 后填写所需变量。设置固定的随机 `SECRET_KEY` 和 `JWT_SECRET_KEY` 可保留重启前的会话和 JWT。

| 能力 | 配置与运行 |
| --- | --- |
| MySQL / MinIO | 先创建使用 `utf8mb4` 的业务数据库，填写 `DB_*` 并执行 `init-db`。配置 `MINIO_*` 后，后台上传写入对象存储 |
| 曲风识别 | 安装 [模型依赖](backend/requirements-model.txt)，把合法取得的 `best_model_cuda.pth` 放入 `backend/app/nn/`。试听和推荐 GTZAN 曲目还需同目录的 `features_30_sec_final.csv` 和 `GTZAN/genres_original/` |
| 人声分离 | 安装 FFmpeg，在独立 Python 环境安装 [MDX23 依赖](backend/app/MDX23-v2-2.5-barbara/requirements.txt)、适配设备的 ONNX Runtime 和模型权重。设置 `MDX_PYTHON`，必要时添加 `MDX_CPU=true`，再在 `backend/` 下执行 `../.venv/Scripts/python.exe -m flask --app run separation-worker` |
| AI 自博弈 | 设置 `AI_BASE_URL` 及服务端凭据，接入 Open WebUI 或兼容聊天接口 |
| Android / 模型训练 | 用 HBuilderX 打开 [安卓端](安卓端/)。模拟器默认访问宿主机 `10.0.2.2:5000`。训练脚本和依赖位于 [模型目录](模型/) |

分离任务按单机部署设计，Web 与分离进程需共用 `SEPARATION_ROOT`，默认在 `backend/instance/separation/`。分离进程逐个领取任务，定期清理过期记录和文件。完整推理需要额外模型和运行环境。上游说明见 [MVSep-MDX23 组件文档](backend/app/MDX23-v2-2.5-barbara/README.md)。

## 测试与验证

在 `backend/` 下运行 `../.venv/Scripts/python.exe -m unittest discover -s tests -v`。分离任务测试用模拟推理验证排队、重启恢复、失败处理和结果播放。真实模型的音质、性能与 GPU 兼容性须在目标环境评估。

仓库仅包含源码和可生成的演示数据。原始数据库、媒体、训练集、模型权重和服务凭据由各运行环境单独管理。
