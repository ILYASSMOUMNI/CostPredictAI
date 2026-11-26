FROM python:3.11-slim-bookworm
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONPATH=/app
RUN apt-get update && apt-get install -y --no-install-recommends default-jre-headless libgomp1 && rm -rf /var/lib/apt/lists/*
COPY requirements.lock .
RUN pip install --no-cache-dir -r requirements.lock
RUN pip install --no-cache-dir psycopg2-binary==2.9.10
COPY backend backend
COPY scripts scripts
COPY ml ml
COPY data/raw data/raw
COPY data/reference data/reference
COPY alembic.ini .
RUN useradd --create-home --uid 10001 app && mkdir -p /artifacts data/processed && chown -R app:app /artifacts /app
USER app
CMD ["uvicorn","backend.app.main:app","--host","0.0.0.0","--port","8000"]


