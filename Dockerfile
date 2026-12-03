FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt ./
RUN python -m pip install -r requirements.txt \
    && useradd --system --uid 10001 --no-create-home recipebook \
    && install -d -o recipebook -g recipebook /app/media /app/staticfiles

COPY . .
# Windows ZIP and Git settings can supply CRLF. Normalize the startup script in the image.
RUN sed -i 's/\r$//' scripts/start.sh
USER recipebook

EXPOSE 8000
CMD ["/bin/sh", "scripts/start.sh"]
