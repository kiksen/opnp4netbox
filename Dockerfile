# docker build -t opnp:latest .

# Stage 1: Frontend Build
FROM node:20-alpine AS frontend

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN export VITE_BUILD_TIME="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" && npm run build


# Stage 2: Backend
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS backend

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

RUN apt-get update && apt-get install -y --no-install-recommends git curl dnsutils iputils-ping && rm -rf /var/lib/apt/lists/*

WORKDIR /backend

# Install dependencies first (layer cache)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy source and install project
COPY backend/ ./
RUN uv sync --frozen --no-dev

# Copy frontend build artifacts into SPA directory
COPY --from=frontend /frontend/dist/index.html ./opnp4nb/spa/assets/
COPY --from=frontend /frontend/dist/assets/ ./opnp4nb/spa/assets/

RUN chmod +x docker-entrypoint.sh

EXPOSE 8000

# Runs `alembic upgrade head` before starting the app, so the DB schema is
# always migrated to match this image's version on container start.
ENTRYPOINT ["./docker-entrypoint.sh"]

# --proxy-headers/--forwarded-allow-ips: trust X-Forwarded-Proto/-For from a TLS-terminating
# reverse proxy in front of this container (e.g. deploy/caddy). Only safe because the app
# container has no directly published port in that setup - only the proxy is reachable.
CMD ["uv", "run", "uvicorn", "opnp4nb.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
