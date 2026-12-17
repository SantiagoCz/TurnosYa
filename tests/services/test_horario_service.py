from datetime import time

import pytest

from app.exceptions.domain import (
    AccessDeniedError,
    HorarioNoEncontradoError,
    HorarioSuperpuestoError,
    ProfesionalNoEncontradoError,
    RecursoInactivoError,
)
from app.schemas.horario_atencion import HorarioAtencionCrear
from app.services.horario_service import ServicioHorarios
from tests.services.fakes import profesional_de, usuario


@pytest.fixture
def servicio(db, repo_horarios, repo_profesionales):
    return ServicioHorarios(db, repo_horarios, repo_profesionales)


def franja(dia=0, desde=9, hasta=12):
    return HorarioAtencionCrear(
        dia_semana=dia, hora_desde=time(desde), hora_hasta=time(hasta)
    )


class TestAgregar:
    def test_admin_agrega_franja_y_confirma(
        self, servicio, administrador, profesional_activo, db
    ):
        horario = servicio.agregar(administrador, profesional_activo.id, franja())
        assert horario.id is not None
        assert horario.profesional_id == profesional_activo.id
        assert db.commits == 1

    def test_franja_superpuesta_se_rechaza(
        self, servicio, administrador, profesional_activo, repo_horarios
    ):
        servicio.agregar(
            administrador, profesional_activo.id, franja(desde=9, hasta=12)
        )
        with pytest.raises(HorarioSuperpuestoError):
            servicio.agregar(
                administrador, profesional_activo.id, franja(desde=11, hasta=13)
            )
        assert len(repo_horarios.items) == 1

    def test_franjas_contiguas_no_se_superponen(
        self, servicio, administrador, profesional_activo, repo_horarios
    ):
        servicio.agregar(
            administrador, profesional_activo.id, franja(desde=9, hasta=12)
        )
        servicio.agregar(
            administrador, profesional_activo.id, franja(desde=12, hasta=14)
        )
        assert len(repo_horarios.items) == 2

    def test_mismo_rango_otro_dia_no_se_superpone(
        self, servicio, administrador, profesional_activo, repo_horarios
    ):
        servicio.agregar(
            administrador, profesional_activo.id, franja(dia=0, desde=9, hasta=12)
        )
        servicio.agregar(
            administrador, profesional_activo.id, franja(dia=1, desde=9, hasta=12)
        )
        assert len(repo_horarios.items) == 2

    def test_profesional_inexistente(self, servicio, administrador):
        with pytest.raises(ProfesionalNoEncontradoError):
            servicio.agregar(administrador, 999, franja())

    def test_profesional_inactivo_no_admite_horarios(
        self, servicio, administrador, profesional_activo
    ):
        profesional_activo.activo = False
        with pytest.raises(RecursoInactivoError):
            servicio.agregar(administrador, profesional_activo.id, franja())

    def test_no_admin_no_puede_agregar(self, servicio, profesional_activo):
        with pytest.raises(AccessDeniedError):
            servicio.agregar(
                profesional_activo.usuario, profesional_activo.id, franja()
            )


class TestListar:
    def test_devuelve_solo_horarios_del_profesional(
        self,
        servicio,
        administrador,
        profesional_activo,
        repo_usuarios,
        repo_profesionales,
    ):
        otra_cuenta = repo_usuarios.guardar(usuario("otro@x.com", "profesional"))
        otro = repo_profesionales.guardar(
            profesional_de(otra_cuenta, profesional_activo.especialidad_id)
        )
        servicio.agregar(administrador, profesional_activo.id, franja(dia=0))
        servicio.agregar(administrador, otro.id, franja(dia=1))

        horarios = servicio.listar(administrador, profesional_activo.id)
        assert [h.dia_semana for h in horarios] == [0]

    def test_profesional_inexistente(self, servicio, administrador):
        with pytest.raises(ProfesionalNoEncontradoError):
            servicio.listar(administrador, 999)

    def test_no_admin_no_puede_listar(self, servicio, profesional_activo):
        with pytest.raises(AccessDeniedError):
            servicio.listar(profesional_activo.usuario, profesional_activo.id)


class TestEliminar:
    def test_elimina_horario(
        self, servicio, administrador, profesional_activo, repo_horarios, db
    ):
        horario = servicio.agregar(administrador, profesional_activo.id, franja())
        servicio.eliminar(administrador, horario.id)
        assert repo_horarios.items == []
        assert db.commits == 2

    def test_horario_inexistente(self, servicio, administrador):
        with pytest.raises(HorarioNoEncontradoError):
            servicio.eliminar(administrador, 999)

    def test_no_admin_no_puede_eliminar(
        self, servicio, administrador, profesional_activo
    ):
        horario = servicio.agregar(administrador, profesional_activo.id, franja())
        with pytest.raises(AccessDeniedError):
            servicio.eliminar(profesional_activo.usuario, horario.id)