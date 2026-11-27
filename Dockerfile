# Production Dockerfile for Threads TikTok Video Studio Pro
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive \
    AUTO_CLEANUP_HOURS=6 \
    PORT=8000

# Cài đặt FFmpeg, font tiếng Việt & thư viện hệ thống cần thiết cho OpenCV/Pillow
RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    fonts-dejavu-core \
    fonts-noto-core \
    libgl1 \
    libglib2.0-0 \
    curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Cài PyTorch bản CPU (nhẹ hơn ~1.5GB so với bản CUDA, chạy chuẩn trên Cloud VPS/Railway)
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir -r /app/requirements.txt

# Copy toàn bộ mã nguồn studio-web & tài nguyên
COPY studio-web /app/studio-web

# Tạo các thư mục lưu trữ runtime
RUN mkdir -p /app/studio-web/uploads /app/studio-web/outputs /app/studio-web/static/crops /app/VIDEO_HOAN_THANH

WORKDIR /app/studio-web

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -f http://localhost:${PORT}/health || exit 1

CMD ["python", "server.py"]
