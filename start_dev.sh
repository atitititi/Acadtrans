#!/bin/bash
# AcadTrans 开发环境一键启动脚本

set -e

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
BACKEND_DIR="$ROOT_DIR/backend"
FRONTEND_DIR="$ROOT_DIR/frontend"

echo "=========================================="
echo " AcadTrans 开发环境启动"
echo "=========================================="

# Check redis
if ! command -v redis-server &>/dev/null; then
  echo "[ERROR] Redis 未安装，请先安装 Redis"
  exit 1
fi

# Start Redis in background if not running
if ! redis-cli ping &>/dev/null 2>&1; then
  echo "[INFO] 启动 Redis..."
  redis-server --daemonize yes --logfile /tmp/redis-acadtrans.log
  sleep 1
fi
echo "[OK] Redis 运行中"

# Backend virtualenv
cd "$BACKEND_DIR"
if [ ! -d "venv" ]; then
  echo "[INFO] 创建 Python 虚拟环境..."
  python3.11 -m venv venv
fi
source venv/bin/activate

echo "[INFO] 安装 Python 依赖..."
pip install -q -r requirements.txt

# Copy .env if not exists
if [ ! -f ".env" ]; then
  cp .env.example .env
  echo "[INFO] 已创建 .env 文件（请按需修改）"
fi

# Start FastAPI backend
echo "[INFO] 启动 FastAPI 后端 (port 8080)..."
uvicorn main:app --host 0.0.0.0 --port 8080 --reload &
BACKEND_PID=$!
echo "[OK] 后端 PID: $BACKEND_PID"

# Start Celery worker
echo "[INFO] 启动 Celery Worker..."
celery -A app.core.celery_app.celery_app worker -Q translation -c 2 --loglevel=info &
WORKER_PID=$!
echo "[OK] Worker PID: $WORKER_PID"

# Frontend
cd "$FRONTEND_DIR"
if [ ! -d "node_modules" ]; then
  echo "[INFO] 安装前端依赖..."
  npm install
fi

echo "[INFO] 启动前端开发服务器 (port 5173)..."
npm run dev &
FRONTEND_PID=$!

echo ""
echo "=========================================="
echo " 服务已启动:"
echo "  前端:    http://localhost:5173"
echo "  后端:    http://localhost:8080"
echo "  API文档: http://localhost:8080/docs"
echo "=========================================="
echo ""
echo "按 Ctrl+C 停止所有服务"

# Cleanup on exit
cleanup() {
  echo ""
  echo "[INFO] 正在停止所有服务..."
  kill $BACKEND_PID $WORKER_PID $FRONTEND_PID 2>/dev/null
  echo "[OK] 已停止"
}
trap cleanup EXIT

wait
