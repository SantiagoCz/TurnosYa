"""Reglas de negocio para disponibilidad (RF-04) y agenda profesional (RF-08)."""

import logging
from datetime import date, datetime, timedelta

from sqlalchemy.orm import Session

from app.exceptions.domain import (
    EstadoTurnoInvalidoError,
    ProfesionalNoEncontradoError,
    RecursoInactivoError,
    TurnoNoEncontradoError,
)
from app.models.enums import EstadoTurno
from app.models.turno import Turno
from app.models.usuario import Usuario
from app.repositories import agenda_repository
from app.schemas.agenda import DisponibilidadRespuesta
from app.services.permisos import exigir_profesional

logger = logging.getLogger(__name__)

ESTADOS_MARCABLES_PROFESIONAL = (EstadoTurno.ATENDIDO, EstadoTurno.AUSENTE)


def _normalizar_referencia(ahora: datetime | None) -> datetime:
    """Devuelve la fecha/hora de referencia en formato naive local."""
    if ahora is None:
        return datetime.now()
    if ahora.tzinfo is not None:
        return ahora.astimezone().replace(tzinfo=None)
    return ahora


def consultar_disponibilidad(
    db: Session,
    profesional_id: int,
    fecha: date,
    ahora: datetime | None = None,
) -> DisponibilidadRespuesta:
    """Calcula los horarios libres de un profesional para una fecha (RF-04)."""
    profesional = agenda_repository.obtener_profesional_por_id(db, profesional_id)
    if profesional is None:
        raise ProfesionalNoEncontradoError(
            f"No existe un profesional con id {profesional_id}"
        )

    if (
        not profesional.activo
        or not profesional.usuario.activo
        or not profesional.especialidad.activo
    ):
        raise RecursoInactivoError(
            "El profesional o su especialidad no se encuentran activos"
        )

    referencia = _normalizar_referencia(ahora)
    horarios = agenda_repository.listar_horarios_profesional_en_dia(
        db, profesional.id, fecha.weekday()
    )
    ocupados = agenda_repository.listar_fechas_ocupadas_en_dia(
        db, profesional.id, fecha
    )

    duracion = timedelta(minutes=profesional.duracion_turno_minutos)
    horarios_libres: list[datetime] = []

    for franja in horarios:
        slot = datetime.combine(fecha, franja.hora_desde)
        limite = datetime.combine(fecha, franja.hora_hasta)
        while slot + duracion <= limite:
            if slot > referencia and slot not in ocupados:
                horarios_libres.append(slot)
            slot += duracion

    return DisponibilidadRespuesta(
        profesional_id=profesional.id,
        fecha=fecha,
        duracion_turno_minutos=profesional.duracion_turno_minutos,
        horarios_libres=horarios_libres,
    )


def ver_agenda_profesional(
    db: Session,
    usuario_actual: Usuario,
    fecha: date | None = None,
) -> list[Turno]:
    """Devuelve la agenda propia del profesional autenticado (RF-08)."""
    exigir_profesional(usuario_actual)

    profesional = agenda_repository.obtener_profesional_por_usuario(
        db, usuario_actual.id
    )
    if profesional is None:
        raise ProfesionalNoEncontradoError(
            "No existe un perfil de profesional asociado al usuario autenticado"
        )

    return agenda_repository.listar_agenda_profesional(db, profesional.id, fecha=fecha)


def marcar_estado_turno_profesional(
    db: Session,
    turno_id: int,
    nuevo_estado: EstadoTurno,
    usuario_actual: Usuario,
) -> Turno:
    """Marca un turno propio como atendido o ausente (RF-08).

    Solo el rol profesional puede ejecutar esta operación (el administrador recibe 403
    según la Sección 2.1 del SRS). Si el turno no existe o pertenece a otro profesional,
    devuelve 404 para evitar enumeración.
    """
    exigir_profesional(usuario_actual)

    if nuevo_estado not in ESTADOS_MARCABLES_PROFESIONAL:
        raise EstadoTurnoInvalidoError(
            "El profesional solo puede marcar turnos como 'atendido' o 'ausente'"
        )

    profesional = agenda_repository.obtener_profesional_por_usuario(
        db, usuario_actual.id
    )
    if profesional is None:
        raise ProfesionalNoEncontradoError(
            "No existe un perfil de profesional asociado al usuario autenticado"
        )

    turno = agenda_repository.obtener_turno_de_profesional(db, turno_id, profesional.id)
    if turno is None:
        raise TurnoNoEncontradoError("Turno no encontrado")

    if turno.estado != EstadoTurno.RESERVADO.value:
        raise EstadoTurnoInvalidoError(
            f"No se puede marcar como '{nuevo_estado.value}' un turno en estado "
            f"'{turno.estado}'"
        )

    turno.estado = nuevo_estado.value
    turno_actualizado = agenda_repository.guardar_turno(db, turno)

    logger.info(
        "Turno actualizado en agenda: id=%s profesional_id=%s nuevo_estado=%s "
        "por usuario_id=%s",
        turno_actualizado.id,
        turno_actualizado.profesional_id,
        turno_actualizado.estado,
        usuario_actual.id,
    )
    return turno_actualizado
