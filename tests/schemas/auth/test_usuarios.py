import pytest
from pydantic import ValidationError

from app.schemas.auth.usuarios import UsuarioCambiarPassword, UsuarioResetearPassword


def test_reset_rechaza_contrasena_de_siete_caracteres():
    with pytest.raises(ValidationError) as error:
        UsuarioResetearPassword(password="abc1234")
    assert "La contraseña debe tener al menos 8 caracteres" in error.value.errors()[0]["msg"]


def test_cambio_propio_rechaza_nueva_de_siete_caracteres():
    with pytest.raises(ValidationError) as error:
        UsuarioCambiarPassword(password_actual="clave12345", password_nueva="abc1234")
    assert "La contraseña debe tener al menos 8 caracteres" in error.value.errors()[0]["msg"]