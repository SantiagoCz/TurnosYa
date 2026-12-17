# TurnosYa API — Proyecto Final (Grupo SGMG. Software)

API REST para la gestión administrativa de turnos de un consultorio médico, desarrollada con FastAPI, SQLAlchemy 2.0, Alembic y PostgreSQL 18.

## Levantar el proyecto

1. **Clonar el repositorio**
```bash
git clone https://github.com/SantiagoCz/TurnosYa
cd TurnosYa
```

2. **Configurar variables de entorno**

Crear el archivo `.env` a partir de la plantilla (podés ajustar usuario, contraseña o `SECRET_KEY` si lo preferís):
```bash
cp .env.example .env
```

3. **Levantar todo el stack (PostgreSQL + migraciones Alembic + API)**

Se asume que tenés `docker compose` disponible:
```bash
docker compose up -d --build
```

Este comando levanta la base de datos `db`, espera a que esté saludable, ejecuta `alembic upgrade head` en el servicio `migrate` y finalmente inicia la API en `http://localhost:8000` (documentación interactiva Swagger en `http://localhost:8000/docs` y chequeo de salud en `http://localhost:8000/health`).

4. **Crear el primer usuario administrador**

Las cuentas de administrador no se crean desde el registro público (RF-01). Una vez levantado el stack, ejecutá:
```bash
docker compose exec api python -m scripts.crear_admin
```

5. **Modo desarrollo (opcional)**

- Para recarga automática con Docker Compose Watch:
```bash
docker compose watch
```
- Para entorno local sin contenedor:
```bash
pip install -r requirements.txt
```

6. **Linting con Ruff (RNF-07)**

- Solo verificar:
```bash
docker compose --profile dev run --rm lint
```
- Verificar y corregir automáticamente:
```bash
docker compose --profile dev run --rm lint-fix
```
