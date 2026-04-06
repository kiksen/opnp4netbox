# -----------------------
# Stage 1: React Build
# -----------------------
FROM node:20-alpine AS frontend

WORKDIR /frontend

# React-Code kopieren
COPY ../opnp4nb-client/ ./

# Dependencies installieren & Build erzeugen
RUN npm ci
RUN npm run build

# -----------------------
# Stage 2: FastAPI Build
# -----------------------
FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends git && \
    rm -rf /var/lib/apt/lists/*


ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /backend

# sqlite Verzeichnis anlegen
RUN mkdir -p /backend/opnp4nb/opnp4nb/database

COPY ../opnp4nb/opnp4nb/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY ../opnp4nb/ ./opnp4nb

COPY --from=frontend /frontend/dist /backend/opnp4nb/opnp4nb/spa

# Port
EXPOSE 8000

CMD ["uvicorn", "opnp4nb.main:app", "--host", "0.0.0.0", "--port", "8000","--app-dir","./opnp4nb/"]



