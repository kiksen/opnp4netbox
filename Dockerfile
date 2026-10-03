# docker build -t opnp:latest .

# Stage 1: Frontend Build
FROM node:20-alpine AS frontend

WORKDIR /frontend

COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci

COPY frontend/ ./
RUN export VITE_BUILD_TIME="$(date -u +'%Y-%m-%dT%H:%M:%SZ')" && npm run build


# Stage 2: Python dependencies (uv is only used at build time)
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim AS builder

# UV_COMPILE_BYTECODE: let `uv sync` compile .pyc during build -> faster container startup.
# UV_LINK_MODE=copy: copy packages from the uv cache instead of hardlinking; avoids
#   warnings/failures since cache and venv are on different filesystems in the build.
# UV_PYTHON_DOWNLOADS=0: use the image's system Python, so the venv matches the runtime stage.
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=0

# git is needed for the netboxcustom git dependency
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*

WORKDIR /backend

# Install dependencies first (layer cache)
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

# Copy source and install project
COPY backend/ ./
RUN uv sync --frozen --no-dev


# Stage 3: Runtime
FROM python:3.14-slim-bookworm AS backend

# PYTHONDONTWRITEBYTECODE: don't write .pyc files at runtime; bytecode is precompiled
#   at build time, runtime writes would only bloat the container layer.
# PYTHONUNBUFFERED: flush stdout/stderr immediately so logs show up in `docker logs` without delay.
# PATH: run uvicorn/alembic straight from the venv built in the builder stage.
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/backend/.venv/bin:$PATH"

RUN apt-get update && apt-get install -y --no-install-recommends curl dnsutils iputils-ping && rm -rf /var/lib/apt/lists/*

WORKDIR /backend

COPY --from=builder /backend /backend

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
CMD ["uvicorn", "opnp4nb.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips=*"]
