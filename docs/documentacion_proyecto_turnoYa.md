# Documentación Integral del Proyecto — TurnosYa API

**Institución:** Silicon Misiones · Bootcamp Python Backend  
**Grupo:** SGMG. Software  
**Proyecto:** `turnoYa` — Gestión administrativa de turnos de consultorio médico (MVP de validación)  
**Repositorio:** https://github.com/SantiagoCz/TurnosYa  
**Estado:** 100% de requisitos funcionales (`RF-01` a `RF-08`) y no funcionales (`RNF-01` a `RNF-08`) integrados en `main`.

---

## 1. Equipo y División de Responsabilidades

| Rol | Integrante | Usuario GitHub | Áreas y Requisitos Cubiertos |
| :--- | :--- | :--- | :--- |
| **Dev 1** | **Mauricio Cruz** | `IconLAS` | Infraestructura, Docker/Compose, PostgreSQL 18, entorno, Ruff y README (`RNF-01`, `RNF-06`, `RNF-07`, `RNF-08`). |
| **Dev 2** | **Gustavo Ocampo** | `gargolax79` | Configuración base, modelo de datos SQLAlchemy 2.0, migraciones Alembic, manejo global de excepciones, módulo de Turnos y módulo de Disponibilidad y Agenda (`RNF-02`, `RF-04`, `RF-05`, `RF-06`, `RF-07`, `RF-08`). |
| **Dev 3** | **Santiago Czarny** | `SantiagoCz` | Autenticación (bcrypt + JWT), autorización por roles y permisos, rate limiting, script de admin inicial y ABMs de Usuarios, Especialidades, Profesionales, Pacientes y Horarios (`RNF-03`, `RNF-04`, `RNF-05`, `RF-01`, `RF-02`, `RF-03`). |

*(Originalmente el equipo contaba con un cuarto rol para ABMs, disponibilidad y agenda; tras la reorganización del grupo, Santiago asumió `RF-02` y `RF-03` y Gustavo asumió `RF-04` y `RF-08` para garantizar el 100% del SRS).*

---

## 2. Arquitectura General del Sistema

El proyecto aplica una **arquitectura en capas** con dependencias unidireccionales (`Routers → Services → Repositories → Models → PostgreSQL 18`), empaquetada con Docker Compose para levantar todo el stack con un único comando.

```mermaid
flowchart TB
    Client["Cliente HTTP (Swagger UI / Frontend)"] --> API["Contenedor api (FastAPI + Uvicorn)"]

    subgraph FastAPI ["Aplicación app/"]
        direction LR
        R["Routers (app/routers/)<br/>HTTP, Schemas, Rate Limit, Depends"] --> S["Services (app/services/)<br/>Reglas de negocio y permisos"]
        S --> Repo["Repositories (app/repositories/)<br/>Consultas SQLAlchemy 2.0"]
        Repo --> M["Models (app/models/)<br/>6 entidades ORM + Constraints"]
        S -.->|"raise DomainError"| H["Exception Handlers (app/exceptions/)<br/>JSON 401/403/404/409/422/429"]
    end

    API --> FastAPI
    M -->|"psycopg2"| DB[("Contenedor db<br/>PostgreSQL 18")]
    Mig["Contenedor migrate<br/>alembic upgrade head"] -->|"Esquema versionado"| DB
```

### Matriz de Cumplimiento del SRS

| Código | Requisito del SRS | Responsable | Estado |
| :--- | :--- | :--- | :---: |
| **RF-01** | Registro público de paciente e inicio de sesión (admin/profesional no públicos) | Santiago (Dev 3) | ✅ |
| **RF-02** | Alta, edición y desactivación de profesionales y especialidades (admin) | Santiago (Dev 3) | ✅ |
| **RF-03** | Definición de horarios de atención por profesional (admin) | Santiago (Dev 3) | ✅ |
| **RF-04** | Consulta de horarios libres de un profesional en una fecha | Gustavo (Dev 2) | ✅ |
| **RF-05** | Reserva de turnos por paciente (propio) o administrador (para un paciente) | Gustavo (Dev 2) | ✅ |
| **RF-06** | Impedir doble turno activo, fuera de horario y en el pasado | Gustavo (Dev 2) | ✅ |
| **RF-07** | Cancelación de turnos (paciente propio / admin cualquiera) liberando el horario | Gustavo (Dev 2) | ✅ |
| **RF-08** | Agenda del profesional filtrada por fecha y marcado `atendido` / `ausente` | Gustavo (Dev 2) | ✅ |
| **RNF-01** | PostgreSQL como base de datos corriendo en Docker | Mauricio (Dev 1) | ✅ |
| **RNF-02** | Modelos SQLAlchemy + migraciones Alembic (nunca `create_all()`) | Gustavo (Dev 2) | ✅ |
| **RNF-03** | Roles con permisos diferenciados y verificación de propiedad | Santiago (Dev 3) + Gustavo (Dev 2) | ✅ |
| **RNF-04** | Contraseñas hasheadas con bcrypt y JWT en rutas protegidas | Santiago (Dev 3) | ✅ |
| **RNF-05** | Rate limiting en login y registro con `slowapi` | Santiago (Dev 3) | ✅ |
| **RNF-06** | Variables de entorno leídas con Pydantic Settings (`BaseSettings`) | Mauricio (Dev 1) + Gustavo (Dev 2) | ✅ |
| **RNF-07** | `ruff check .` sin errores sobre todo el proyecto | Mauricio (Dev 1) + equipo | ✅ |
| **RNF-08** | `docker compose up -d --build` levanta base + migración + API en un comando | Mauricio (Dev 1) + Gustavo (Dev 2) | ✅ |

---

## 3. Dev 1 — Mauricio Cruz (`IconLAS`) · Infraestructura y Despliegue

Responsable de que el proyecto se ejecute de forma reproducible en cualquier máquina con Docker Compose, sin pasos manuales ni configuraciones hardcodeadas.

### Archivos principales

- **[Dockerfile](../Dockerfile)**:
  - Imagen base `python:3.12.16-slim`, `WORKDIR /app`.
  - Copia e instala `requirements.txt` primero (aprovechando caché de capas de Docker) con `--no-cache-dir`.
  - Copia todo el proyecto (`COPY . .`, respetando `.dockerignore` que excluye `.venv/`, `.git/`, `.env`, cachés).
  - Crea y ejecuta como usuario sin privilegios (`appuser`, buena práctica de seguridad en contenedores).
  - Expone el puerto `8000` y arranca `uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload`.
- **[compose.yaml](../compose.yaml)**:
  - **`db`**: imagen oficial `postgres:18`, volumen persistente `pgdata:/var/lib/postgresql`, `healthcheck` con `pg_isready` cada 5 segundos.
  - **`migrate`**: construye la imagen de la app, ejecuta `alembic upgrade head` solo cuando `db` está `service_healthy`, con `restart: "no"`. Al ser Alembic idempotente, en arranques sucesivos detecta que ya está en `head` y finaliza sin tocar datos.
  - **`api`**: depende de `db` (`service_healthy`) **y** de `migrate` (`service_completed_successfully`), publica `8000:8000`, monta `./app:/app/app` y configura `develop.watch` (`target: /app/app`).
  - **`lint` y `lint-fix`**: servicios bajo `profiles: [dev]` para ejecutar `ruff check .` y `ruff check . --fix` sin necesidad de instalar Python localmente.
- **[.env.example](../.env.example)** y **[.dockerignore](../.dockerignore)**:
  - Plantilla de variables (`POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, `DATABASE_URL` con valores directos para compatibilidad con `env_file` de Compose, y `SECRET_KEY`).
- **[requirements.txt](../requirements.txt)** y **[README.md](../README.md)**:
  - Dependencias consolidadas del stack (`fastapi`, `uvicorn`, `SQLAlchemy`, `alembic`, `psycopg2-binary`, `pydantic-settings`, `bcrypt`, `pyjwt`, `slowapi`, `ruff`, `pytest`).
  - Guía de arranque en 4 pasos (`git clone` → `cp .env.example .env` → `docker compose up -d --build` → `docker compose exec api python -m scripts.crear_admin`).

### Flujo de arranque de contenedores (RNF-08)

```mermaid
sequenceDiagram
    participant DC as docker compose up -d --build
    participant DB as db (PostgreSQL 18)
    participant MIG as migrate (Alembic)
    participant API as api (FastAPI)

    DC->>DB: Inicia PostgreSQL 18
    loop Healthcheck cada 5s
        DB-->>DB: pg_isready -h 127.0.0.1
    end
    DB-->>MIG: service_healthy
    MIG->>DB: alembic upgrade head (crea/actualiza tablas)
    MIG-->>API: service_completed_successfully (exit 0)
    API->>API: uvicorn app.main:app :8000 (/health = ok)
```

---

## 4. Dev 2 — Gustavo Ocampo (`gargolax79`) · Modelo de Datos, Turnos, Disponibilidad y Agenda

Responsable de la capa de persistencia (modelos ORM + migraciones Alembic), el manejo global de errores de dominio y el núcleo operativo de turnos (`RF-04` a `RF-08`).

### 4.1 Configuración, Base de Datos y Excepciones

- **[app/config.py](../app/config.py)**: clase `Settings(BaseSettings)` (`pydantic-settings`, RNF-06). Valida `database_url` y `secret_key` al iniciar, con valores por defecto para `algorithm="HS256"` y `access_token_expire_minutes=30`, y `extra="ignore"` para convivir con variables de PostgreSQL en `.env`.
- **[app/database.py](../app/database.py)**: `Base(DeclarativeBase)`, `engine`, `SessionLocal(autocommit=False, autoflush=False)` y dependencia generadora `get_db()` con `try / yield / finally: db.close()`. Nunca usa `create_all()`.
- **[app/exceptions/domain.py](../app/exceptions/domain.py)** y **[app/exceptions/handler.py](../app/exceptions/handler.py)**: jerarquía `DomainError` con `status_code` propio (`401`, `403`, `404`, `409`, `422`) + handlers globales registrados en `app/main.py` que devuelven respuestas JSON uniformes (`status`, `error`, `message`, `detail`, `path`), incluyendo `422` de validación Pydantic, `429` de `slowapi` y captura `500` con `logger.exception` sin filtrar detalles internos.

### 4.2 Modelo de Datos SQLAlchemy 2.0 y Migraciones Alembic (RNF-02)

```mermaid
erDiagram
    USUARIOS ||--o| PROFESIONALES : "1:0..1"
    USUARIOS ||--o| PACIENTES : "1:0..1"
    ESPECIALIDADES ||--o{ PROFESIONALES : "1:N"
    PROFESIONALES ||--o{ HORARIOS_ATENCION : "1:N"
    PROFESIONALES ||--o{ TURNOS : "1:N"
    PACIENTES ||--o{ TURNOS : "1:N"

    USUARIOS {
        int id PK
        string email UK
        string password_hash
        string rol "CHECK admin/prof/pac"
        bool activo
    }
    ESPECIALIDADES {
        int id PK
        string nombre UK
        bool activo
    }
    PROFESIONALES {
        int id PK
        int usuario_id FK, UK
        int especialidad_id FK
        string nombre
        string apellido
        string matricula UK
        int duracion_turno_minutos "CHECK > 0"
        bool activo
    }
    PACIENTES {
        int id PK
        int usuario_id FK, UK
        string nombre
        string apellido
        string documento UK
        string telefono
    }
    HORARIOS_ATENCION {
        int id PK
        int profesional_id FK
        int dia_semana "CHECK 0..6"
        time hora_desde
        time hora_hasta "CHECK desde < hasta"
    }
    TURNOS {
        int id PK
        int profesional_id FK
        int paciente_id FK
        datetime fecha_hora
        string estado "CHECK reservado/cancelado/atendido/ausente"
        string motivo
    }
```

- **Decisiones clave del modelo** ([app/models/](../app/models/)):
  - `duracion_turno_minutos` fija en `Profesional` (SRS §8): asegura grilla uniforme y sin superposiciones parciales.
  - **Índice único parcial en PostgreSQL** (`uq_turnos_profesional_fecha_activo` sobre `(profesional_id, fecha_hora) WHERE estado != 'cancelado'`): impide doble turno incluso bajo concurrencia simultánea, pero libera el horario automáticamente al cancelar sin perder el registro histórico.
  - **Alembic** ([alembic.ini](../alembic.ini), [alembic/env.py](../alembic/env.py), [alembic/versions/e3a170f40073_crear_tablas_iniciales.py](../alembic/versions/e3a170f40073_crear_tablas_iniciales.py)): lee `DATABASE_URL` desde `settings`, importa `app.models` y aplica `upgrade()` / `downgrade()` en orden de claves foráneas.

### 4.3 Módulo de Turnos (`RF-05`, `RF-06`, `RF-07`)

- **Archivos:** [app/schemas/turno.py](../app/schemas/turno.py), [app/repositories/turno_repository.py](../app/repositories/turno_repository.py), [app/services/turno_service.py](../app/services/turno_service.py), [app/routers/turnos.py](../app/routers/turnos.py).
- **Reglas implementadas:**
  - **Reserva (`POST /turnos`)**: paciente reserva solo para sí mismo (ignora/bloquea `paciente_id` ajeno con `403`); administrador debe indicar `paciente_id` (`422` si falta); profesional recibe `403`.
  - **Validaciones RF-06**: profesional, usuario y especialidad activos (`409`); fecha/hora futura normalizada a hora local (`409`); alineación exacta con `HorarioAtencion` y múltiplo de `duracion_turno_minutos` (`409`); doble protección contra concurrencia (chequeo previo + `try/except IntegrityError` con `db.rollback()` → `409`).
  - **Consulta y cancelación (`GET /turnos`, `GET /turnos/{id}`, `PATCH /turnos/{id}/cancelar`)**: alcance estricto por rol y propiedad en un solo `WHERE` (`404` anti-enumeración si un paciente pide un turno ajeno). Solo se cancelan turnos en estado `reservado` (`409` en otro estado), liberando el slot al instante.

### 4.4 Módulo de Disponibilidad y Agenda Profesional (`RF-04`, `RF-08`)

- **Archivos:** [app/schemas/agenda.py](../app/schemas/agenda.py), [app/repositories/agenda_repository.py](../app/repositories/agenda_repository.py), [app/services/agenda_service.py](../app/services/agenda_service.py), [app/routers/agenda.py](../app/routers/agenda.py).
- **Disponibilidad (`GET /profesionales/{profesional_id}/disponibilidad?fecha=YYYY-MM-DD`, RF-04)**:
  - Accesible a cualquier usuario autenticado (`CurrentUser`).
  - Valida profesional existente (`404`) y activo junto a su usuario y especialidad (`409`).
  - Genera la grilla de cada franja de `HorarioAtencion` con `while slot + duracion <= limite`, excluyendo horarios pasados y los turnos no cancelados del día (consultados en un `set[datetime]`).
- **Agenda y atención (`GET /agenda?fecha=YYYY-MM-DD`, `PATCH /agenda/turnos/{turno_id}/estado`, RF-08)**:
  - Exclusivo para rol `profesional` (`exigir_profesional` → `administrador` y `paciente` reciben `403`, cumpliendo SRS §2.1: *"el administrador no puede registrar que un paciente fue atendido"*).
  - Identifica al profesional desde `usuario_actual.id` (imposible ver agendas de colegas).
  - Permite marcar turnos propios en estado `reservado` únicamente como `atendido` o `ausente` (`404` anti-enumeración para turnos ajenos; `409` para estados o transiciones inválidas).

### 4.5 Pruebas de Integración contra PostgreSQL 18 Real

- [tests/conftest.py](../tests/conftest.py): usa PostgreSQL 18 real (validando `CHECK`, FKs e índice único parcial) y limpia tablas con `TRUNCATE ... RESTART IDENTITY CASCADE` entre tests sin tocar `alembic_version`.
- [tests/services/test_turno_service.py](../tests/services/test_turno_service.py), [tests/test_turnos_api.py](../tests/test_turnos_api.py) y [tests/test_agenda.py](../tests/test_agenda.py): **25 tests** de integración cubriendo todo el ciclo de vida de turnos, concurrencia en DB, disponibilidad sincronizada con reservas/cancelaciones, agenda profesional y flujos con JWT reales.

---

## 5. Dev 3 — Santiago Czarny (`SantiagoCz`) · Seguridad, Roles y ABMs

Responsable de la autenticación, control de acceso por roles, rate limiting, alta inicial del administrador y los módulos de gestión de usuarios, especialidades, profesionales, pacientes y horarios (`RF-01` a `RF-03`, `RNF-03` a `RNF-05`).

### 5.1 Seguridad, Dependencias y Rate Limiting

- **[app/core/security.py](../app/core/security.py)**:
  - Hashing de contraseñas con **bcrypt costo 12** (`hash_password`, `verify_password`). Nunca se guardan ni devuelven contraseñas en texto plano.
  - Tokens **JWT (`HS256`)** con PyJWT (`create_access_token`, `decode_access_token`), exigiendo claims `sub` y `exp` obligatorios.
- **[app/services/auth_service.py](../app/services/auth_service.py)**:
  - Ejecuta `verify_password` contra `_HASH_FICTICIO` incluso cuando el email no existe, mitigando ataques de enumeración por tiempo de respuesta (*timing attack*).
  - Bloquea cuentas inactivas con `401 UserNotAvailableError`.
- **[app/core/rate_limit.py](../app/core/rate_limit.py)**:
  - Instancia de `Limiter(key_func=get_remote_address)` (`slowapi`, RNF-05), aplicada con `@limiter.limit("5/minute")` en **`POST /auth/login`** y **`POST /pacientes`** (registro público).
- **[app/dependencies.py](../app/dependencies.py)** y **[app/services/permisos.py](../app/services/permisos.py)**:
  - `CurrentUser` valida `Authorization: Bearer <token>`, decodifica el JWT y verifica que el usuario exista y siga activo en DB.
  - **Doble barrera de autorización**: `require_roles(*roles)` en routers + `exigir_roles` / `exigir_administrador` / `exigir_profesional` / `exigir_paciente` dentro de cada servicio.
- **[scripts/crear_admin.py](../scripts/crear_admin.py)**:
  - Utilidad interactiva por consola (`python -m scripts.crear_admin`) que crea el primer administrador validando email, longitud de contraseña en bytes (8 a 72 bytes, límite real de bcrypt) e impidiendo duplicados si ya existe un admin.

### 5.2 Módulos ABM (`RF-01`, `RF-02`, `RF-03`)

Todos implementan repositorios desacoplados con `Protocol` (`app/repositories/`), validación compartida en [app/schemas/common.py](../app/schemas/common.py) (`EmailNormalizado`, `PasswordValidador`) y transacciones atómicas (un único `commit()` por caso de uso en el servicio):

1. **Usuarios** ([app/routers/usuarios.py](../app/routers/usuarios.py), [app/services/usuario_service.py](../app/services/usuario_service.py)): alta de administradores, listado paginado con filtros, lectura, cambio de contraseña propia (`PATCH /usuarios/me/password`) y activación/desactivación (impidiendo que un admin se desactive a sí mismo).
2. **Especialidades** ([app/routers/especialidades.py](../app/routers/especialidades.py), [app/services/especialidad_service.py](../app/services/especialidad_service.py)): ABM completo por administrador, validación de nombre único (`409`) e impedimento de desactivar una especialidad con profesionales activos (`409 EspecialidadEnUsoError`).
3. **Profesionales** ([app/routers/profesionales.py](../app/routers/profesionales.py), [app/services/profesional_service.py](../app/services/profesional_service.py)): alta compuesta (crea `Usuario` + `Profesional` en una sola transacción), listado administrativo, listado de profesionales disponibles activos (`GET /profesionales/disponibles`), edición administrativa, edición de perfil propio del profesional (`PATCH /profesionales/{id}/perfil`) y baja/alta lógica sincronizada con `Usuario.activo`.
4. **Pacientes** ([app/routers/pacientes.py](../app/routers/pacientes.py), [app/services/paciente_service.py](../app/services/paciente_service.py)): registro público con rate limit (`POST /pacientes`, rol `paciente` fijado en servidor), listado solo para admin, lectura/edición propia con aislamiento entre pacientes y activación/desactivación administrativa.
5. **Horarios de Atención** ([app/routers/horarios.py](../app/routers/horarios.py), [app/services/horario_service.py](../app/services/horario_service.py)): alta, listado y borrado de franjas semanales por profesional (`POST/GET /profesionales/{id}/horarios`, `DELETE /horarios/{id}`), rechazando profesionales inactivos y franjas superpuestas en el mismo día (`409 HorarioSuperpuestoError`).
6. **Tests de Dev 3**: suites unitarias con repositorios fake en [tests/services/](../tests/services/) y pruebas HTTP en [tests/routers/](../tests/routers/) y [tests/core/test_security.py](../tests/core/test_security.py) (más de 130 pruebas).

---

## 6. Mapa Completo de Endpoints (38 operaciones)

| Dominio | Método | Ruta | Quién puede acceder | RF / RNF |
| :--- | :---: | :--- | :--- | :---: |
| **Sistema** | `GET` | `/health` | Público | RNF-08 |
| **Auth** | `POST` | `/auth/login` | Público (rate limit 5/min) | RF-01, RNF-04/05 |
| **Usuarios** | `POST` | `/usuarios` | Administrador | RF-01 |
| **Usuarios** | `GET` | `/usuarios` | Administrador | RNF-03 |
| **Usuarios** | `GET` | `/usuarios/{usuario_id}` | Administrador | RNF-03 |
| **Usuarios** | `PATCH` | `/usuarios/me/password` | Cualquier autenticado | RNF-04 |
| **Usuarios** | `PATCH` | `/usuarios/{usuario_id}/activar` | Administrador | RNF-03 |
| **Usuarios** | `PATCH` | `/usuarios/{usuario_id}/desactivar` | Administrador (no a sí mismo) | RNF-03 |
| **Especialidades** | `POST` | `/especialidades` | Administrador | RF-02 |
| **Especialidades** | `GET` | `/especialidades` | Administrador | RF-02 |
| **Especialidades** | `GET` | `/especialidades/{especialidad_id}` | Administrador | RF-02 |
| **Especialidades** | `PATCH` | `/especialidades/{especialidad_id}` | Administrador | RF-02 |
| **Especialidades** | `PATCH` | `/especialidades/{especialidad_id}/activar` | Administrador | RF-02 |
| **Especialidades** | `PATCH` | `/especialidades/{especialidad_id}/desactivar` | Administrador | RF-02 |
| **Profesionales** | `POST` | `/profesionales` | Administrador | RF-02 |
| **Profesionales** | `GET` | `/profesionales` | Administrador | RF-02 |
| **Profesionales** | `GET` | `/profesionales/disponibles` | Administrador, Paciente | RF-02 |
| **Profesionales** | `GET` | `/profesionales/{profesional_id}` | Admin, Paciente (activos), Profesional (propio) | RF-02, RNF-03 |
| **Profesionales** | `PATCH` | `/profesionales/{profesional_id}` | Administrador | RF-02 |
| **Profesionales** | `PATCH` | `/profesionales/{profesional_id}/perfil` | Profesional (propio) | RF-02, RNF-03 |
| **Profesionales** | `PATCH` | `/profesionales/{profesional_id}/activar` | Administrador | RF-02 |
| **Profesionales** | `PATCH` | `/profesionales/{profesional_id}/desactivar` | Administrador | RF-02 |
| **Horarios** | `POST` | `/profesionales/{profesional_id}/horarios` | Administrador | RF-03 |
| **Horarios** | `GET` | `/profesionales/{profesional_id}/horarios` | Administrador | RF-03 |
| **Horarios** | `DELETE` | `/horarios/{horario_id}` | Administrador | RF-03 |
| **Pacientes** | `POST` | `/pacientes` | Público (rate limit 5/min) | RF-01, RNF-05 |
| **Pacientes** | `GET` | `/pacientes` | Administrador | RNF-03 |
| **Pacientes** | `GET` | `/pacientes/{paciente_id}` | Administrador, Paciente (propio) | RNF-03 |
| **Pacientes** | `PATCH` | `/pacientes/{paciente_id}` | Paciente (propio) | RNF-03 |
| **Pacientes** | `PATCH` | `/pacientes/{paciente_id}/activar` | Administrador | RNF-03 |
| **Pacientes** | `PATCH` | `/pacientes/{paciente_id}/desactivar` | Administrador | RNF-03 |
| **Disponibilidad** | `GET` | `/profesionales/{profesional_id}/disponibilidad` | Cualquier autenticado | RF-04 |
| **Turnos** | `POST` | `/turnos` | Paciente (propio), Administrador | RF-05, RF-06 |
| **Turnos** | `GET` | `/turnos` | Paciente (propios), Administrador (todos) | RF-05, RNF-03 |
| **Turnos** | `GET` | `/turnos/{turno_id}` | Paciente (propio), Administrador | RNF-03 |
| **Turnos** | `PATCH` | `/turnos/{turno_id}/cancelar` | Paciente (propio), Administrador | RF-07 |
| **Agenda** | `GET` | `/agenda` | Solo Profesional (propia) | RF-08 |
| **Agenda** | `PATCH` | `/agenda/turnos/{turno_id}/estado` | Solo Profesional (propios) | RF-08 |

---

## 7. Guion Paso a Paso para la Demo Final

Secuencia completa para demostrar el sistema de punta a punta desde cero:

1. **Levantar todo el stack (RNF-01, RNF-02, RNF-06, RNF-08):**
   ```bash
   cp .env.example .env
   docker compose up -d --build
   ```
   Verificar `GET http://localhost:8000/health` → `{"status": "ok"}` y abrir Swagger en `http://localhost:8000/docs`.
2. **Crear el primer administrador (RF-01):**
   ```bash
   docker compose exec api python -m scripts.crear_admin
   ```
3. **Login como administrador** (`POST /auth/login`) y cargar el JWT en **Authorize**.
4. **Configurar consultorio (RF-02, RF-03):**
   - `POST /especialidades` → crear `"Cardiología"`.
   - `POST /profesionales` → crear Dra. Laura Gómez (`duracion_turno_minutos: 30`).
   - `POST /profesionales/1/horarios` → cargar franja (ej. `dia_semana: 0`, `09:00` a `12:00`).
5. **Registro y login de paciente (RF-01, RNF-05):**
   - `POST /pacientes` (público, protegido por rate limit).
   - `POST /auth/login` con las credenciales del paciente → actualizar token en **Authorize**.
6. **Disponibilidad y reserva (RF-04, RF-05, RF-06):**
   - `GET /profesionales/1/disponibilidad?fecha=YYYY-MM-DD` → muestra los 6 slots libres.
   - `POST /turnos` → reserva `09:00` (`201 Created`).
   - Repetir el mismo `POST /turnos` → `409 Conflict` (doble turno impedido).
   - Volver a consultar disponibilidad → `09:00` desapareció (quedan 5 slots).
7. **Cancelación y liberación (RF-07):**
   - `PATCH /turnos/1/cancelar` → `200 OK` (`estado: "cancelado"`).
   - Volver a consultar disponibilidad → `09:00` vuelve a aparecer libre.
   - Volver a reservar `09:00` → `201 Created` (`id: 2`, gracias al índice único parcial).
8. **Agenda profesional y control de roles (RF-08, RNF-03):**
   - Login como administrador → intentar `PATCH /agenda/turnos/2/estado` → **`403 Forbidden`** (SRS §2.1).
   - Login como profesional → `GET /agenda?fecha=YYYY-MM-DD` → ve su turno `id: 2`.
   - `PATCH /agenda/turnos/2/estado` con `{"estado": "atendido"}` → `200 OK`.
9. **Verificar calidad de código (RNF-07):**
   ```bash
   docker compose --profile dev run --rm lint
   ```

---

## 8. Preguntas Típicas de Defensa por Dev

### Dev 1 — Mauricio Cruz (Infraestructura)
1. **¿Cómo garantizan que la API no arranque antes de que PostgreSQL y las migraciones estén listas?**  
   `compose.yaml` encadena `depends_on`: `migrate` espera `db` con `condition: service_healthy` (`pg_isready`), y `api` espera `migrate` con `condition: service_completed_successfully`.
2. **¿Qué pasa si ejecuto `docker compose up -d --build` una segunda vez sobre una base ya migrada?**  
   El servicio `migrate` corre `alembic upgrade head`, que es idempotente: lee `alembic_version`, comprueba que ya está en `head`, no toca los datos y termina con código `0` para dar paso a `api`.
3. **¿Por qué el `Dockerfile` corre con `USER appuser` en lugar de `root`?**  
   Por principio de mínimo privilegio: si hubiera una vulnerabilidad en la aplicación, el proceso no tiene permisos de administrador dentro del contenedor.
4. **¿Cómo cumplen RNF-06 y evitan subir secretos a Git?**  
   `.env` está en `.gitignore` y `.dockerignore`; en Git solo vive `.env.example` con credenciales de ejemplo para desarrollo, y `app/config.py` lee todas las variables con `BaseSettings`.

### Dev 2 — Gustavo Ocampo (Modelo de Datos, Turnos, Disponibilidad y Agenda)
1. **¿Por qué usan un índice único parcial en `turnos` en vez de un `UNIQUE` común?**  
   Porque con `WHERE estado != 'cancelado'`, un turno cancelado se conserva para auditoría/historial pero sale automáticamente del índice, permitiendo que otro paciente reserve ese mismo horario (RF-06 + RF-07).
2. **¿Qué ocurre si dos usuarios reservan el mismo horario exactamente al mismo milisegundo?**  
   Aunque ambos pasaran la consulta `SELECT` previa, la segunda inserción choca con `uq_turnos_profesional_fecha_activo` en PostgreSQL. `turno_service.py` captura `IntegrityError`, ejecuta `db.rollback()` y responde `409 Conflict`.
3. **¿Por qué un paciente (o profesional) recibe `404` en lugar de `403` al intentar acceder a un turno ajeno?**  
   Por el principio anti-enumeración: responder `403` confirmaría que ese `turno_id` existe. Al filtrar `(Turno.id == turno_id AND dueño_id == actor_id)` en un único `WHERE`, un turno ajeno es indistinguible de uno inexistente.
4. **¿Por qué `duracion_turno_minutos` está en `Profesional` y cómo se sincroniza RF-04 con RF-06?**  
   Sigue la recomendación §8 del SRS (*duración fija por profesional*). Tanto `consultar_disponibilidad` (RF-04) como `reservar_turno` (RF-06) usan exactamente las mismas reglas (`HorarioAtencion`, múltiplos de `duracion_turno_minutos`, `estado != 'cancelado'` y `fecha_hora > ahora`), evitando desfasajes entre lo mostrado como libre y lo reservable.

### Dev 3 — Santiago Czarny (Seguridad, Roles y ABMs)
1. **¿Cómo evitan que alguien se registre como administrador o profesional desde el endpoint público?**  
   `POST /pacientes` no acepta un campo `rol` en el schema `PacienteCrear`: el servidor asigna siempre `RolUsuario.PACIENTE`. Los administradores iniciales se crean por consola (`scripts/crear_admin.py`) y los profesionales solo mediante un admin autenticado (`POST /profesionales`).
2. **¿Por qué `ServicioAuth.login` ejecuta `verify_password` con `_HASH_FICTICIO` cuando el email no existe?**  
   Para igualar el tiempo de respuesta entre un email inexistente y una contraseña incorrecta, previniendo ataques de enumeración de cuentas por medición de tiempo (*timing attack*).
3. **¿Por qué validan roles tanto en el router (`require_roles`) como en el servicio (`exigir_roles`)?**  
   Defensa en profundidad: el router documenta y bloquea temprano en la capa HTTP, pero la regla vive también en el servicio para garantizar que nunca pueda omitirse si se llama al servicio desde otro punto.
4. **¿Cómo aseguran consistencia al crear un profesional o paciente, que involucra dos tablas (`usuarios` y `profesionales`/`pacientes`)?**  
   Los repositorios solo ejecutan `flush()` para obtener los IDs generados dentro de la misma `Session`, y el servicio realiza un único `commit()` al final: o se guardan ambas filas o se revierte toda la operación.
