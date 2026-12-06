import pytest
from pydantic import ValidationError

from app.schemas.auth.usuarios import UsuarioCrear


def test_contrasena_de_seis_caracteres_se_rechaza():
    with pytest.raises(ValidationError) as error:
        UsuarioCrear(email="a@b.com", password="abc123", rol="paciente")

    mensaje = error.value.errors()[0]["msg"]
    assert "La contraseña debe tener al menos 8 caracteres" in mensaje


def test_contrasena_de_ocho_caracteres_se_acepta():
    usuario = UsuarioCrear(email="a@b.com", password="abc12345", rol="paciente")
    assert usuario.password == "abc12345"