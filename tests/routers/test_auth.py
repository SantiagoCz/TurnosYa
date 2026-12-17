from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.core.rate_limit import limiter
from app.database import get_db
from app.main import app

DATOS_LOGIN = {"email": "nadie@x.com", "password": "clave12345"}


def _db_falsa():
    # False session: scalar() devuelve None,
    # como si el email no existiera.
    sesion = MagicMock()
    sesion.scalar.return_value = None
    yield sesion


def test_login_devuelve_429_al_sexto_intento():
    app.dependency_overrides[get_db] = _db_falsa
    limiter.enabled = True
    limiter.reset()

    try:
        cliente = TestClient(app)

        for _ in range(5):
            respuesta = cliente.post("/auth/login", json=DATOS_LOGIN)
            assert respuesta.status_code == 401

        respuesta = cliente.post("/auth/login", json=DATOS_LOGIN)

        assert respuesta.status_code == 429
        assert respuesta.json()["error"] == "Too Many Requests"
    finally:
        app.dependency_overrides.pop(get_db, None)
        limiter.enabled = False
        limiter.reset()