"""Pruebas de reglas de negocio de Turnos (RF-05, RF-06, RF-07) e índice único."""

from datetime import datetime

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions.domain import (
    AccessDeniedError,
    EstadoTurnoInvalidoError,
    HorarioNoDisponibleError,
    PacienteRequeridoError,
    RecursoInactivoError,
    TurnoEnElPasadoError,
    TurnoFueraDeHorarioError,
    TurnoNoEncontradoError,
)
from app.models import EstadoTurno, Turno
from app.schemas.turno import TurnoCrear
from app.services import turno_service

# Lunes futuro fijo para pruebas deterministas (2027-01-04 es lunes)
AHORA_REF = datetime(2027, 1, 1, 10, 0)
LUNES_0900 = datetime(2027, 1, 4, 9, 0)
LUNES_0930 = datetime(2027, 1, 4, 9, 30)
MARTES_0900 = datetime(2027, 1, 5, 9, 0)


def test_paciente_reserva_turno_propio(db_session: Session, datos_base: dict) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
        motivo="Control anual",
    )

    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )

    assert turno.id is not None
    assert turno.paciente_id == datos_base["paciente_1"].id
    assert turno.profesional_id == datos_base["profesional"].id
    assert turno.estado == EstadoTurno.RESERVADO.value
    assert turno.motivo == "Control anual"


def test_admin_reserva_turno_en_nombre_de_paciente(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=LUNES_0930,
        motivo="Derivación",
    )

    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_admin"], ahora=AHORA_REF
    )

    assert turno.paciente_id == datos_base["paciente_2"].id
    assert turno.estado == EstadoTurno.RESERVADO.value


def test_admin_sin_paciente_id_falla(db_session: Session, datos_base: dict) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )

    with pytest.raises(PacienteRequeridoError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_admin"], ahora=AHORA_REF
        )


def test_paciente_no_puede_reservar_para_otro(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=LUNES_0900,
    )

    with pytest.raises(AccessDeniedError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
        )


def test_profesional_no_puede_reservar(db_session: Session, datos_base: dict) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=LUNES_0900,
    )

    with pytest.raises(AccessDeniedError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_prof"], ahora=AHORA_REF
        )


def test_impide_doble_turno_activo_mismo_profesional(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )

    with pytest.raises(HorarioNoDisponibleError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_pac_2"], ahora=AHORA_REF
        )


def test_indice_unico_parcial_en_postgresql(
    db_session: Session, datos_base: dict
) -> None:
    """Verifica que PostgreSQL rechaza doble turno activo y permite tras cancelar."""
    prof_id = datos_base["profesional"].id
    turno_1 = Turno(
        profesional_id=prof_id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=LUNES_0900,
        estado=EstadoTurno.RESERVADO.value,
    )
    db_session.add(turno_1)
    db_session.commit()

    # Inserción directa saltando el servicio: PostgreSQL debe frenarla
    turno_duplicado = Turno(
        profesional_id=prof_id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=LUNES_0900,
        estado=EstadoTurno.RESERVADO.value,
    )
    db_session.add(turno_duplicado)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()

    # Al cancelar turno_1, el índice único parcial libera el horario
    turno_1 = db_session.get(Turno, turno_1.id)
    assert turno_1 is not None
    turno_1.estado = EstadoTurno.CANCELADO.value
    db_session.commit()

    turno_nuevo = Turno(
        profesional_id=prof_id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=LUNES_0900,
        estado=EstadoTurno.RESERVADO.value,
    )
    db_session.add(turno_nuevo)
    db_session.commit()
    assert turno_nuevo.id is not None


def test_impide_turno_en_el_pasado(db_session: Session, datos_base: dict) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=datetime(2026, 12, 28, 9, 0),
    )

    with pytest.raises(TurnoEnElPasadoError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
        )


def test_impide_turno_fuera_de_horario(db_session: Session, datos_base: dict) -> None:
    fechas_invalidas = [
        MARTES_0900,  # Día sin horario de atención
        datetime(2027, 1, 4, 8, 30),  # Antes de hora_desde (09:00)
        datetime(2027, 1, 4, 12, 0),  # Empieza justo en hora_hasta (excede franja)
        datetime(2027, 1, 4, 11, 45),  # Termina 12:15 (excede hora_hasta 12:00)
        datetime(2027, 1, 4, 9, 15),  # Desalineado con duración de 30 min
        datetime(2027, 1, 4, 9, 0, 30),  # Con segundos distintos de 0
    ]

    for fecha_invalida in fechas_invalidas:
        datos = TurnoCrear(
            profesional_id=datos_base["profesional"].id,
            fecha_hora=fecha_invalida,
        )
        with pytest.raises(TurnoFueraDeHorarioError):
            turno_service.reservar_turno(
                db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
            )


def test_impide_reservar_con_profesional_inactivo(
    db_session: Session, datos_base: dict
) -> None:
    datos_base["profesional"].activo = False
    db_session.commit()

    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    with pytest.raises(RecursoInactivoError):
        turno_service.reservar_turno(
            db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
        )


def test_paciente_cancela_propio_y_libera_horario(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )

    cancelado = turno_service.cancelar_turno(
        db_session, turno.id, datos_base["usuario_pac_1"]
    )
    assert cancelado.estado == EstadoTurno.CANCELADO.value

    # Otro paciente puede reservar ese mismo horario inmediatamente
    re_reservado = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_2"], ahora=AHORA_REF
    )
    assert re_reservado.id != turno.id
    assert re_reservado.paciente_id == datos_base["paciente_2"].id


def test_paciente_no_puede_cancelar_turno_ajeno(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )

    with pytest.raises(TurnoNoEncontradoError):
        turno_service.cancelar_turno(db_session, turno.id, datos_base["usuario_pac_2"])


def test_admin_cancela_cualquier_turno(db_session: Session, datos_base: dict) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )

    cancelado = turno_service.cancelar_turno(
        db_session, turno.id, datos_base["usuario_admin"]
    )
    assert cancelado.estado == EstadoTurno.CANCELADO.value


def test_no_se_puede_cancelar_turno_ya_cancelado_o_atendido(
    db_session: Session, datos_base: dict
) -> None:
    datos = TurnoCrear(
        profesional_id=datos_base["profesional"].id,
        fecha_hora=LUNES_0900,
    )
    turno = turno_service.reservar_turno(
        db_session, datos, datos_base["usuario_pac_1"], ahora=AHORA_REF
    )
    turno.estado = EstadoTurno.ATENDIDO.value
    db_session.commit()

    with pytest.raises(EstadoTurnoInvalidoError):
        turno_service.cancelar_turno(db_session, turno.id, datos_base["usuario_admin"])
