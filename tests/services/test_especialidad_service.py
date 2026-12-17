import pytest
from sqlalchemy.exc import IntegrityError  # noqa: F401

from app.exceptions.domain import (
    AccessDeniedError,
    EspecialidadDuplicadaError,
    EspecialidadEnUsoError,
    EspecialidadNoEncontradaError,
)
from app.models.especialidad import Especialidad
from app.schemas.especialidad import EspecialidadActualizar, EspecialidadCrear
from app.services.especialidad_service import ServicioEspecialidades
from tests.services.fakes import usuario


@pytest.fixture
def servicio(db, repo_especialidades, repo_profesionales):
    return ServicioEspecialidades(db, repo_especialidades, repo_profesionales)


class TestCrear:
    def test_admin_crea_especialidad_activa(self, servicio, administrador, db):
        especialidad = servicio.crear(administrador, EspecialidadCrear(nombre="Pediatría"))
        assert especialidad.id is not None
        assert especialidad.activo is True
        assert db.commits == 1

    def test_no_admin_no_puede_crear(self, servicio, repo_usuarios, repo_especialidades):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(AccessDeniedError):
            servicio.crear(paciente, EspecialidadCrear(nombre="Pediatría"))
        assert repo_especialidades.items == []

    def test_nombre_repetido_se_rechaza(self, servicio, administrador, especialidad_activa):
        with pytest.raises(EspecialidadDuplicadaError):
            servicio.crear(administrador, EspecialidadCrear(nombre="Odontología"))

    def test_nombre_repetido_sin_distinguir_mayusculas(
        self, servicio, administrador, especialidad_activa
    ):
        with pytest.raises(EspecialidadDuplicadaError):
            servicio.crear(administrador, EspecialidadCrear(nombre="ODONTOLOGÍA"))

    def test_reactiva_si_existe_inactiva(
        self, servicio, administrador, especialidad_activa, repo_especialidades
    ):
        especialidad_activa.activo = False
        resultado = servicio.crear(administrador, EspecialidadCrear(nombre="Odontología"))
        assert resultado.id == especialidad_activa.id
        assert resultado.activo is True
        assert len(repo_especialidades.items) == 1

    def test_integrity_error_al_confirmar_se_traduce_y_hace_rollback(
        self, servicio, administrador, db
    ):
        db.fallar_en_commit = True
        with pytest.raises(EspecialidadDuplicadaError):
            servicio.crear(administrador, EspecialidadCrear(nombre="Pediatría"))
        assert db.rollbacks == 1


class TestListar:
    def test_por_defecto_solo_activas(
        self, servicio, administrador, especialidad_activa, repo_especialidades
    ):
        repo_especialidades.guardar(Especialidad(nombre="Pediatría", activo=False))
        nombres = [e.nombre for e in servicio.listar(administrador)]
        assert nombres == ["Odontología"]

    def test_incluye_inactivas_si_se_pide(
        self, servicio, administrador, especialidad_activa, repo_especialidades
    ):
        repo_especialidades.guardar(Especialidad(nombre="Pediatría", activo=False))
        assert len(servicio.listar(administrador, solo_activas=False)) == 2

    def test_no_admin_no_puede_listar(self, servicio, repo_usuarios):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(AccessDeniedError):
            servicio.listar(paciente)


class TestLeer:
    def test_inexistente_da_error(self, servicio, administrador):
        with pytest.raises(EspecialidadNoEncontradaError):
            servicio.leer(administrador, 999)


class TestActualizar:
    def test_cambia_nombre(self, servicio, administrador, especialidad_activa):
        actualizada = servicio.actualizar(
            administrador,
            especialidad_activa.id,
            EspecialidadActualizar(nombre="Odontopediatría"),
        )
        assert actualizada.nombre == "Odontopediatría"

    def test_mismo_nombre_propio_no_es_duplicado(
        self, servicio, administrador, especialidad_activa
    ):
        actualizada = servicio.actualizar(
            administrador,
            especialidad_activa.id,
            EspecialidadActualizar(nombre="Odontología"),
        )
        assert actualizada.id == especialidad_activa.id

    def test_no_puede_renombrar_a_nombre_existente(
        self, servicio, administrador, especialidad_activa, repo_especialidades
    ):
        repo_especialidades.guardar(Especialidad(nombre="Pediatría", activo=True))
        with pytest.raises(EspecialidadDuplicadaError):
            servicio.actualizar(
                administrador,
                especialidad_activa.id,
                EspecialidadActualizar(nombre="Pediatría"),
            )

    def test_no_admin_no_puede_actualizar(
        self, servicio, repo_usuarios, especialidad_activa
    ):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(AccessDeniedError):
            servicio.actualizar(
                paciente,
                especialidad_activa.id,
                EspecialidadActualizar(nombre="Otra"),
            )


class TestDesactivarActivar:
    def test_desactiva_sin_profesionales_activos(
        self, servicio, administrador, especialidad_activa
    ):
        assert servicio.desactivar(administrador, especialidad_activa.id).activo is False

    def test_no_desactiva_con_profesionales_activos(
        self,
        servicio,
        administrador,
        especialidad_activa,
        profesional_activo,
    ):
        with pytest.raises(EspecialidadEnUsoError):
            servicio.desactivar(administrador, especialidad_activa.id)
        assert especialidad_activa.activo is True

    def test_permite_desactivar_si_solo_hay_profesionales_inactivos(
        self,
        servicio,
        administrador,
        especialidad_activa,
        profesional_activo,
    ):
        profesional_activo.activo = False
        assert servicio.desactivar(administrador, especialidad_activa.id).activo is False

    def test_activar_reactiva(self, servicio, administrador, especialidad_activa):
        servicio.desactivar(administrador, especialidad_activa.id)
        assert servicio.activar(administrador, especialidad_activa.id).activo is True

    def test_no_admin_no_puede_desactivar(
        self, servicio, repo_usuarios, especialidad_activa
    ):
        paciente = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
        with pytest.raises(AccessDeniedError):
            servicio.desactivar(paciente, especialidad_activa.id)