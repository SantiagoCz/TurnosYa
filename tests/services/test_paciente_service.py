import pytest
from pydantic import ValidationError

from app.exceptions.domain import (
    AccessDeniedError,
    PacienteNoEncontradoError,
    UserAlreadyExistsError,
)
from app.schemas.paciente import PacienteActualizar, PacienteCrear
from app.services.paciente_service import ServicioPacientes
from tests.services.fakes import CLAVE, paciente_de, usuario


@pytest.fixture
def servicio(db, repo_pacientes, servicio_usuarios):
    return ServicioPacientes(db, repo_pacientes, servicio_usuarios)


@pytest.fixture
def paciente_activo(repo_usuarios, repo_pacientes):
    cuenta = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
    return repo_pacientes.guardar(paciente_de(cuenta))


def datos(email="pac@x.com", documento="30123456"):
    return PacienteCrear(
        email=email,
        password=CLAVE,
        nombre="Juan",
        apellido="Gómez",
        documento=documento,
    )


class TestRegistrar:
    def test_crea_usuario_con_rol_paciente_y_perfil_en_un_commit(
        self, servicio, repo_usuarios, db
    ):
        paciente = servicio.registrar(datos())
        cuenta = repo_usuarios.buscar_por_email("pac@x.com")
        assert cuenta.rol == "paciente"
        assert cuenta.password_hash != CLAVE
        assert paciente.usuario_id == cuenta.id
        assert db.commits == 1

    def test_email_repetido_no_crea_perfil(self, servicio, repo_pacientes):
        servicio.registrar(datos())
        with pytest.raises(UserAlreadyExistsError):
            servicio.registrar(datos(documento="30999999"))
        assert len(repo_pacientes.items) == 1

    def test_documento_con_letras_se_rechaza_en_el_schema(self):
        with pytest.raises(ValidationError):
            datos(documento="3012abcd")


class TestListar:
    def test_admin_lista(self, servicio, administrador, paciente_activo):
        assert servicio.listar(administrador) == [paciente_activo]

    def test_paciente_no_puede_listar(self, servicio, paciente_activo):
        with pytest.raises(AccessDeniedError):
            servicio.listar(paciente_activo.usuario)


class TestLeer:
    def test_admin_lee_cualquiera(self, servicio, administrador, paciente_activo):
        assert servicio.leer(administrador, paciente_activo.id) is paciente_activo

    def test_paciente_lee_su_perfil(self, servicio, paciente_activo):
        assert servicio.leer(paciente_activo.usuario, paciente_activo.id) is paciente_activo

    def test_paciente_no_lee_perfil_ajeno(
        self, servicio, repo_usuarios, repo_pacientes, paciente_activo
    ):
        otra = repo_usuarios.guardar(usuario("otro@x.com", "paciente"))
        ajeno = repo_pacientes.guardar(paciente_de(otra, documento="30999999"))
        with pytest.raises(PacienteNoEncontradoError):
            servicio.leer(paciente_activo.usuario, ajeno.id)

    def test_inexistente(self, servicio, administrador):
        with pytest.raises(PacienteNoEncontradoError):
            servicio.leer(administrador, 999)


class TestActualizarPropio:
    def test_paciente_cambia_sus_datos(self, servicio, paciente_activo, db):
        actualizado = servicio.actualizar_propio(
            paciente_activo.usuario,
            paciente_activo.id,
            PacienteActualizar(telefono="3764000000"),
        )
        assert actualizado.telefono == "3764000000"
        assert db.commits == 1

    def test_no_puede_editar_perfil_ajeno(
        self, servicio, repo_usuarios, repo_pacientes, paciente_activo
    ):
        otra = repo_usuarios.guardar(usuario("otro@x.com", "paciente"))
        ajeno = repo_pacientes.guardar(paciente_de(otra, documento="30999999"))
        with pytest.raises(PacienteNoEncontradoError):
            servicio.actualizar_propio(
                paciente_activo.usuario, ajeno.id, PacienteActualizar(apellido="Hack")
            )

    def test_admin_no_puede_usar_actualizar_propio(
        self, servicio, administrador, paciente_activo
    ):
        with pytest.raises(AccessDeniedError):
            servicio.actualizar_propio(
                administrador, paciente_activo.id, PacienteActualizar(apellido="X")
            )


class TestEstado:
    def test_desactivar_apaga_la_cuenta(self, servicio, administrador, paciente_activo):
        servicio.desactivar(administrador, paciente_activo.id)
        assert paciente_activo.usuario.activo is False

    def test_activar_reactiva_la_cuenta(self, servicio, administrador, paciente_activo):
        servicio.desactivar(administrador, paciente_activo.id)
        servicio.activar(administrador, paciente_activo.id)
        assert paciente_activo.usuario.activo is True

    def test_paciente_no_puede_desactivarse(self, servicio, paciente_activo):
        with pytest.raises(AccessDeniedError):
            servicio.desactivar(paciente_activo.usuario, paciente_activo.id)