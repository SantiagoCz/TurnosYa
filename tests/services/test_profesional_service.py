# tests/services/test_profesional_service.py
import pytest

from app.exceptions.domain import (
    AccessDeniedError,
    EspecialidadNoEncontradaError,
    ProfesionalNoEncontradoError,
    UserAlreadyExistsError,
)
from app.models.profesional import Profesional
from app.schemas.profesional import (
    ProfesionalActualizar,
    ProfesionalActualizarPropio,
    ProfesionalCrear,
)
from app.services.profesional_service import ServicioProfesionales
from tests.services.fakes import CLAVE, profesional_de, usuario


@pytest.fixture
def servicio(db, repo_profesionales, repo_especialidades, servicio_usuarios):
    return ServicioProfesionales(
        db, repo_profesionales, repo_especialidades, servicio_usuarios
    )


def datos(especialidad_id, email="pro@x.com", matricula="MP-1"):
    return ProfesionalCrear(
        email=email,
        password=CLAVE,
        nombre="Ana",
        apellido="Pérez",
        matricula=matricula,
        especialidad_id=especialidad_id,
    )


class TestCrear:
    def test_admin_crea_usuario_y_profesional_en_un_commit(
        self, servicio, administrador, especialidad_activa, repo_usuarios, db
    ):
        profesional = servicio.crear(administrador, datos(especialidad_activa.id))
        cuenta = repo_usuarios.buscar_por_email("pro@x.com")
        assert cuenta.rol == "profesional"
        assert profesional.usuario_id == cuenta.id
        assert profesional.activo is True
        assert db.commits == 1

    def test_no_admin_no_crea_nada(
        self,
        servicio,
        profesional_activo,
        especialidad_activa,
        repo_usuarios,
        repo_profesionales,
    ):
        with pytest.raises(AccessDeniedError):
            servicio.crear(profesional_activo.usuario, datos(especialidad_activa.id))
        assert repo_usuarios.buscar_por_email("pro@x.com") is None
        assert len(repo_profesionales.items) == 1

    def test_especialidad_inexistente_no_crea_usuario(
        self, servicio, administrador, repo_usuarios
    ):
        with pytest.raises(EspecialidadNoEncontradaError):
            servicio.crear(administrador, datos(999))
        assert repo_usuarios.buscar_por_email("pro@x.com") is None

    def test_especialidad_inactiva_se_rechaza(
        self, servicio, administrador, especialidad_activa
    ):
        especialidad_activa.activo = False
        with pytest.raises(EspecialidadNoEncontradaError):
            servicio.crear(administrador, datos(especialidad_activa.id))

    def test_email_repetido_se_rechaza(
        self, servicio, administrador, especialidad_activa
    ):
        servicio.crear(administrador, datos(especialidad_activa.id))
        with pytest.raises(UserAlreadyExistsError):
            servicio.crear(
                administrador, datos(especialidad_activa.id, matricula="MP-2")
            )


class TestListar:
    def test_admin_lista_solo_activos_por_defecto(
        self,
        servicio,
        administrador,
        profesional_activo,
        repo_usuarios,
        repo_profesionales,
    ):
        cuenta = repo_usuarios.guardar(usuario("inactivo@x.com", "profesional"))
        repo_profesionales.guardar(
            Profesional(
                usuario_id=cuenta.id,
                especialidad_id=profesional_activo.especialidad_id,
                nombre="Luis",
                apellido="Ruiz",
                matricula="MP-9",
                duracion_turno_minutos=30,
                activo=False,
            )
        )
        assert servicio.listar(administrador) == [profesional_activo]
        assert len(servicio.listar(administrador, solo_activos=False)) == 2

    def test_paciente_no_puede_listar(self, servicio, repo_usuarios):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(AccessDeniedError):
            servicio.listar(paciente)


class TestListarDisponibles:
    def test_paciente_ve_solo_activos(
        self, servicio, repo_usuarios, profesional_activo
    ):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        assert servicio.listar_disponibles(paciente) == [profesional_activo]

    def test_profesional_no_puede(self, servicio, profesional_activo):
        with pytest.raises(AccessDeniedError):
            servicio.listar_disponibles(profesional_activo.usuario)


class TestLeer:
    def test_admin_lee_cualquiera(self, servicio, administrador, profesional_activo):
        assert servicio.leer(administrador, profesional_activo.id) is profesional_activo

    def test_paciente_lee_activo(self, servicio, repo_usuarios, profesional_activo):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        assert servicio.leer(paciente, profesional_activo.id) is profesional_activo

    def test_paciente_no_ve_inactivo(
        self, servicio, repo_usuarios, profesional_activo
    ):
        profesional_activo.activo = False
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(ProfesionalNoEncontradoError):
            servicio.leer(paciente, profesional_activo.id)

    def test_profesional_lee_su_propio_perfil(self, servicio, profesional_activo):
        assert (
            servicio.leer(profesional_activo.usuario, profesional_activo.id)
            is profesional_activo
        )

    def test_profesional_lee_su_propio_perfil_aunque_este_inactivo(
        self, servicio, profesional_activo
    ):
        profesional_activo.activo = False
        assert (
            servicio.leer(profesional_activo.usuario, profesional_activo.id)
            is profesional_activo
        )

    def test_profesional_no_puede_leer_perfil_ajeno(
        self,
        servicio,
        repo_usuarios,
        repo_profesionales,
        especialidad_activa,
        profesional_activo,
    ):
        otra_cuenta = repo_usuarios.guardar(usuario("otro@x.com", "profesional"))
        ajeno = repo_profesionales.guardar(
            profesional_de(otra_cuenta, especialidad_activa.id)
        )
        with pytest.raises(AccessDeniedError):
            servicio.leer(profesional_activo.usuario, ajeno.id)

    def test_inexistente_da_error(self, servicio, administrador):
        with pytest.raises(ProfesionalNoEncontradoError):
            servicio.leer(administrador, 999)


class TestActualizar:
    def test_admin_cambia_datos_administrativos(
        self, servicio, administrador, profesional_activo
    ):
        actualizado = servicio.actualizar(
            administrador,
            profesional_activo.id,
            ProfesionalActualizar(nombre="Laura", duracion_turno_minutos=45),
        )
        assert actualizado.nombre == "Laura"
        assert actualizado.duracion_turno_minutos == 45
        assert actualizado.apellido == "Pérez"

    def test_profesional_no_puede_usar_actualizar_admin(
        self, servicio, profesional_activo
    ):
        with pytest.raises(AccessDeniedError):
            servicio.actualizar(
                profesional_activo.usuario,
                profesional_activo.id,
                ProfesionalActualizar(nombre="Laura"),
            )

    def test_especialidad_inexistente_se_rechaza(
        self, servicio, administrador, profesional_activo
    ):
        with pytest.raises(EspecialidadNoEncontradaError):
            servicio.actualizar(
                administrador,
                profesional_activo.id,
                ProfesionalActualizar(especialidad_id=999),
            )


class TestActualizarPropio:
    def test_profesional_cambia_sus_datos(self, servicio, profesional_activo):
        actualizado = servicio.actualizar_propio(
            profesional_activo.usuario,
            profesional_activo.id,
            ProfesionalActualizarPropio(apellido="Gómez"),
        )
        assert actualizado.apellido == "Gómez"

    def test_no_puede_editar_perfil_ajeno(
        self,
        servicio,
        repo_usuarios,
        repo_profesionales,
        especialidad_activa,
        profesional_activo,
    ):
        otra_cuenta = repo_usuarios.guardar(usuario("otro@x.com", "profesional"))
        ajeno = repo_profesionales.guardar(
            profesional_de(otra_cuenta, especialidad_activa.id)
        )
        with pytest.raises(ProfesionalNoEncontradoError):
            servicio.actualizar_propio(
                profesional_activo.usuario,
                ajeno.id,
                ProfesionalActualizarPropio(apellido="Hack"),
            )

    def test_admin_no_puede_usar_actualizar_propio(
        self, servicio, administrador, profesional_activo
    ):
        with pytest.raises(AccessDeniedError):
            servicio.actualizar_propio(
                administrador,
                profesional_activo.id,
                ProfesionalActualizarPropio(apellido="Gómez"),
            )


class TestEstado:
    def test_desactivar_apaga_perfil_y_cuenta(
        self, servicio, administrador, profesional_activo
    ):
        servicio.desactivar(administrador, profesional_activo.id)
        assert profesional_activo.activo is False
        assert profesional_activo.usuario.activo is False

    def test_activar_habilita_perfil_y_cuenta(
        self, servicio, administrador, profesional_activo
    ):
        servicio.desactivar(administrador, profesional_activo.id)
        servicio.activar(administrador, profesional_activo.id)
        assert profesional_activo.activo is True
        assert profesional_activo.usuario.activo is True

    def test_profesional_no_puede_desactivarse(self, servicio, profesional_activo):
        with pytest.raises(AccessDeniedError):
            servicio.desactivar(profesional_activo.usuario, profesional_activo.id)