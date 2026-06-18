# Take-Home Assignment Frontend

React + TypeScript + Vite 前端。页面提供报告模板上传、CSV 上传、可选处理指令、任务状态轮询和报告下载。

## 快速开始

```bash
cp .env.example .env
npm ci
npm run dev
```

默认开发地址为 Vite 输出地址，通常是 `http://localhost:5173`。后端默认地址为 `http://localhost:8000`。

## 环境变量

```dotenv
VITE_API_BASE_URL=http://localhost:8000
```

`VITE_API_BASE_URL` 是浏览器直接访问的后端 API base URL。业务请求使用 `/jobs`、`/health` 等 path，下载链接也基于该配置生成。

## 目录结构

```text
frontend/
├── src/
│   ├── components/      # AppHeader、UploadPanel、StatusPanel、FileInput
│   ├── hooks/           # useReportJob、useServiceHealth
│   ├── utils/           # 任务状态展示工具
│   ├── api.ts           # API URL、提交、查询、健康检查
│   ├── icons.tsx        # 内嵌 SVG 图标
│   ├── types.ts         # API 响应类型
│   └── styles.css       # 页面样式
├── index.html
├── nginx.conf
├── package.json
└── vite.config.ts
```

## 脚本

```bash
npm run dev
npm run build
npm run preview
```

- `npm run dev`：启动 Vite 开发服务。
- `npm run build`：执行 TypeScript 检查并生成 `dist/`。
- `npm run preview`：预览构建产物。

## 页面行为

- 上传字段名固定为 `template` 和 `data`，与后端 `JobUploadForm` 对齐。
- `instructions` 为空时不提交该字段。
- 提交成功后立即查询任务状态。
- `queued` 和 `running` 状态下自动轮询。
- `completed` 状态展示下载按钮。
- 下载链接使用后端返回的 `downloadUrl`，再通过 `VITE_API_BASE_URL` 转成完整 URL。

## 生产部署

构建产物目录为 `dist/`，生产 Web 根目录必须指向 `dist/` 本身。

当前容器镜像使用 Nginx 托管静态资源，并保留 SPA fallback：

```nginx
location / {
    try_files $uri $uri/ /index.html;
}
```

本项目的前后端域名分离，前端 Nginx 不代理后端 API。`/api` 和 `/api/` 在 `frontend/nginx.conf` 中显式返回 `404`，避免把错误 API 请求回退成 `index.html`。

生产验收点：

- 访问首页。
- 刷新前端路由仍返回页面。
- 直接访问构建后的 JS/CSS 资源。
- 访问不存在的静态资源不应错误返回业务页面。
- 访问前端域名下 `/api/health` 应返回 `404`。
- 访问独立后端域名 `/health` 应返回 `200`。
