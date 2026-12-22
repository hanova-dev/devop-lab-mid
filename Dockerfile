FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    DATA_DIR=/data \
    PORT=5000 \
    PIPELINE_PANEL=0

WORKDIR /app

# Dependencies first, so this layer is reused while only the code changes.
COPY requirements.txt .
RUN pip install --no-cache-dir --retries 10 --timeout 120 -r requirements.txt

COPY . .

# Run as a normal user. A new named volume copies this ownership.
RUN useradd --create-home portal && mkdir -p /data && chown portal /data
USER portal

EXPOSE 5000
CMD ["python", "app.py"]
