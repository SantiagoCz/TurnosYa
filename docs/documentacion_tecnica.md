# TurnosYa API: documentación técnica

**Grupo SGMG. Software · Bootcamp Python Backend · Silicon Misiones**  
**Destinatarios:** equipo de desarrollo

## 1. Resumen y alcance

Esta rama implementa los dominios de autenticación, usuarios, especialidades, profesionales, pacientes y horarios de atención de TurnosYa. Expone una API REST con FastAPI, persiste en PostgreSQL con SQLAlchemy 2.0 y gestiona el esquema con Alembic.

### Incluido en esta entrega

* Login con email y contraseña, y emisión de tokens JWT.
* Alta de administradores, gestión de usuarios y cambio de contraseña propia.
* ABM de especialidades, con desactivación y reactivación.
* Alta de profesionales (cuenta y perfil en una sola operación), consulta, edición y estado.
* Registro público de pacientes, consulta, edición de datos propios y estado.
* Horarios de atención semanales por profesional, con validación de superposición.
* Rate limit en login y en registro de pacientes.

### Excluido de esta entrega

* Módulo de turnos: reserva, cancelación, estados de atención y agenda del profesional (RF-05 a RF-08). Cálculo de horarios libres expuesto por HTTP (RF-04).
* Recuperación de contraseña de autoservicio y reseteo de contraseña por administrador.
* Logout y revocación de tokens.

## 2. Flujo de uso del sistema y orden de prerequisitos

Cada paso depende de los anteriores. Un front o un script de carga tiene que respetar este orden, porque varias operaciones fallan si la entidad requerida todavía no existe o está inactiva.

| Paso | Acción | Requiere | Endpoint |
| :--- | :--- | :--- | :--- |
| 0 | Levantar PostgreSQL y aplicar migraciones | Docker, .env | `alembic upgrade head` |
| 1 | Crear el primer administrador | Acceso a consola del servidor | `python -m scripts.crear_admin` |
| 2 | Iniciar sesión como administrador | Paso 1 | `POST /auth/login` |
| 3 | Crear especialidades | Token de admin | `POST /especialidades` |
| 4 | Crear profesionales | Token de admin, especialidad activa | `POST /profesionales` |
| 5 | Cargar horarios de atención de cada profesional | Profesional activo | `POST /profesionales/{id}/horarios` |
| 6 | Registrar pacientes | Ninguno (público) | `POST /pacientes` |
| 7 | Iniciar sesión como paciente o profesional | Paso 4 o 6 | `POST /auth/login` |
| 8 | Consultar profesionales disponibles para reservar | Token de paciente o admin | `GET /profesionales/disponibles` |
| 9 | Reservar, cancelar y marcar turnos | Pasos 5 y 8. Fuera de esta entrega | Pendiente |

### Reglas de orden que el front debe conocer

* Un profesional no puede crearse si su especialidad no existe o está inactiva (`409`/`404`).
* Un horario no puede agregarse a un profesional inactivo (`409`).
* Un profesional o paciente desactivado no puede iniciar sesión, porque su cuenta también queda inactiva.
* Una especialidad con profesionales activos no puede desactivarse (`409`).
* Un email ya registrado no puede volver a usarse, aunque la cuenta esté inactiva (`409`).

## 3. Arquitectura por capas

Las dependencias van en una sola dirección: rutas → servicios → repositorios → modelos. Ningún servicio importa FastAPI.

| Capa | Ubicación | Responsabilidad |
| :--- | :--- | :--- |
| Routers | `app/routers/` | Reciben la petición, aplican dependencias de rol y delegan en el servicio. No hacen commit. |
| Dependencias | `app/dependencies.py` | `get_current_user` (`CurrentUser`), `require_roles(*roles)`, que delega en `exigir_roles`. |
| Servicios | `app/services/` | Reglas de negocio, autorización por rol y propiedad del recurso. Son los únicos que hacen commit. |
| Permisos | `app/services/permisos.py` | Regla única de autorización por rol: `exigir_roles`, `exigir_administrador`, `exigir_profesional`, `exigir_paciente`. |
| Repositorios | `app/repositories/` | Acceso a datos mediante `Protocol`. Solo hacen flush. |
| Schemas | `app/schemas/` | Validación de entrada y forma de salida (Pydantic v2). |
| Modelos | `app/models/` | Entidades SQLAlchemy y restricciones de base de datos. |
| Excepciones | `app/exceptions/` | Errores de dominio con `status_code`. `handler.py` los convierte en respuesta JSON. |
| Core | `app/core/` | Seguridad (bcrypt, JWT), configuración y limiter de slowapi. |

**Regla de transacción:** cada caso de uso de escritura termina con un único commit en el servicio. Todos los servicios de una misma petición reciben la misma `Session`, inyectada por `get_db`. Así, un alta compuesta (usuario + perfil) se confirma o se revierte como una sola unidad.

## 4. Modelo de datos

| Entidad | Atributos principales | Relaciones y restricciones |
| :--- | :--- | :--- |
| Usuario | `id`, `email` (único), `password_hash`, `rol`, `activo` | `rol` con CHECK (`administrador`, `profesional`, `paciente`). 1:0..1 con Profesional y con Paciente. |
| Especialidad | `id`, `nombre` (único), `activo` | 1:N con Profesional. Índice sobre `lower(nombre)` pendiente (Dev 2). |
| Profesional | `id`, `usuario_id` (único), `especialidad_id`, `nombre`, `apellido`, `matricula` (única), `duracion_turno_minutos` (default 30), `activo` | CHECK duración > 0. N:1 con Especialidad, 1:1 con Usuario, 1:N con HorarioAtencion y Turno. |
| HorarioAtencion | `id`, `profesional_id`, `dia_semana` (0=lunes a 6=domingo), `hora_desde`, `hora_hasta` | CHECK `dia_semana` entre 0 y 6, CHECK `hora_desde` < `hora_hasta`. N:1 con Profesional. |
| Paciente | `id`, `usuario_id` (único), `nombre`, `apellido`, `documento` (único), `telefono` (opcional) | Sin columna `activo`: el estado vive en `Usuario.activo`. 1:1 con Usuario, 1:N con Turno. |
| Turno | `id`, `profesional_id`, `paciente_id`, `fecha_hora`, `estado`, `motivo` | Índice único parcial sobre (`profesional_id`, `fecha_hora`) donde `estado` distinto de cancelado. Fuera de esta entrega. |

## 5. Roles y matriz de permisos

Roles (`RolUsuario`): `administrador`, `profesional`, `paciente`. Cada recurso además verifica propiedad: un paciente solo ve y edita su propio perfil, y un profesional solo ve y edita su propio perfil.

| Acción | Administrador | Profesional | Paciente | Público |
| :--- | :--- | :--- | :--- | :--- |
| Login | Sí | Sí | Sí | Sí |
| Crear administrador (`POST /usuarios`) | Sí | No | No | No |
| Listar y leer usuarios | Sí | No | No | No |
| Cambiar contraseña propia | Sí | Sí | Sí | No |
| Desactivar o activar usuario | Sí, excepto a sí mismo | No | No | No |
| Crear, listar y leer especialidades | Sí | No | No | No |
| Editar, desactivar o activar especialidad | Sí | No | No | No |
| Crear profesional | Sí | No | No | No |
| Listar profesionales (todos o solo activos) | Sí | No | No | No |
| Listar profesionales disponibles | Sí | No | Sí | No |
| Leer un profesional | Sí | Sí, solo su propio perfil | Sí, solo si está activo | No |
| Editar datos administrativos de profesional | Sí | No | No | No |
| Editar nombre y apellido propios (profesional) | No | Sí, solo su perfil | No | No |
| Desactivar o activar profesional | Sí | No | No | No |
| Registrarse como paciente (`POST /pacientes`) | No aplica | No aplica | No aplica | Sí, con rate limit |
| Listar pacientes | Sí | No | No | No |
| Leer un paciente | Sí | No | Sí, solo el propio | No |
| Editar datos propios de paciente | No | No | Sí, solo el propio | No |
| Desactivar o activar paciente | Sí | No | No | No |
| Agregar, listar y eliminar horarios | Sí | No | No | No |

**Doble verificación:** cada ruta protegida aplica `require_roles` en el router (primera barrera, visible en Swagger) y el servicio vuelve a exigir el rol con `exigir_roles` o `exigir_administrador`. Así la regla no depende de que el router esté bien configurado.

## 6. Autenticación

### 6.1 Contraseñas

| Decisión | Valor | Dónde |
| :--- | :--- | :--- |
| Algoritmo | bcrypt, costo 12 | `app/core/security.py` (`hash_password`) |
| Longitud mínima | 8 caracteres | `PasswordValidador` en `app/schemas/common.py` |
| Longitud máxima | 72 bytes (límite de bcrypt). No validada en el schema | Pendiente |
| Almacenamiento | Solo el hash, en `Usuario.password_hash` | Nunca se devuelve en respuestas |

### 6.2 Tokens JWT

| Decisión | Valor |
| :--- | :--- |
| Algoritmo | HS256 |
| Vencimiento | 30 minutos (`access_token_expire_minutes`) |
| Claims | `sub` (id del usuario), `iat`, `exp` |
| Clave | `SECRET_KEY`, leída con Pydantic Settings |
| Validación | `decode_access_token` exige `exp` y `sub`. Token vencido o con firma alterada se rechaza con 401. |
| Envío | Header `Authorization: Bearer <token>` |

### 6.3 Flujo de login

1. El rate limit cuenta el intento por IP. Si ya hubo 5 en el último minuto, responde 429.
2. Se busca el usuario por email.
3. Siempre se ejecuta bcrypt: contra el hash real, o contra un hash ficticio si el email no existe. Así el tiempo de respuesta no revela qué emails están registrados.
4. Si la contraseña no coincide o el email no existe, responde 401 con mensaje genérico.
5. Si las credenciales son correctas pero la cuenta está inactiva, responde 401.
6. Si todo es válido, responde 200 con `access_token` y `token_type` `bearer`.

El test `test_email_inexistente_tambien_ejecuta_verify` protege el comportamiento de tiempo constante. La medición de tiempos reales se hace a mano, porque los tests de tiempo en CI dan falsos positivos.

### 6.4 Rate limiting

| Decisión | Valor |
| :--- | :--- |
| Librería | slowapi |
| Clave | IP del cliente (`get_remote_address`) |
| Límite en login | 5 intentos por minuto |
| Límite en registro de pacientes | 5 intentos por minuto |
| Ubicación | `app/core/rate_limit.py`, registrado en `app/main.py` |
| Almacenamiento | En memoria del proceso |

Cada ruta con límite necesita `request: Request` como primer parámetro. Al exceder el límite, la respuesta es 429.

**Limitaciones:** el contador se reinicia con el contenedor, no se comparte entre réplicas, y los clientes detrás de la misma IP (por ejemplo, una red con NAT) comparten el cupo. Los intentos con 422 no consumen cupo, porque la validación ocurre antes del endpoint.

## 7. Rutas de la API

### Convenciones generales

* Paginación: `pagina` (default 1, mínimo 1) y `tamano` (default 20, entre 1 y 100), en los listados.
* Autenticación: header `Authorization: Bearer <access_token>`, salvo en las rutas marcadas como públicas.
* Errores de dominio: código según la excepción, con cuerpo JSON (ver sección 9).
* Errores de validación de entrada: 422, con detalle de campos.
* Respuestas de borrado: 204 sin cuerpo.

### 7.1 Sistema y autenticación

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| GET | `/health` | Público | - | `{status: ok}` | 200 |
| POST | `/auth/login` | Público, 5/min por IP | `LoginRequest` `{email, password}` | `TokenResponse` `{access_token, token_type}` | 200, 401, 422, 429 |

### 7.2 Usuarios

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| POST | `/usuarios` | Administrador | `UsuarioAdminCrear` `{email, password}` | `UsuarioRespuesta` (201) | 201, 401, 403, 409, 422 |
| GET | `/usuarios?pagina&tamano&rol&activo` | Administrador | Query params | `list[UsuarioRespuesta]` | 200, 401, 403 |
| GET | `/usuarios/{usuario_id}` | Administrador | Path | `UsuarioRespuesta` | 200, 401, 403, 404 |
| PATCH | `/usuarios/me/password` | Cualquier autenticado | `UsuarioCambiarPassword` `{password_actual, password_nueva}` | `{mensaje}` | 200, 401, 422 |
| PATCH | `/usuarios/{usuario_id}/desactivar` | Administrador | Path | `UsuarioRespuesta` | 200, 401, 403, 404, 409 |
| PATCH | `/usuarios/{usuario_id}/activar` | Administrador | Path | `UsuarioRespuesta` | 200, 401, 403, 404 |

> **Nota:** `PATCH /usuarios/me/password` debe mantenerse con esa ruta fija. Si se agrega `GET /usuarios/me`, tiene que declararse antes de `/usuarios/{usuario_id}`.

### 7.3 Especialidades

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| POST | `/especialidades` | Administrador | `EspecialidadCrear` `{nombre}` | `EspecialidadRespuesta` (201) | 201, 401, 403, 409, 422 |
| GET | `/especialidades?pagina&tamano&solo_activas` | Administrador | Query params (`solo_activas` default true) | `list[EspecialidadRespuesta]` | 200, 401, 403 |
| GET | `/especialidades/{especialidad_id}` | Administrador | Path | `EspecialidadRespuesta` | 200, 401, 403, 404 |
| PATCH | `/especialidades/{especialidad_id}` | Administrador | `EspecialidadActualizar` `{nombre?}` | `EspecialidadRespuesta` | 200, 401, 403, 404, 409, 422 |
| PATCH | `/especialidades/{especialidad_id}/desactivar` | Administrador | Path | `EspecialidadRespuesta` | 200, 401, 403, 404, 409 |
| PATCH | `/especialidades/{especialidad_id}/activar` | Administrador | Path | `EspecialidadRespuesta` | 200, 401, 403, 404 |

### 7.4 Profesionales

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| POST | `/profesionales` | Administrador | `ProfesionalCrear` | `ProfesionalRespuesta` (201) | 201, 401, 403, 404, 409, 422 |
| GET | `/profesionales?pagina&tamano&solo_activos` | Administrador | Query params (`solo_activos` default true) | `list[ProfesionalRespuesta]` | 200, 401, 403 |
| GET | `/profesionales/disponibles?pagina&tamano` | Administrador o paciente | Query params. Solo activos. | `list[ProfesionalRespuesta]` | 200, 401, 403 |
| GET | `/profesionales/{profesional_id}` | Administrador, paciente (solo activos) o el propio profesional autenticado | Path. Paciente no ve inactivos. Profesional no ve el perfil de otro (403). | `ProfesionalRespuesta` | 200, 401, 403, 404 |
| PATCH | `/profesionales/{profesional_id}` | Administrador | `ProfesionalActualizar` | `ProfesionalRespuesta` | 200, 401, 403, 404, 409, 422 |
| PATCH | `/profesionales/{profesional_id}/perfil` | Profesional dueño del perfil | `ProfesionalActualizarPropio` `{nombre?, apellido?}` | `ProfesionalRespuesta` | 200, 401, 403, 404, 422 |
| PATCH | `/profesionales/{profesional_id}/desactivar` | Administrador | Path | `ProfesionalRespuesta` | 200, 401, 403, 404 |
| PATCH | `/profesionales/{profesional_id}/activar` | Administrador | Path | `ProfesionalRespuesta` | 200, 401, 403, 404 |

> **Nota:** `/disponibles` está declarada antes de `/{profesional_id}`. Cambiar ese orden hace que FastAPI intente convertir la palabra en entero y responda 422.

### 7.5 Pacientes

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| POST | `/pacientes` | Público, 5/min por IP | `PacienteCrear` | `PacienteRespuesta` (201) | 201, 409, 422, 429 |
| GET | `/pacientes?pagina&tamano` | Administrador | Query params | `list[PacienteRespuesta]` | 200, 401, 403 |
| GET | `/pacientes/{paciente_id}` | Administrador o el paciente dueño | Path | `PacienteRespuesta` | 200, 401, 404 |
| PATCH | `/pacientes/{paciente_id}` | Paciente dueño | `PacienteActualizar` `{nombre?, apellido?, telefono?}` | `PacienteRespuesta` | 200, 401, 403, 404, 422 |
| PATCH | `/pacientes/{paciente_id}/desactivar` | Administrador | Path | `PacienteRespuesta` | 200, 401, 403, 404 |
| PATCH | `/pacientes/{paciente_id}/activar` | Administrador | Path | `PacienteRespuesta` | 200, 401, 403, 404 |

> **Nota:** el documento (DNI) no es editable. El paciente dueño recibe 404 si intenta editar un perfil ajeno. Un administrador que llama a `PATCH /pacientes/{id}` recibe 403.

### 7.6 Horarios de atención

| Método | Ruta | Acceso | Entrada | Salida | Códigos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| POST | `/profesionales/{profesional_id}/horarios` | Administrador | `HorarioAtencionCrear` `{dia_semana, hora_desde, hora_hasta}` | `HorarioAtencionRespuesta` (201) | 201, 401, 403, 404, 409, 422 |
| GET | `/profesionales/{profesional_id}/horarios` | Administrador | Path | `list[HorarioAtencionRespuesta]` | 200, 401, 403, 404 |
| DELETE | `/horarios/{horario_id}` | Administrador | Path | Sin cuerpo (204) | 204, 401, 403, 404 |

## 8. Schemas de entrada y salida

Todos los schemas son Pydantic v2. Los campos marcados con `?` son opcionales. Los tipos de fecha y hora se serializan en formato ISO (`HH:MM:SS`).

### 8.1 Entrada

| Schema | Campos | Reglas |
| :--- | :--- | :--- |
| `LoginRequest` | `email`, `password` | `email` normalizado a minúsculas y sin espacios |
| `UsuarioAdminCrear` | `email`, `password` | `password` mínimo 8 caracteres. El rol no se envía: siempre es administrador. |
| `UsuarioCambiarPassword` | `password_actual`, `password_nueva` | `password_nueva` mínimo 8 caracteres |
| `EspecialidadCrear` | `nombre` | Entre 2 y 100 caracteres. Solo letras, espacios, guiones y barras (con o sin espacios alrededor de `/`). Espacios colapsados y capitalización de título. Sin distinguir mayúsculas al comparar. |
| `EspecialidadActualizar` | `nombre?` | Mismas reglas que `EspecialidadCrear` |
| `ProfesionalCrear` | `email`, `password`, `nombre`, `apellido`, `matricula`, `especialidad_id`, `duracion_turno_minutos` (default 30) | `nombre` solo letras, espacios, guiones o apóstrofes, hasta 100 caracteres, sin títulos. `apellido` igual, pero admite `Dr.`, `Dra.` o `Lic.` al inicio, con punto y espacio. `matricula` de 1 a 50. Duración entre 1 y 240. |
| `ProfesionalActualizar` | `nombre?`, `apellido?`, `especialidad_id?`, `duracion_turno_minutos?` | Mismas reglas de texto que `ProfesionalCrear`. No incluye `activo`: se cambia con activar y desactivar. |
| `ProfesionalActualizarPropio` | `nombre?`, `apellido?` | Mismas reglas de texto que `ProfesionalCrear`. Solo datos personales. |
| `PacienteCrear` | `email`, `password`, `nombre`, `apellido`, `documento`, `telefono?` | `nombre` y `apellido` solo letras, espacios, guiones o apóstrofes, sin títulos. `documento` de 7 u 8 dígitos, sin puntos ni letras. `telefono` hasta 30 caracteres. El rol no se envía. |
| `PacienteActualizar` | `nombre?`, `apellido?`, `telefono?` | Mismas reglas de texto que `PacienteCrear`. No incluye `documento`: no es editable. |
| `HorarioAtencionCrear` | `dia_semana`, `hora_desde`, `hora_hasta` | `dia_semana` entre 0 (lunes) y 6 (domingo). `hora_desde` debe ser anterior a `hora_hasta`. |

> **Reglas de texto:** nombres y apellidos aceptan letras (incluidas tildes y ñ), espacios, guiones y apóstrofes. Los títulos `Dr.`, `Dra.` y `Lic.` solo se aceptan al inicio del apellido de un profesional. No se admiten dígitos. Los espacios se colapsan y el texto se capitaliza con `.title()`, así que "de la cruz" queda "De La Cruz". Nombres de especialidad: letras, espacios, guiones y barras (acepta tanto `"Cirugía General/Trauma"` como `"Cirugía General / Trauma"`).

### 8.2 Salida

| Schema | Campos | Notas |
| :--- | :--- | :--- |
| `TokenResponse` | `access_token`, `token_type` | `token_type` es siempre `bearer` |
| `UsuarioRespuesta` | `id`, `email`, `rol`, `activo` | Nunca incluye `password_hash` |
| `EspecialidadRespuesta` | `id`, `nombre`, `activo` | |
| `ProfesionalRespuesta` | `id`, `nombre`, `apellido`, `matricula`, `especialidad_id`, `duracion_turno_minutos`, `activo` | No incluye `usuario_id` ni datos de la cuenta. No incluye contraseña. |
| `PacienteRespuesta` | `id`, `usuario_id`, `nombre`, `apellido`, `documento`, `telefono` | No incluye `activo`: el estado de la cuenta no se expone aquí. No incluye contraseña. |
| `HorarioAtencionRespuesta` | `id`, `dia_semana`, `hora_desde`, `hora_hasta` | No incluye `profesional_id`. Las horas salen como `HH:MM:SS`. |

## 9. Errores

Todos los errores de dominio y de rate limit usan el mismo cuerpo JSON, definido en `app/exceptions/handler.py`: `status`, `error`, `message`, `detail` y `path`.

| Situación | Código | Excepción |
| :--- | :--- | :--- |
| Credenciales inválidas o email inexistente | 401 | `InvalidCredentialsError` |
| Usuario inactivo | 401 | `UserNotAvailableError` |
| Token ausente, inválido o vencido | 401 | `InvalidTokenError` |
| Rol insuficiente o no es el propietario | 403 | `AccessDeniedError` |
| Recurso no encontrado, o recurso ajeno | 404 | `UserNotFoundError`, `ProfesionalNoEncontradoError`, `EspecialidadNoEncontradaError`, `PacienteNoEncontradoError`, `HorarioNoEncontradoError` |
| Email repetido | 409 | `UserAlreadyExistsError` |
| Nombre de especialidad repetido | 409 | `EspecialidadDuplicadaError` |
| Especialidad con profesionales activos al desactivar | 409 | `EspecialidadEnUsoError` |
| Franja de horario superpuesta | 409 | `HorarioSuperpuestoError` |
| Recurso inactivo para la operación (por ejemplo, horario en profesional inactivo) | 409 | `RecursoInactivoError` |
| Operación no permitida (desactivarse a sí mismo) | 409 | `NotAllowedOperationError` |
| Error de validación de entrada | 422 | Pydantic, con mensajes en español en los validadores propios |
| Demasiados intentos | 429 | Rate limit de slowapi |

> **Nota para el front:** un profesional o paciente que pide un recurso ajeno recibe 404, no 403. Es intencional: no revela que el recurso existe.

## 10. Decisiones de diseño

| Decisión | Detalle y motivo |
| :--- | :--- |
| Un commit por caso de uso | Repositorios hacen `flush`; el servicio hace `commit`. Evita altas a medias, como un usuario sin perfil. |
| Sesión compartida por petición | Servicios y dependencias usan la misma `Session`. Sin esto, el commit de un servicio no confirma los cambios de otro. |
| Autorización en dos capas | Rol en router (`require_roles`) y en servicio (`exigir_*`). Propiedad del recurso, en el servicio. |
| 404 para recursos ajenos | No se revela que el recurso existe. |
| Borrado lógico | Especialidades, profesionales, pacientes y usuarios se desactivan con `activo=False`. Nunca se borran porque los turnos históricos los referencian. |
| Desactivar profesional desactiva su cuenta | Se apagan `profesional.activo` y `usuario.activo`. El profesional no puede iniciar sesión. |
| Paciente sin columna `activo` | El estado vive en `Usuario.activo`. Evita dos fuentes de verdad. |
| Especialidad inactiva con el mismo nombre | Crear una especialidad cuyo nombre coincide con una inactiva la reactiva en lugar de duplicarla. |
| No desactivar especialidad con profesionales activos | Evita dejar profesionales activos sin especialidad vigente. |
| Nombre de especialidad normalizado | Espacios colapsados y capitalización de título. La búsqueda ignora mayúsculas. |
| Contraseña inicial definida por el admin | El admin envía la contraseña al dar de alta un profesional. Nunca se devuelve. Se descartó la contraseña temporal aleatoria y el patrón `apellido.dni` porque obligaban a agregar un flag `debe_cambiar_password` (modelo, migración, cambios en login). |
| Registro público de pacientes | `POST /pacientes` no requiere autenticación. El rol `PACIENTE` lo fija el servidor. |
| Alta de administradores solo por API existente | `POST /usuarios` solo crea administradores. Profesionales y pacientes se crean desde sus propios servicios. |
| Reseteo de contraseña por admin eliminado | No tenía endpoint ni uso, y el SRS no lo pide. |
| DNI de 7 u 8 dígitos | Validador propio en español, con regex `\d{7,8}`. |
| Horarios en servicio propio | `ServicioHorarios` maneja la franja semanal y la regla de no superposición. |
| Errores de dominio con `status_code` | Cada excepción hereda de `DomainError`. Un handler global los convierte en respuesta. |
| Un solo rol por usuario | `Usuario.rol` es un único valor. Una persona no puede ser paciente y profesional con el mismo email. |
| Schema de agenda eliminado | `app/schemas/agenda.py` se borró porque no tenía service, repositorio ni router. Se recreará con el módulo de turnos (RF-08). |

## 11. Hallazgos durante el desarrollo

* Carrera entre dos altas simultáneas de la misma especialidad. Se cubre con la captura de `IntegrityError`, que se traduce a 409 en el servicio.
* Mensajes de validación de Pydantic en inglés. Se resolvieron con validadores propios en español.
* `PATCH /pacientes/{id}` y `PATCH /profesionales/{id}/perfil` se separaron de las ediciones administrativas para respetar el principio de responsabilidad única.
* El test de 429 en registro requiere DNI distintos por intento, porque un documento repetido responde 409 antes de llegar al límite.

## 12. Limitaciones conocidas

Estas limitaciones son conocidas y aceptadas para el MVP.

* Sin endpoint para obtener el usuario autenticado (por ejemplo `GET /auth/me`).
* Un profesional no puede listar profesionales disponibles. Solo administrador y paciente tienen acceso a `/profesionales/disponibles`.
* Sin recuperación de contraseña de autoservicio ni reseteo por administrador. Si un profesional o paciente olvida su clave, no tiene salida dentro del sistema.
* Sin flag `debe_cambiar_password`. Si el admin define una contraseña predecible, la cuenta puede quedar expuesta hasta que el usuario la cambie por voluntad propia.
* La contraseña no valida el máximo de 72 bytes de bcrypt en el schema. Contraseñas más largas pueden truncarse sin aviso.
* Un usuario tiene un solo rol. Una persona con dos roles necesita dos cuentas con emails distintos. Ejemplo: un profesional no puede ser paciente de otro profesional con una sola cuenta.
* Sin logout. El token es válido hasta que vence (30 minutos). Una desactivación de cuenta sí bloquea el acceso en la siguiente petición, porque `get_current_user` revisa `usuario.activo`.
* No se contemplan feriados, días no laborables ni vacaciones o ausencias puntuales de profesionales; a futuro puede resolverse con una entidad de bloqueo de días o períodos (por ejemplo, `BloqueoPeriodo` o `PeriodoBloqueado`).
* El rate limit vive en memoria: se reinicia con el contenedor, no se comparte entre réplicas y comparte cupo entre clientes de la misma IP.
* Los tests de servicios y de routers usan repositorios en memoria y `FakeSession`. No prueban el índice único parcial de turnos, el `IntegrityError` real de PostgreSQL ni la comparación `lower()` en la base.
* No hay test del 401 sin token en los routers, porque la fixture de autenticación siempre sobrescribe `get_current_user`.

## 13. Pendientes

| Tema | Responsable sugerido | Prioridad |
| :--- | :--- | :--- |
| Tests de integración contra PostgreSQL: índice parcial de turnos, `IntegrityError` real, `lower()` | Equipo | Alta |
| Reseteo de contraseña por administrador | Dev 3 | Baja, según decisión del grupo |
| Logout o revocación de tokens (`jti`) | Dev 3 | Baja |
| Flag `debe_cambiar_password` | Dev 2 y Dev 3 | Baja, mejora posterior |

## 14. Pruebas

Comandos para correr la suite sin base de datos:

```bash
pytest tests/schemas -v
pytest tests/services -v
pytest tests/routers -v
ruff check .
```