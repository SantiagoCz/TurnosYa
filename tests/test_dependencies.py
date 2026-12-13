import pytest

from app.dependencies import require_roles
from app.exceptions.domain import AccessDeniedError
from app.models.enums import RolUsuario
from app.models.usuario import Usuario


def test_paciente_no_pasa_require_administrador():
    usuario = Usuario(id=1, email="a@b.com", password_hash="x", rol="paciente", activo=True)
    verificador = require_roles(RolUsuario.ADMINISTRADOR)
    with pytest.raises(AccessDeniedError):
        verificador(usuario)


def test_administrador_pasa_require_administrador():
    usuario = Usuario(id=1, email="a@b.com", password_hash="x", rol="administrador", activo=True)
    verificador = require_roles(RolUsuario.ADMINISTRADOR)
    assert verificador(usuario) is usuario