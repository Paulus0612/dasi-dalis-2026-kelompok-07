FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
COPY requirements.txt .
RUN python -m pip install --no-cache-dir -r requirements.txt

COPY app/ ./app/
COPY etl/config/config.yaml ./etl/config/config.yaml
COPY etl/load/load.py ./etl/load/load.py
COPY models/experiments/eksperimen.csv ./models/experiments/eksperimen.csv
COPY models/kode/ ./models/kode/
COPY models/trained/best_model.joblib ./models/trained/best_model.joblib
COPY warehouse/ddl/schema.sql ./warehouse/ddl/schema.sql

EXPOSE 8000
CMD ["uvicorn", "app.model.main:app", "--host", "0.0.0.0", "--port", "8000"]
