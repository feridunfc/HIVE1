# 1. Base Image: Hafif Python 3.11 sürümü
FROM python:3.11-slim

# 2. Sistem bağımlılıklarını kur (Git vb. gerekebilir)
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 3. Çalışma dizinini ayarla
WORKDIR /app

# 4. Önce sadece requirements'i kopyala (Docker Cache avantajı için)
# (Eğer requirements.txt yoksa elle kuracağız, şimdilik pip ile manuel ekleyelim)
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt || \
    pip install --no-cache-dir pydantic pydantic-settings httpx python-dotenv colorlog asyncio

# 5. Tüm proje dosyalarını kopyala
COPY . .

# 6. Ortam değişkenlerini tanımla (Varsayılan)
ENV PYTHONPATH=/app
ENV PYTHONUNBUFFERED=1

# 7. Konteyner başladığında çalışacak varsayılan komut (Sonsuz döngüde bekler, biz içine gireriz)
CMD ["tail", "-f", "/dev/null"]