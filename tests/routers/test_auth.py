from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.core.rate_limit import limiter
from app.core.security import hash_password
from app.database import get_db
from app.main import app
from app.models.usuario import Usuario

CLAVE = "clave12345"
DATOS_LOGIN = {"email": "nadie@x.com", "password": CLAVE}


def _sesion_sin_usuario():
    sesion = MagicMock()
    sesion.scalar.return_value = None
    return sesion


def _sesion_con_usuario(usuario):
    sesion = MagicMock()
    sesion.scalar.return_value = usuario
    return sesion


def _usuario(activo=True, clave=CLAVE):
    return Usuario(
        id=1,
        email="ana@x.com",
        password_hash=hash_password(clave),
        rol="paciente",
        activo=activo,
    )


def _login(sesion, datos):
    app.dependency_overrides[get_db] = lambda: sesion
    try:
        return TestClient(app).post("/auth/login", json=datos)
    finally:
        app.dependency_overrides.pop(get_db, None)


def test_login_correcto_devuelve_token():
    respuesta = _login(
        _sesion_con_usuario(_usuario()),
        {"email": "ana@x.com", "password": CLAVE},
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["token_type"] == "bearer"
    assert respuesta.json()["access_token"]


def test_contrasena_incorrecta_devuelve_401():
    respuesta = _login(
        _sesion_con_usuario(_usuario()),
        {"email": "ana@x.com", "password": "otra12345"},
    )

    assert respuesta.status_code == 401


def test_usuario_inactivo_no_puede_entrar():
    respuesta = _login(
        _sesion_con_usuario(_usuario(activo=False)),
        {"email": "ana@x.com", "password": CLAVE},
    )

    assert respuesta.status_code == 401


def test_email_inexistente_devuelve_401():
    respuesta = _login(_sesion_sin_usuario(), DATOS_LOGIN)

    assert respuesta.status_code == 401


def test_login_devuelve_429_al_sexto_intento():
    limiter.enabled = True
    limiter.reset()
    try:
        for _ in range(5):
            respuesta = _login(_sesion_sin_usuario(), DATOS_LOGIN)
            assert respuesta.status_code == 401

        respuesta = _login(_sesion_sin_usuario(), DATOS_LOGIN)

        assert respuesta.status_code == 429
        assert respuesta.json()["error"] == "Too Many Requests"
    finally:
        limiter.enabled = False
        limiter.reset()