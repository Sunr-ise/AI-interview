# AI 模拟面试助手

C 端求职者的智能面试训练平台。支持简历解析、岗位匹配、AI 模拟面试、多维度评估报告、成长档案与会员体系。

> 版本：1.1.1  
> 文档基于当前代码库真实结构编写

---

## ✨ 核心功能

| 模块 | 说明 |
| ---- | ---- |
| 认证体系 | 手机号 + 短信验证码登录、JWT 鉴权、AES 手机号加密 |
| 简历管理 | PDF/DOC/TXT 解析、经历结构化、简历诊断与改进建议 |
| 岗位匹配 | 岗位技能要求抽取、人岗匹配度计算 |
| 模拟面试 | 多阶段面试引擎、考察点覆盖追踪、追问/去重/降级策略 |
| 评估报告 | 多维度评分、逐题点评、改进建议、PDF 导出、分享 |
| 成长档案 | 能力快照、能力雷达、面试历史沉淀 |
| 内容中心 | 知识文章、经验帖、字典配置 |
| 会员体系 | 会员套餐、订单、支付记录、配额管控 |
| 合规中心 | 用户授权、数据留存、数据删除任务、审计日志 |
| 管理后台 | 概览、用户、订单、内容配置 |

---

## 🧱 技术栈

**后端**
- Python 3.9+
- FastAPI 0.115 + Uvicorn
- SQLAlchemy 2.0 (async) + aiomysql
- MySQL 8.0（`caching_sha2_password`，需 `cryptography`）
- python-jose (JWT)、passlib (bcrypt)、pycryptodome (AES)
- APScheduler（定时任务）、WeasyPrint（PDF）、Jinja2

**前端**
- Vue 3.5 + TypeScript
- Vite 6 + unplugin-vue-components
- Ant Design Vue 4.2
- Pinia 2.3 + Vue Router 4.5
- Axios + ECharts 5 + dayjs

**AI 适配层**
- 通过 `adapters/` 抽象 LLM / ASR / TTS / PII
- 默认 `mock` 提供离线可运行体验，可切换 `openai` 等真实服务

---

## 📁 目录结构

```
1.1.1/
├─ backend/                      # FastAPI 后端
│  ├─ app/
│  │  ├─ main.py                 # 应用入口（CORS/静态/路由/异常）
│  │  ├─ config.py               # 配置（pydantic-settings）
│  │  ├─ database.py             # 异步引擎与会话（pool_pre_ping）
│  │  ├─ deps.py / security.py / exceptions.py
│  │  ├─ adapters/               # AI 适配层（llm/asr/tts/pii/mock）
│  │  ├─ models/                 # ORM 模型（按域拆分）
│  │  ├─ schemas/                # Pydantic 入参/出参
│  │  ├─ routers/                # API 路由（按域聚合到 /api）
│  │  ├─ services/               # 业务服务
│  │  │  └─ orchestration/       # 面试编排引擎（去重/降级/阶段规则）
│  │  ├─ storage/                # 本地文件存储
│  │  └─ utils/
│  ├─ uploads/                   # 上传文件目录
│  ├─ init_db.py                 # 数据库初始化脚本
│  ├─ requirements.txt
│  ├─ .env / .env.example
│  └─ run.bat
├─ frontend/                     # Vue3 前端
│  ├─ src/
│  │  ├─ api/                    # 接口封装（request.ts 为 axios 实例）
│  │  ├─ stores/                 # Pinia（user / interview）
│  │  ├─ router/                 # 路由
│  │  ├─ layouts/                # MainLayout / AdminLayout
│  │  ├─ views/                  # 页面（auth/home/resume/job/interview/
│  │  │                          #        report/growth/membership/
│  │  │                          #        content/settings/setup/admin）
│  │  ├─ assets/                 # 样式（main.css / prototype.css）
│  │  ├─ utils/ui.ts
│  │  ├─ App.vue / main.ts
│  ├─ vite.config.ts             # 端口 5173 + /api、/static 代理
│  └─ package.json
├─ schema.sql                    # 建表脚本
├─ init_data.sql                 # 初始化数据（字典/维度/示例）
├─ test_flow.sql                 # 流程测试数据
├─ start.bat                     # 一键启动（MySQL+后端+前端）
├─ 模拟面试AI助手_需求分析文档.md
└─ README.md
```

---

## 🚀 快速开始

### 环境要求

- Python 3.9+
- Node.js 18+
- MySQL 8.0（服务名建议 `MySQL80`）
- Windows（启动脚本为 `.bat`；其他平台可参考手动步骤）

### 方式一：一键启动（推荐）

双击 `start.bat`，脚本会自动：

1. 检查并启动 `MySQL80` 服务；
2. 校验 `python` / `npm` 环境，缺失 `node_modules` 时自动安装；
3. 启动后端（`127.0.0.1:8002`）与前端（`127.0.0.1:5173`）；
4. 等待前端就绪后自动打开浏览器。

启动完成后：

- 前台：http://127.0.0.1:5173
- 接口文档：http://127.0.0.1:8002/docs
- 健康检查：http://127.0.0.1:8002/health
- 默认管理员：`admin` / `admin123`
- 开发态短信验证码：`1234`

### 方式二：手动启动

#### 1. 数据库

```bash
# 登录 MySQL 后执行
CREATE DATABASE ai_interview DEFAULT CHARSET utf8mb4;
USE ai_interview;
SOURCE c:/Users/HASEE/WorkBuddy/1.1.1/schema.sql;
SOURCE c:/Users/HASEE/WorkBuddy/1.1.1/init_data.sql;
```

#### 2. 后端

```bash
cd backend
python -m pip install -r requirements.txt
# 配置 .env（参考 .env.example，改 DB_PASSWORD 为你的 MySQL 密码）
python init_db.py
python -m uvicorn app.main:app --host 0.0.0.0 --port 8002
```

#### 3. 前端

```bash
cd frontend
npm install --registry=https://registry.npmmirror.com
npm run dev
```

---

## ⚙️ 配置说明

复制 `backend/.env.example` 为 `backend/.env` 并按需修改：

| 变量 | 说明 | 默认 |
| ---- | ---- | ---- |
| `DB_HOST` / `DB_PORT` / `DB_USER` / `DB_PASSWORD` / `DB_NAME` | MySQL 连接 | `127.0.0.1` / `3306` / `root` / `root` / `ai_interview` |
| `JWT_SECRET` / `JWT_ALGORITHM` / `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT 鉴权 | 需改为随机串 / `HS256` / `10080`（7 天） |
| `AES_KEY` / `HMAC_SECRET` | 手机号 AES 加密 | 需改为 16/24/32 字节随机串 |
| `AI_PROVIDER` | AI 适配层实现 | `mock`（可切 `openai`） |
| `OPENAI_BASE_URL` / `OPENAI_API_KEY` / `OPENAI_MODEL` | 真实 LLM 配置 | 空 / 空 / `gpt-4o-mini` |
| `LOCAL_STORAGE_DIR` / `STATIC_URL_PREFIX` | 上传存储 | `./uploads` / `/static` |
| `DEV_SMS_CODE` / `SMS_PROVIDER` | 开发态短信验证码 | `1234` / `dev` |

---

## 📡 API 概览

所有业务接口统一挂在 `/api` 前缀下，响应格式统一为：

```json
{ "code": 0, "message": "ok", "data": {} }
```

| 路由前缀 | 域 | 主要能力 |
| -------- | -- | -------- |
| `/api/auth` | 认证 | 短信发送、注册、登录 |
| `/api/user` | 用户 | 个人信息、能力画像 |
| `/api/resume` | 简历 | 上传、解析、诊断、增删改查 |
| `/api/job` | 岗位 | 目标岗位、技能要求、匹配 |
| `/api/interview` | 面试 | 开场、下一题、提交作答、结束 |
| `/api/report` | 报告 | 列表、详情、重试、导出、分享 |
| `/api/growth` | 成长档案 | 能力快照、雷达、历史 |
| `/api/content` | 内容中心 | 文章、经验、字典 |
| `/api/membership` | 会员 | 套餐、订单、配额 |
| `/api/compliance` | 合规 | 授权、留存、删除、审计 |
| `/api/admin` | 管理后台 | 概览、用户、订单、内容 |
| `/health` | 公共 | 健康检查 |

交互式文档见 http://127.0.0.1:8002/docs。

---

## 🧩 关键设计

- **AI 适配层**：`adapters/` 以 `mock` 实现默认打通全流程，切换真实厂商时仅需改 `AI_PROVIDER` 与对应配置，业务层无感。
- **面试编排引擎**：`services/orchestration/` 内含阶段规则（`stage_rules`）、题目去重（`dedup`）、追问降级（`fallback`），由 `engine` 统一调度。
- **报告生成**：面试结束触发后台任务（`BackgroundTasks`）异步生成，状态字段 `status`：`0` 生成中 / `2` 已完成 / `3` 失败。
- **数据合规**：手机号 AES 加密落库；用户授权、留存策略、删除任务、审计日志完整闭环。
- **连接健壮性**：`database.py` 开启 `pool_pre_ping=True`，MySQL 服务重启后自动剔除死连接。

---

## 🛠️ 开发与排障备忘

> 来自本环境实战记录，避免重复踩坑

- 后端代码改动后**需手动重启**（`--reload` 在当前环境会崩溃）。
- SQLAlchemy 2.0.36 与 aiomysql 0.3.2 存在 `pre_ping` 重连参数不兼容，**务必使用 SQLAlchemy 2.0.52+**。
- MySQL 8 使用 `caching_sha2_password`，Python 侧必须安装 `cryptography`。
- 模型时间字段应同时给 `server_default` 与客户端 `default`/`onupdate`，并让 Base 模型 `eager_defaults=True`，避免异步会话 MissingGreenlet。
- 前端报告详情页：报告 `status=2` 即"已完成"，展示判断需用 `!== 2`，勿用 `!== 1`。
- Vite 开发服务器已代理 `/api` 与 `/static` 到 `127.0.0.1:8002`，前端代码可直接相对路径调用。

---

## 📦 构建部署

```bash
# 前端生产构建（产物在 frontend/dist）
cd frontend
npm run build
```

生产环境可用 Nginx 托管 `frontend/dist`，并将 `/api`、`/static` 反代到后端服务。

---

## 📄 许可

内部学习/演示项目，按需自取。
