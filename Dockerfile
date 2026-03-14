FROM python:3.9-slim AS builder

WORKDIR /app

# Установка системных зависимостей для сборки
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    libffi-dev \
    libssl-dev \
    libmagic1 \
    ffmpeg \
    pkg-config \
    build-essential \
    python3-dev \
    libavformat-dev \
    libavcodec-dev \
    libavdevice-dev \
    libavutil-dev \
    libavfilter-dev \
    libswscale-dev \
    libswresample-dev \
    && rm -rf /var/lib/apt/lists/*

# Копирование requirements.txt и constraints.txt
COPY requirements.txt constraints.txt ./

# Обновление pip и установка базовых инструментов
RUN pip install --no-cache-dir --upgrade pip setuptools wheel

# УСТАНАВЛИВАЕМ av ОТДЕЛЬНО С ПРИНУДИТЕЛЬНОЙ ВЕРСИЕЙ
RUN pip install --no-cache-dir "av>=12.0.0" --constraint constraints.txt

# Устанавливаем aiortc (зависит от av)
RUN pip install --no-cache-dir "aiortc>=1.6.0"

# Устанавливаем остальные зависимости
RUN pip install --no-cache-dir \
    "aiohttp>=3.9.0" \
    "aiohttp-cors==0.7.0" \
    "websockets==11.0.3" \
    "fastapi==0.104.1" \
    "uvicorn[standard]==0.24.0" \
    "asyncpg==0.29.0" \
    "sqlalchemy==2.0.19" \
    "alembic==1.12.1" \
    "redis==5.0.1" \
    "cryptography==41.0.7" \
    "pycryptodome==3.19.0" \
    "python-jose[cryptography]==3.3.0" \
    "passlib[bcrypt]==1.7.4" \
    "python-multipart==0.0.6" \
    "Pillow==10.1.0" \
    "python-magic==0.4.27" \
    "aiofiles==23.2.1" \
    "firebase-admin==6.2.0" \
    "pushbullet.py==0.12.0" \
    "python-telegram-bot==20.6" \
    "prometheus-client==0.19.0" \
    "psutil==5.9.6" \
    "pytest==7.4.3"

# Финальный образ
FROM python:3.9-slim

WORKDIR /app

# Установка только runtime зависимостей
RUN apt-get update && apt-get install -y \
    libmagic1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Копирование установленных пакетов из builder
COPY --from=builder /usr/local/lib/python3.9/site-packages/ /usr/local/lib/python3.9/site-packages/
COPY --from=builder /usr/local/bin/ /usr/local/bin/

# Копирование кода приложения
COPY . .

WORKDIR /app/server

CMD ["uvicorn", "rest_api:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
