import pytest
from pydantic import ValidationError

from app.schemas.auth.usuarios import (
    UsuarioAdminCrear,
    UsuarioCambiarPassword,
    UsuarioRespuesta,
)


def test_admin_crear_normaliza_email_y_valida_password():
    schema = UsuarioAdminCrear(
        email="  Admin@TurnosYa.Com ",
        password="password123",
    )

    assert schema.email == "admin@turnosya.com"
    assert schema.password == "password123"


@pytest.mark.parametrize("password_invalida", ["", "1234567", "abcdefg"])
def test_admin_crear_rechaza_password_corta(password_invalida: str):
    with pytest.raises(ValidationError) as exc_info:
        UsuarioAdminCrear(email="admin@turnosya.com", password=password_invalida)

    assert "La contraseña debe tener al menos 8 caracteres" in exc_info.value.errors()[0]["msg"]


@pytest.mark.parametrize("password_nueva_invalida", ["", "1234567", "abcdefg"])
def test_cambiar_password_rechaza_nueva_corta(password_nueva_invalida: str):
    with pytest.raises(ValidationError) as exc_info:
        UsuarioCambiarPassword(
            password_actual="cualquier_clave",
            password_nueva=password_nueva_invalida,
        )

    assert "La contraseña debe tener al menos 8 caracteres" in exc_info.value.errors()[0]["msg"]


def test_usuario_respuesta_desde_atributos():
    class UsuarioFake:
        id = 1
        email = "admin@turnosya.com"
        rol = "administrador"
        activo = True

    respuesta = UsuarioRespuesta.model_validate(UsuarioFake())

    assert respuesta.id == 1
    assert respuesta.email == "admin@turnosya.com"
    assert respuesta.rol == "administrador"
    assert respuesta.activo is True