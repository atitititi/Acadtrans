# AcadTrans · 学术 PDF 英译中系统

基于 **PaddleOCR + PP-DocLayoutV2 + Qwen2.5** 的学术论文 PDF 自动翻译系统，将英文 PDF 翻译为中文，并打包为包含 Markdown 与图片资源的 ZIP。

---

## 项目结构

```
acadtrans/
├── backend/               # FastAPI 后端
│   ├── app/
│   │   ├── api/           # HTTP 路由
│   │   │   ├── tasks.py   # 任务增删改查 + 下载
│   │   │   └── health.py  # 健康检查
│   │   ├── core/
│   │   │   ├── config.py  # 配置（读取 .env）
│   │   │   ├── database.py# SQLAlchemy 异步数据库
│   │   │   └── celery_app.py # Celery 配置
│   │   ├── models/
│   │   │   └── task.py    # SQLAlchemy 模型
│   │   ├── schemas/
│   │   │   └── task.py    # Pydantic 请求/响应模型
│   │   ├── services/
│   │   │   ├── ocr_service.py         # 调用 PaddleOCR vLLM 接口
│   │   │   ├── translation_service.py # 分块调用 Qwen2.5 翻译
│   │   │   └── output_service.py      # 生成 MD + 资源 ZIP
│   │   └── tasks/
│   │       └── translation_task.py    # Celery 异步任务主流程
│   ├── main.py            # FastAPI 入口
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── frontend/              # Vue3 前端
│   ├── src/
│   │   ├── api/           # Axios 封装
│   │   ├── components/    # TaskCard 组件
│   │   ├── router/        # Vue Router
│   │   ├── stores/        # Pinia 状态管理
│   │   ├── types/         # TypeScript 类型
│   │   └── views/         # 页面组件
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── docker-compose.yml
├── start_dev.sh           # 一键启动开发环境
└── README.md
```

---

## 系统架构

```
用户上传 PDF
     │
     ▼
FastAPI (port 8080)
  ├── 保存文件到 uploads/
  ├── 创建数据库记录
  └── 派发 Celery 任务
          │
          ▼
     Celery Worker
       │
       ├─[1] OCR 阶段 (PaddleOCR vLLM @ port 8000)
       │      PDF → 每页截图 → OCR 识别 → 结构化文本
       │
       ├─[2] 翻译阶段 (Qwen2.5 vLLM @ port 8001)
       │      文本分块（≤2000字符）→ 逐块翻译 → 合并
       │
       └─[3] 输出阶段
              翻译结果 → ZIP（内含 Markdown + imgs）
```

---

## 快速开始

### 前置条件

| 服务 | 说明 |
|------|------|
| Python 3.11+ | 后端运行环境 |
| Node.js 20+ | 前端构建 |
| Redis | Celery 消息队列 |
| PaddleOCR vLLM | 已部署于 `http://localhost:8000/v1` |
| Qwen2.5 vLLM | 已部署于 `http://localhost:8001/v1` |

### 安装PaddleOCR

```
pip install paddlepaddle-gpu==3.2.1 --extra-index-url https://www.paddlepaddle.org.cn/packages/stable/cu126/
pip install -U "paddleocr[doc-parser]"
pip install safetensors
```

修改config.py

### 方式一：一键启动开发环境

```bash
git clone <repo>
cd acadtrans
chmod +x start_dev.sh
./start_dev.sh
```

访问：
- 前端：http://localhost:5173
- API 文档：http://localhost:8080/docs

### 方式二：手动启动

#### 1. 启动 Redis

```bash
redis-server
```

#### 2. 后端

```bash
cd backend

# 创建虚拟环境
python3.11 -m venv venv
source venv/bin/activate   # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量
cp .env.example .env
# 按需编辑 .env

# 启动 FastAPI
uvicorn main:app --host 0.0.0.0 --port 8080 --reload

# 另开终端，启动 Celery Worker
source venv/bin/activate
celery -A app.core.celery_app.celery_app worker -Q translation -c 2 --loglevel=info
```

#### 3. 前端

```bash
cd frontend
npm install
npm run dev
```

### 方式三：Docker Compose

```bash
docker compose up --build
```

---

## 配置说明（backend/.env）

```env
# AI 服务地址（与你已部署的 vLLM 一致）
PADDLE_OCR_URL=http://localhost:8000/v1
QWEN_URL=http://localhost:8001/v1
QWEN_MODEL=qwen2.5

# Qwen 上下文控制
QWEN_MAX_TOKENS=5200   # Qwen2.5 总上下文
CHUNK_SIZE=2000        # 每块字符数（保守估计）
CHUNK_OVERLAP=200      # 块间重叠（保持上下文连贯）

# 文件限制
MAX_FILE_SIZE_MB=50

# Redis
REDIS_URL=redis://localhost:6379/0
```

---

## 分块翻译机制

由于 Qwen2.5 上下文仅 5200 tokens，系统采用如下策略：

1. **段落级切分**：优先在段落边界切分，保留语义完整性
2. **字符估算**：英文约 1 token/4 字符，保守估算每块 ≤ 2000 字符
3. **上下文传递**：将上一块末尾句子作为 hint 传入下一块，避免翻译断层
4. **自动合并**：所有块翻译完成后按顺序合并，以 `\n\n` 连接

```
原文: [段落A][段落B][段落C][段落D][段落E]
                 ↓ 分块
块1: [段落A][段落B]   → 翻译 → [译A][译B]
块2: [段落C][段落D]   → 翻译 → [译C][译D]   (hint: 译B最后一句)
块3: [段落E]          → 翻译 → [译E]         (hint: 译D最后一句)
                 ↓ 合并
输出: [译A][译B][译C][译D][译E]
```

---

## API 文档

| 方法 | 路径 | 说明 |
|------|------|------|
| POST | `/api/v1/tasks/upload` | 上传 PDF，创建翻译任务 |
| GET | `/api/v1/tasks/` | 获取任务列表（支持分页、状态筛选） |
| GET | `/api/v1/tasks/{id}` | 获取任务详情 |
| GET | `/api/v1/tasks/{id}/progress` | 轮询进度（轻量） |
| GET | `/api/v1/tasks/{id}/download` | 下载翻译结果 ZIP（含 MD + 图片） |
| DELETE | `/api/v1/tasks/{id}` | 删除任务及文件 |
| GET | `/api/v1/health/services` | 检查 AI 服务连通性 |

完整交互式文档：http://localhost:8080/docs

---

## 任务状态流转

```
pending → extracting → translating → generating → completed
                                                 ↘ failed
```

| 状态 | 说明 |
|------|------|
| pending | 已入队，等待 Worker 处理 |
| extracting | OCR 识别 PDF 内容 |
| translating | 分块调用 Qwen2.5 翻译 |
| generating | 生成 ZIP 输出文件 |
| completed | 翻译完成，可下载 |
| failed | 失败，查看 error_message |

---

## 常见问题

**Q: PaddleOCR 服务不可用怎么办？**
A: 系统会自动 fallback 到 PyMuPDF 直接提取 PDF 文本（适合文字型 PDF，扫描版效果较差）。

**Q: 翻译结果里有多余的 `<think>` 内容怎么办？**
A: 系统会在翻译阶段自动清洗 `<think>...</think>`，若仍有残留请重启 Celery Worker 后重试任务。

**Q: Celery Worker 无法连接 Redis？**
A: 检查 `.env` 中 `REDIS_URL` 配置，确认 Redis 正在运行（`redis-cli ping`）。

**Q: 翻译速度慢？**
A: 增加 Celery 并发（`-c 4`），或在 `.env` 中适当增大 `CHUNK_SIZE`（需确保不超 Qwen 上下文）。
