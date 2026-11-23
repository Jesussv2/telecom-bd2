# syntax=docker/dockerfile:1

FROM node:22-alpine AS web-build
WORKDIR /src/web
COPY web/package.json web/package-lock.json ./
RUN npm ci --ignore-scripts
COPY web/ ./
RUN npm run build

FROM python:3.13-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TELECOM_WEB_PORT=8770
WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/* \
    && useradd --create-home --shell /usr/sbin/nologin appuser

COPY web_api/requirements.txt ./web_api/requirements.txt
RUN pip install --no-cache-dir -r web_api/requirements.txt

COPY app ./app
COPY web_api ./web_api
COPY scripts/modelo_telecom.py ./scripts/modelo_telecom.py
COPY scripts/__init__.py ./scripts/__init__.py
COPY --from=web-build /src/web/dist ./web/dist

RUN mkdir -p /app/runtime && chown -R appuser:appuser /app
USER appuser

EXPOSE 8770
CMD ["python", "-m", "uvicorn", "web_api.server:create_app", "--factory", "--host", "0.0.0.0", "--port", "8770"]
