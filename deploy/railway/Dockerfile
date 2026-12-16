FROM node:22-alpine AS web
WORKDIR /app
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN VITE_DASHBOARD_LOGIN=true npm run build

FROM golang:1.26-alpine AS api
WORKDIR /src
COPY backend/go.mod backend/go.sum ./
RUN go mod download
COPY backend/ ./
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/dashboard ./cmd/railway

FROM python:3.14-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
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
COPY --from=web /app/dist/ ./web/
COPY --from=api /out/dashboard ./dashboard
COPY deploy/railway/start.py ./start.py

CMD ["python", "start.py"]
