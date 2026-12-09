import pytest

from app.core.security import hash_password, verify_password
from app.exceptions.domain import (
    AccessDeniedError,
    NotAllowedOperationError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.services.usuario_service import ServicioUsuarios
from tests.services.repositorio_memoria_usuarios import RepositorioMemoriaUsuarios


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


def _crear_usuario_en_repositorio(repositorio, email, rol):
    return repositorio.guardar(
        Usuario(
            email=email,
            password_hash=hash_password("clave12345"),
            rol=rol,
            activo=True,
        )
    )


def test_administrador_crea_profesional(servicio, administrador):
    nuevo = servicio.crear(administrador, "p@x.com", "clave12345", RolUsuario.PROFESIONAL)
    assert nuevo.id is not None
    assert nuevo.rol == "profesional"
    assert nuevo.password_hash != "clave12345"
    assert verify_password("clave12345", nuevo.password_hash)


def test_no_administrador_no_puede_crear(servicio, repositorio):
    paciente = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    with pytest.raises(AccessDeniedError):
        servicio.crear(paciente, "otro@x.com", "clave12345", RolUsuario.PACIENTE)


def test_email_repetido_al_crear_se_rechaza(servicio, administrador):
    servicio.crear(administrador, "p@x.com", "clave12345", RolUsuario.PACIENTE)
    with pytest.raises(UserAlreadyExistsError):
        servicio.crear(administrador, "p@x.com", "clave12345", RolUsuario.PROFESIONAL)


def test_administrador_lista_con_paginacion(servicio, administrador, repositorio):
    _crear_usuario_en_repositorio(repositorio, "a@x.com", "paciente")
    _crear_usuario_en_repositorio(repositorio, "b@x.com", "paciente")
    assert len(servicio.listar(administrador, pagina=1, tamano=2)) == 2
    assert len(servicio.listar(administrador, pagina=2, tamano=2)) == 1


def test_administrador_cambia_rol(servicio, administrador, repositorio):
    usuario = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    actualizado = servicio.actualizar(administrador, usuario.id, rol=RolUsuario.PROFESIONAL)
    assert actualizado.rol == "profesional"


def test_administrador_desactiva_usuario(servicio, administrador, repositorio):
    usuario = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    actualizado = servicio.actualizar(administrador, usuario.id, activo=False)
    assert actualizado.activo is False


def test_administrador_no_puede_desactivarse(servicio, administrador):
    with pytest.raises(NotAllowedOperationError):
        servicio.actualizar(administrador, administrador.id, activo=False)


def test_administrador_no_puede_quitarse_el_rol(servicio, administrador):
    with pytest.raises(NotAllowedOperationError):
        servicio.actualizar(administrador, administrador.id, rol=RolUsuario.PACIENTE)


def test_usuario_inexistente_da_error(servicio, administrador):
    with pytest.raises(UserNotFoundError):
        servicio.actualizar(administrador, 999, activo=False)


def test_listar_filtra_por_rol(servicio, administrador, repositorio):
    _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    _crear_usuario_en_repositorio(repositorio, "prof@x.com", "profesional")
    pacientes = servicio.listar(administrador, rol=RolUsuario.PACIENTE)
    assert [u.email for u in pacientes] == ["pac@x.com"]


def test_listar_filtra_por_activo(servicio, administrador, repositorio):
    _crear_usuario_en_repositorio(repositorio, "activo@x.com", "paciente")
    inactivo = _crear_usuario_en_repositorio(repositorio, "inactivo@x.com", "paciente")
    inactivo.activo = False
    repositorio.guardar(inactivo)
    assert [u.email for u in servicio.listar(administrador, activo=False)] == ["inactivo@x.com"]
    assert [u.email for u in servicio.listar(administrador, activo=True)] == [
        "admin@x.com",
        "activo@x.com",
    ]


def test_desactivar_y_activar(servicio, administrador, repositorio):
    usuario = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    assert servicio.desactivar(administrador, usuario.id).activo is False
    assert servicio.activar(administrador, usuario.id).activo is True


def test_no_administrador_no_puede_desactivar(servicio, repositorio):
    paciente = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    otro = _crear_usuario_en_repositorio(repositorio, "otro@x.com", "paciente")
    with pytest.raises(AccessDeniedError):
        servicio.desactivar(paciente, otro.id)


def test_administrador_no_puede_desactivarse_con_desactivar(servicio, administrador):
    with pytest.raises(NotAllowedOperationError):
        servicio.desactivar(administrador, administrador.id)


def test_resetear_password_sin_clave_actual(servicio, administrador, repositorio):
    usuario = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    servicio.resetear_password(administrador, usuario.id, "nueva12345")
    assert verify_password("nueva12345", usuario.password_hash)


def test_no_administrador_no_puede_resetear_password(servicio, repositorio):
    paciente = _crear_usuario_en_repositorio(repositorio, "pac@x.com", "paciente")
    otro = _crear_usuario_en_repositorio(repositorio, "otro@x.com", "paciente")
    with pytest.raises(AccessDeniedError):
        servicio.resetear_password(paciente, otro.id, "nueva12345")