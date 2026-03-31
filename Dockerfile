# ============================================================
# SmartBatch — multi-stage Docker build
#   Stage 1: Build the Vite/React frontend
#   Stage 2: Python runtime with FastAPI + built frontend
# ============================================================

# ── Stage 1: Frontend build ──────────────────────
FROM node:22-alpine AS frontend-build

WORKDIR /app

COPY package.json package-lock.json* ./
RUN npm ci

COPY index.html tsconfig*.json vite.config.ts eslint.config.js ./
COPY public/ public/
COPY src/ src/

RUN npm run build -- --mode production


# ── Stage 2: Python backend + static frontend ───
FROM python:3.13-slim AS runtime

# System deps for XGBoost / scikit-learn native libs
RUN apt-get update && \
    apt-get install -y --no-install-recommends libgomp1 && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python dependencies
COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

# Copy backend code
COPY backend/ /app/backend/

# Copy built frontend
COPY --from=frontend-build /app/dist /app/dist

# Copy dataset (so the Setup Wizard can upload it from the host)
COPY dataset/ /app/dataset/

# Persist SQLite data outside the image
VOLUME ["/app/data"]

# Env vars
ENV PYTHONUNBUFFERED=1
ENV SMARTBATCH_DB_PATH=/app/data/smartbatch.db

EXPOSE 8000

# Serve API + static frontend via uvicorn
CMD ["python", "-m", "uvicorn", "backend.main:app", "--host", "0.0.0.0", "--port", "8000"]
