# Take-Home Assignment

Knowledge Stack Take-Home Assignment 的智能停车明细报告生成系统。系统支持上传 Word 报告模板和停车交易 CSV，后台异步生成任务，并输出可下载的 `.docx` 分析报告。

## 快速开始

```bash
cp .env.example .env
docker compose up --build
```

打开 `http://localhost:3000`，上传默认样例：

- `docs/停车明细分析报告_模板.docx`
- `docs/data.csv`

后端 API 地址为 `http://localhost:8000`，API 文档地址为 `http://localhost:8000/docs`。

## 交付内容

```text
.
├── backend/           # FastAPI 后端、Alembic 迁移、报告生成 pipeline
├── frontend/          # React + TypeScript + Vite 前端
├── docs/              # Requirements、模板、样例 CSV、架构文档
├── sample_reports/    # 样例报告输出
├── docker-compose.yml
├── .env.example
└── README.md
```

核心交付物：

- 源码：`backend/`、`frontend/`
- 需求文档：`docs/Requirements.docx`
- 输入模板：`docs/停车明细分析报告_模板.docx`
- 默认验收数据：`docs/data.csv`
- 样例报告：`sample_reports/停车明细分析报告_样例.docx`
- 架构说明：`docs/项目架构与流程说明.md`

`docs/data copy.csv` 是额外输入样例，不参与默认测试和硬性指标验收。

## API

- `POST /jobs`
  - `multipart/form-data`：`template`、`data`、可选 `instructions`
  - 返回 `{ jobId, status }`
- `GET /jobs/{job_id}`
  - 返回任务生命周期状态；完成后包含 `downloadUrl`
- `GET /jobs/{job_id}/download`
  - 任务完成后返回生成的 Word 报告
  - 下载文件名使用上传模板名去掉扩展名和末尾“模板”标记后的前缀，例如 `停车明细分析报告_模板.docx` 下载为 `停车明细分析报告.docx`
- `GET /health`
  - 返回服务健康状态

任务状态固定为 `queued`、`running`、`completed`、`failed`。

## 环境变量

根目录 `.env` 供 Docker Compose 使用，模板为 `.env.example`。后端和前端也分别提供独立模板，方便单独开发：

- `backend/.env.example`：后端本地运行配置
- `frontend/.env.example`：前端 Vite 本地运行配置

主要变量：

- `POSTGRES_DB` / `POSTGRES_USER` / `POSTGRES_PASSWORD`：Compose 内 PostgreSQL 初始化配置
- `POSTGRES_PORT`：宿主机 PostgreSQL 映射端口，默认 `55432`
- `BACKEND_PORT` / `FRONTEND_PORT`：宿主机映射端口
- `DATABASE_URL`：后端数据库连接串，Compose 默认使用 `db` 主机名
- `STORAGE_DIR`：任务输入和输出文件存储目录
- `CORS_ORIGINS`：允许访问 API 的前端源
- `OPENAI_API_KEY`：可选；配置后启用 LLM planning 路径
- `OPENAI_MODEL`：默认 `gpt-4.1-mini`
- `OPENAI_BASE_URL`：OpenAI-compatible API base URL，直接传给 OpenAI SDK 的 `base_url`
- `VITE_API_BASE_URL`：前端请求后端的 base URL，本地默认 `http://localhost:8000`

## 设计说明

实现上明确区分确定性计算和智能体推理。

后端采用轻量分层：

1. API 路由层只做 HTTP 参数映射、依赖注入和响应返回。
2. Forms 使用 FastAPI `Form` model 承接 multipart 表单和上传校验。
3. ViewModel 层负责任务创建、状态查询、下载校验和后台任务编排。
4. 持久层函数集中在 `models/`；上传保存、报告生成、日志记录等封装能力集中在 `libs/`。

确定性层负责解析 CSV、使用 `Decimal` 计算硬性指标、生成数据画像、生成真实 PNG 图表并嵌入 Word 报告。

智能体层只接收已计算事实和候选观察；当配置 `OPENAI_API_KEY` 时通过 OpenAI 官方 SDK 调用 OpenAI-compatible LLM。模型输出会经过 grounding 校验，未配置 LLM 或校验失败时使用确定性兜底文案。

## 可观测性

后端向 stdout 输出结构化 JSON 日志：

- `request.submitted`：输入 hash、上传模板文件名和任务 id
- `job.running`：任务开始
- `job.completed`：输出路径
- `job.failed`：失败原因
- `llm.call`：prompt、response、model、latency

## 本地开发

后端：

```bash
cp .env.example .env
docker compose up -d db
cd backend
cp .env.example .env
poetry install
poetry run alembic upgrade head
poetry run uvicorn main:app --reload
```

前端：

```bash
cd frontend
cp .env.example .env
npm ci
npm run dev
```

生成样例报告：

```bash
cd backend
poetry run python scripts/generate_sample_report.py
```

样例输出路径为 `sample_reports/停车明细分析报告_样例.docx`。

## 测试

测试数据库默认连接根目录 Compose 启动的 PostgreSQL：`127.0.0.1:55432`，并使用 `test_report_agent` schema 隔离测试表。

```bash
cp .env.example .env
docker compose up -d db
cd backend
cp .env.example .env
poetry install
poetry run pytest
```

测试覆盖：

- API 层 `submit -> status -> download` 流程，报告生成过程使用 mock
- 表单文件扩展名校验
- 下载文件名与模板名前缀一致
- 基于 `docs/data.csv` 的六个硬性指标断言
- 报告生成冒烟测试，校验 `.docx` 内容、页码域和内嵌图表

## 前端生产部署

前端构建命令为 `npm run build`，构建产物目录为 `frontend/dist/`。生产静态站点的 Web 根目录必须指向 `dist/` 本身，不要指向仓库根目录或 `frontend/src/`。

前后端服务域名分离，不通过前端 Nginx 合并后端 API。当前容器部署中，`frontend/nginx.conf` 只托管 React 静态资源和 SPA fallback；浏览器根据 `VITE_API_BASE_URL` 直接请求独立后端，例如本地默认 `http://localhost:8000`。

生产 Nginx / 宝塔前端站点可按以下规则配置：

```nginx
location = /api {
    return 404;
}

location ^~ /api/ {
    return 404;
}

location = /index.html {
    add_header Cache-Control "no-cache";
    try_files /index.html =404;
}

location ~* \.(?:js|css|png|jpg|jpeg|gif|svg|webp|ico|woff2?)$ {
    expires 1y;
    add_header Cache-Control "public, max-age=31536000, immutable";
    try_files $uri =404;
}

location / {
    try_files $uri $uri/ /index.html;
}
```

上线验收点：

- 访问首页
- 刷新一个前端深层路由
- 直接访问一条构建后的 JS 或 CSS 资源
- 访问前端域名下的 `/api/health`，确认返回 404，避免 API 被前端域名吞掉
- 访问不存在的静态资源，确认返回 404 而不是 `index.html`
- 访问独立后端域名的 `/health`，例如 `http://localhost:8000/health`

## 样例硬性指标

基于提供的 `docs/data.csv`：

- 总交易笔数：`3674`
- 应收总金额：`105795.0`
- 实收总金额：`57397.5`
- 实际抵扣总额：`48285.0`
- 实收率：`54.3%`
- 主要支付方式：`微信 ×1435`

## 许可证

GPLv3。详见 `LICENSE`。
