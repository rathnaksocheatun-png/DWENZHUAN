# DWENZHUAN — Python 3.11 + LibreOffice សម្រាប់ Railway
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PORT=8080 \
    HOME=/tmp

# ដំឡើង LibreOffice, Khmer OS fonts និង libmagic
RUN apt-get update && apt-get install -y --no-install-recommends \
    libreoffice-writer \
    libreoffice-calc \
    libreoffice-impress \
    fonts-khmeros \
    fontconfig \
    libmagic1 \
    && fc-cache -f \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ដំឡើង Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# ចម្លង source code
COPY . .

# ថតបណ្ដោះអាសន្នសម្រាប់ឯកសារបម្លែង
RUN mkdir -p /tmp/conversions && chmod 1777 /tmp/conversions

EXPOSE 8080

# Flask application object: app នៅក្នុង app.py
CMD ["sh", "-c", "gunicorn --bind 0.0.0.0:${PORT:-8080} --workers 1 --timeout 600 --access-logfile - --error-logfile - app:app"]
