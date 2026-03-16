FROM python:3.11-slim

WORKDIR /app

# 安装 uv，这是我们用来加速 Python 环境的“黑科技”
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uv/bin/

# 复制依赖配置
COPY pyproject.toml .
# 也可以直接复制 backend 的依赖
# COPY backend/requirements.txt . # 如果你有的话

# 安装依赖
RUN /uv/bin/uv pip install --system fastapi uvicorn google-genai httpx python-dotenv

# 复制后端代码
COPY backend/ ./backend/
COPY .env .

EXPOSE 8005

CMD ["python", "backend/main.py"]
