# PyMu 音乐推荐系统

寒假实习小组作业。项目提供音乐目录与播放、评分收藏、个性化推荐、乐评社区和后台管理。音频工具支持频谱分析，可选接入曲风分类、AI 自博弈及 MDX23 人声和伴奏分离。

| 目录 | 内容 |
| --- | --- |
| `backend/` | Flask REST API、数据库模型、推荐服务和音频处理 |
| `前端/frontend-user/` | Vue 用户端 |
| `前端/frontend-admin/` | Vue 管理端 |
| `安卓端/` | uni-app WebView |
| `模型/` | GTZAN 分类模型训练脚本 |

## 本地运行

需要 Python 3.12 和 Node.js 20 或以上版本。以下命令在 PowerShell 中从仓库根目录执行。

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
../.venv/Scripts/python.exe -m flask --app run create-admin admin admin@example.com
../.venv/Scripts/python.exe run.py
```

`create-admin` 会提示输入管理员密码。`seed-db` 初始化音乐分类。可以通过管理端添加音乐和封面。使用 Bash 时，将虚拟环境的 Python 路径换成 `.venv/bin/python`，并以 `cd backend` 进入后端目录。

| 入口 | 地址 |
| --- | --- |
| 用户端 | http://127.0.0.1:5000/ |
| 管理端 | http://127.0.0.1:5000/static/admin/index.html |
| API 文档 | http://127.0.0.1:5000/api/docs |
| 健康检查 | http://127.0.0.1:5000/api/health |

开发时，两套前端可在各自目录运行 `npm run dev`，端口分别为 5001 和 5002。Vite 会把 `/api` 和 `/static` 转发到后端。后端地址变化时，在对应前端的 `.env.local` 中设置 `VITE_BACKEND_URL`。

## 可选配置

将 `backend/.env.example` 复制为 `backend/.env` 后填写所需配置。设置固定的 `JWT_SECRET_KEY` 可让登录会话在服务重启后继续使用。

- **数据库与存储**。默认数据库是 `backend/pymu.sqlite3`，上传保存到 `backend/app/static/uploads/`。连接 MySQL 时，先创建使用 `utf8mb4` 的数据库，填写 `DB_*` 配置，再执行 `init-db`。接入 MinIO 时填写 `MINIO_*` 配置，并确保客户端能够读取返回的对象 URL。
- **曲风识别**。从仓库根目录安装 `backend/requirements-model.txt`，将原压缩包中的 `best_model_cuda.pth` 放到 `backend/app/nn/`。曲风识别可独立运行。若要试听和推荐 GTZAN 曲目，同目录还需要 `features_30_sec_final.csv` 和 `GTZAN/genres_original/`。启动后，首次使用时才会加载模型和必要的曲目索引。
- **音频分离**。安装 FFmpeg，将 `backend/app/MDX23-v2-2.5-barbara/requirements.txt` 安装到独立 Python 环境，再按设备安装 `onnxruntime` 或 `onnxruntime-gpu`。将 `MDX_PYTHON` 指向该环境的 Python 路径。CPU 环境可设置 `MDX_CPU=true`。模型权重放在 MDX23 的 `models/` 下，原压缩包中有 MDX23C、Kim Mel-Roformer 和 BS-Roformer 权重。组件也可能在首次推理时联网下载所需权重。当前分离任务在单个 Flask 进程内维护，同一时间运行一个任务。
- **AI 自博弈**。通过 `AI_BASE_URL` 连接 Open WebUI 或兼容的聊天接口。凭据设置在服务端的 `AI_JWT_TOKEN` 和 `AI_API_KEY` 中。可用 `DEEPSEEK_`、`KIMI_`、`DOUBAO_` 开头的变量为每个服务单独设置地址、模型和凭据。
- **安卓端**。用 HBuilderX 打开 `安卓端/`。安卓模拟器默认通过 `10.0.2.2` 访问主机。真机调试时，将 `安卓端/config.js` 中的地址改为电脑局域网地址，设置 `FLASK_HOST=0.0.0.0` 并让手机与电脑处于同一网络。
- **重新训练**。在 `模型/` 安装该目录的依赖，将训练集和独立测试集放入 `GTZAN/genres_original/` 与 `GTZAN_TEST/genres_original/`，然后运行 `python recommend.py`。训练输出保留在本机。

仓库包含项目源码与启动说明。原小组数据、数据库导出、媒体上传内容及模型权重请从有权访问的来源获取。MVSep-MDX23 的原项目来源和版本信息见 [组件说明](backend/app/MDX23-v2-2.5-barbara/README.md)。

## 验证

在 `backend/` 下运行 `../.venv/Scripts/python.exe -m unittest discover -s tests -v`，覆盖登录续期、推荐分页、文件上传与播放、频谱分析及分离任务隔离。
