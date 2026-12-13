import pytest

from app.core.security import hash_password, verify_password
from app.exceptions.domain import (
    AccessDeniedError,
    InvalidCredentialsError,
    NotAllowedOperationError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.services.usuario_service import ServicioUsuarios
from tests.services.repositorio_memoria_usuarios import RepositorioMemoriaUsuarios

CLAVE = "clave12345"


@pytest.fixture
def repositorio():
    return RepositorioMemoriaUsuarios()


@pytest.fixture
def servicio(repositorio):
    return ServicioUsuarios(repositorio)


@pytest.fixture
def administrador(repositorio):
    return repositorio.guardar(
        Usuario(
            email="admin@x.com",
            password_hash=hash_password("admin12345"),
            rol="administrador",
            activo=True,
        )
    )


def _crear_en_repositorio(repositorio, email, rol):
    return repositorio.guardar(
        Usuario(
            email=email,
            password_hash=hash_password(CLAVE),
            rol=rol,
            activo=True,
        )
    )


class TestCrear:
    def test_administrador_crea_profesional(self, servicio, administrador):
        nuevo = servicio.crear(administrador, "p@x.com", CLAVE, RolUsuario.PROFESIONAL)
        assert nuevo.id is not None
        assert nuevo.rol == "profesional"
        assert nuevo.activo is True

    def test_la_contrasena_se_guarda_hasheada(self, servicio, administrador):
        nuevo = servicio.crear(administrador, "p@x.com", CLAVE, RolUsuario.PACIENTE)
        assert nuevo.password_hash != CLAVE
        assert verify_password(CLAVE, nuevo.password_hash)

    def test_no_administrador_no_puede_crear(self, servicio, repositorio):
        paciente = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        with pytest.raises(AccessDeniedError):
            servicio.crear(paciente, "otro@x.com", CLAVE, RolUsuario.PACIENTE)

    def test_email_repetido_se_rechaza(self, servicio, administrador):
        servicio.crear(administrador, "p@x.com", CLAVE, RolUsuario.PACIENTE)
        with pytest.raises(UserAlreadyExistsError):
            servicio.crear(administrador, "p@x.com", CLAVE, RolUsuario.PROFESIONAL)


class TestListar:
    def test_pagina_y_tamano(self, servicio, administrador, repositorio):
        _crear_en_repositorio(repositorio, "a@x.com", "paciente")
        _crear_en_repositorio(repositorio, "b@x.com", "paciente")
        assert len(servicio.listar(administrador, pagina=1, tamano=2)) == 2
        assert len(servicio.listar(administrador, pagina=2, tamano=2)) == 1

    def test_filtra_por_rol(self, servicio, administrador, repositorio):
        _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        _crear_en_repositorio(repositorio, "prof@x.com", "profesional")
        pacientes = servicio.listar(administrador, rol=RolUsuario.PACIENTE)
        assert [u.email for u in pacientes] == ["pac@x.com"]

    def test_filtra_por_activo(self, servicio, administrador, repositorio):
        _crear_en_repositorio(repositorio, "activo@x.com", "paciente")
        inactivo = _crear_en_repositorio(repositorio, "inactivo@x.com", "paciente")
        inactivo.activo = False
        repositorio.guardar(inactivo)

        inactivos = servicio.listar(administrador, activo=False)
        activos = servicio.listar(administrador, activo=True)

        assert [u.email for u in inactivos] == ["inactivo@x.com"]
        assert [u.email for u in activos] == ["admin@x.com", "activo@x.com"]

    def test_no_administrador_no_puede_listar(self, servicio, repositorio):
        paciente = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        with pytest.raises(AccessDeniedError):
            servicio.listar(paciente)


class TestLeer:
    def test_usuario_inexistente_da_error(self, servicio, administrador):
        with pytest.raises(UserNotFoundError):
            servicio.leer(administrador, 999)


class TestEstado:
    def test_desactivar_y_activar(self, servicio, administrador, repositorio):
        usuario = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        assert servicio.desactivar(administrador, usuario.id).activo is False
        assert servicio.activar(administrador, usuario.id).activo is True

    def test_no_administrador_no_puede_desactivar(self, servicio, repositorio):
        paciente = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        otro = _crear_en_repositorio(repositorio, "otro@x.com", "paciente")
        with pytest.raises(AccessDeniedError):
            servicio.desactivar(paciente, otro.id)

    def test_administrador_no_puede_desactivarse(self, servicio, administrador):
        with pytest.raises(NotAllowedOperationError):
            servicio.desactivar(administrador, administrador.id)


class TestResetearPassword:
    def test_administrador_resetea_sin_clave_actual(
        self, servicio, administrador, repositorio
    ):
        usuario = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        servicio.resetear_password(administrador, usuario.id, "nueva12345")
        assert verify_password("nueva12345", usuario.password_hash)
        assert not verify_password(CLAVE, usuario.password_hash)

    def test_no_administrador_no_puede_resetear(self, servicio, repositorio):
        paciente = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        otro = _crear_en_repositorio(repositorio, "otro@x.com", "paciente")
        with pytest.raises(AccessDeniedError):
            servicio.resetear_password(paciente, otro.id, "nueva12345")


class TestCambiarPasswordPropia:
    def test_cambia_con_clave_actual_correcta(self, servicio, repositorio):
        usuario = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        servicio.cambiar_password_propia(usuario, CLAVE, "nueva12345")
        assert verify_password("nueva12345", usuario.password_hash)

    def test_clave_actual_incorrecta_se_rechaza_y_no_cambia(
        self, servicio, repositorio
    ):
        usuario = _crear_en_repositorio(repositorio, "pac@x.com", "paciente")
        with pytest.raises(InvalidCredentialsError):
            servicio.cambiar_password_propia(usuario, "mal", "nueva12345")
        assert verify_password(CLAVE, usuario.password_hash)