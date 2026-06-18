# Take-Home Assignment Backend

FastAPI 后端，负责报告任务提交、状态查询、文件下载、异步 `.docx` 报告生成、结构化日志和 Alembic 数据库迁移。

## 快速开始

从项目根目录启动 PostgreSQL：

```bash
cp .env.example .env
docker compose up -d db
```

启动后端：

```bash
cd backend
cp .env.example .env
poetry install
poetry run alembic upgrade head
poetry run uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

默认服务：

- API：`http://localhost:8000`
- OpenAPI：`http://localhost:8000/docs`
- 健康检查：`GET /health`

## 目录结构

```text
backend/
├── api/             # FastAPI 路由层，只做参数映射和依赖注入
├── configs/         # pydantic-settings 配置
├── forms/           # FastAPI Form model 与上传校验
├── libs/            # 项目封装能力
├── libs/ctrl/db/    # SQLAlchemy 异步连接与会话封装
├── libs/report/     # 指标计算、图表、LLM planning、docx 写入
├── libs/uploads.py  # 上传文件落盘和 SHA-256 计算
├── libs/logging.py  # 结构化 JSON 日志
├── models/          # ORM 模型与持久层函数
├── responses/       # 响应模型
├── view_models/     # 业务编排层
├── alembic/         # 数据库迁移
├── scripts/         # 长期保留工具脚本
└── tests/           # API、指标和报告生成测试
```

## 关键配置

完整配置见 `.env.example`。本地运行时读取 `backend/.env`，Docker Compose 由项目根目录 `.env` 透传。

- `APP_NAME`：OpenAPI 应用名，默认 `Take-Home Assignment`
- `DATABASE_URL`：PostgreSQL 连接串，必须使用 `postgresql+psycopg://`
- `DATABASE_SCHEMA`：可选 schema；测试默认使用 `test_report_agent`
- `STORAGE_DIR`：任务输入、输出和图表文件目录
- `AUTO_CREATE_TABLES`：仅空库兜底时使用；常规开发和部署使用 Alembic
- `CORS_ORIGINS`：允许访问 API 的前端源，多个用英文逗号分隔
- `OPENAI_API_KEY`：可选，留空时使用确定性兜底报告文案
- `OPENAI_MODEL`：OpenAI-compatible 模型名
- `OPENAI_BASE_URL`：OpenAI SDK `base_url`
- `LLM_TIMEOUT_SECONDS`：LLM 调用超时

## 数据库与迁移

本项目使用 PostgreSQL + SQLAlchemy async + Alembic。

本地开发：

```bash
poetry run alembic upgrade head
```

容器部署：

- `backend/Dockerfile` 的启动命令会先执行 `alembic upgrade head`
- 迁移失败时后端不会继续启动
- 应用启动阶段默认不执行 `ALTER` 类 DDL

## API

### 提交任务

`POST /jobs`

请求类型：`multipart/form-data`

| 字段 | 类型 | 必填 | 说明 |
| --- | --- | --- | --- |
| `template` | `.docx` file | 是 | 报告模板 |
| `data` | `.csv` file | 是 | 停车交易明细 |
| `instructions` | string | 否 | 用户补充处理指令 |

Forms 使用 FastAPI `Form(media_type="multipart/form-data")` model 承接，路由层只接收一个 `JobUploadForm` 参数。

### 查询任务

`GET /jobs/{job_id}`

返回任务状态、生命周期时间、错误信息和完成后的 `downloadUrl`。

### 下载报告

`GET /jobs/{job_id}/download`

- 仅 `completed` 状态允许下载
- 输出文件缺失返回 `404`
- 下载文件名使用上传模板名去掉扩展名和末尾“模板”标记后的前缀

## 报告生成

后台任务入口为 `libs/report/runner.py`，报告生成核心入口为 `libs/report/generator.py`。

流程：

1. 保存上传模板和 CSV，记录 SHA-256 和模板原始文件名。
2. 创建 `queued` 任务。
3. FastAPI `BackgroundTasks` 响应后执行后台任务。
4. 解析 CSV，确定性计算六个硬性指标。
5. 构建数据画像和图表。
6. Agent 基于事实和候选观察选择报告内容。
7. 写入 `.docx`，保留模板 section，重建动态页码页脚。
8. 更新任务为 `completed` 或 `failed`。

LLM 未配置或输出未通过 grounding 校验时，使用确定性兜底文案。

## 结构化日志

后端向 stdout 输出 JSON：

- `request.submitted`
- `job.running`
- `job.completed`
- `job.failed`
- `llm.call`

`llm.call` 记录 prompt、response、model 和 latency，方便回放 agent 行为。

## 测试

测试数据库默认连接根目录 Compose 启动的 PostgreSQL：`127.0.0.1:55432`。

```bash
cd ..
cp .env.example .env
docker compose up -d db
cd backend
cp .env.example .env
poetry install
poetry run pytest
```

不依赖数据库的局部测试可以单独运行：

```bash
poetry run pytest tests/test_health_api.py tests/test_metrics.py
```

## 样例报告

```bash
poetry run python scripts/generate_sample_report.py
```

输出文件：

```text
sample_reports/停车明细分析报告_样例.docx
```
