# Despliegue portátil con Docker Compose

Este flujo permite ejecutar Oracle, MongoDB (replica set `bd2rs` con `oplogSize` acotado a 128 MB) y la aplicación web FastAPI + React en **Linux, macOS o Windows** sin depender de scripts PowerShell ni DPAPI.

## Requisitos
- Docker Engine / Docker Desktop con Compose v2.
- Un archivo `.env` local (nunca versionado en Git) con las variables exigidas en `docker-compose.yml`:
  - `ORACLE_ADMIN_PASSWORD`
  - `MONGO_ADMIN_USER` y `MONGO_ADMIN_PASSWORD`
  - `WEB_DB_CONFIG`, `WEB_AUTH_CONFIG` y `WEB_LOGIN_CONFIG` (JSON de conexiones y cuentas iniciales, sin incluir credenciales reales en el repositorio).

## Variables opcionales para despliegue detrás de proxy HTTPS
- `WEB_SECURE_COOKIES=1`: activa el atributo `Secure` en la cookie de sesión.
- `WEB_ALLOWED_HOSTS=mi-dominio.pe`: agrega hosts permitidos a `TrustedHostMiddleware`.
- `WEB_EXTRA_ORIGINS=https://mi-dominio.pe`: agrega orígenes válidos para protección CSRF/Origin.

## Arranque
```bash
docker compose up --build -d
```

Luego accede a `http://127.0.0.1:8770/`. Para inicializar el esquema por primera vez en los motores del contenedor, ejecuta `scripts/implementar_bases.py`, `scripts/preparar_ubicaciones.py`, `scripts/preparar_auditoria.py` y `scripts/preparar_operacion.py` apuntando al puerto `1521` (Oracle) y `27018` (MongoDB).
