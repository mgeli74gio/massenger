
FROM python:3.9-slim

WORKDIR /app

# Установка системных зависимостей для WebRTC и криптографии
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    libffi-dev \
    libssl-dev \
    libmagic1 \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Копирование requirements.txt и установка зависимостей
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Копирование всего проекта
COPY . .

# Переход в директорию сервера (предполагая, что серверный код в /app/server)
WORKDIR /app/server

# Команда для запуска FastAPI приложения через uvicorn
# (замените "main:app" на правильный импорт вашего FastAPI приложения)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]