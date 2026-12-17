"""Endpoints HTTP para disponibilidad (RF-04) y agenda profesional (RF-08)."""

from datetime import date
from typing import Annotated

from fastapi import APIRouter, Path, Query

from app.dependencies import CurrentUser, DbSession
from app.schemas.agenda import AgendaEstadoActualizar, DisponibilidadRespuesta
from app.schemas.turno import TurnoRespuesta
from app.services import agenda_service

router = APIRouter(tags=["Agenda y Disponibilidad"])


@router.get(
    "/profesionales/{profesional_id}/disponibilidad",
    response_model=DisponibilidadRespuesta,
    summary="Consultar disponibilidad de un profesional",
    description=(
        "Devuelve los horarios libres de un profesional para una fecha dada (RF-04). "
        "Disponible para cualquier usuario autenticado."
    ),
)
def consultar_disponibilidad(
    profesional_id: Annotated[int, Path(gt=0)],
    fecha: Annotated[date, Query(description="Fecha a consultar (YYYY-MM-DD)")],
    db: DbSession,
    usuario_actual: CurrentUser,
) -> DisponibilidadRespuesta:
    """Consulta los horarios libres de un profesional en una fecha (RF-04)."""
    _ = usuario_actual
    return agenda_service.consultar_disponibilidad(db, profesional_id, fecha)


@router.get(
    "/agenda",
    response_model=list[TurnoRespuesta],
    summary="Ver agenda propia del profesional",
    description=(
        "Solo profesionales. Lista los turnos del profesional autenticado, "
        "opcionalmente filtrados por fecha (RF-08)."
    ),
)
def ver_agenda(
    db: DbSession,
    usuario_actual: CurrentUser,
    fecha: Annotated[
        date | None,
        Query(description="Fecha opcional para filtrar la agenda (YYYY-MM-DD)"),
    ] = None,
) -> list[TurnoRespuesta]:
    """Devuelve la agenda del profesional autenticado filtrada por fecha (RF-08)."""
    return agenda_service.ver_agenda_profesional(db, usuario_actual, fecha=fecha)


@router.patch(
    "/agenda/turnos/{turno_id}/estado",
    response_model=TurnoRespuesta,
    summary="Marcar turno como atendido o ausente",
    description=(
        "Solo profesionales sobre sus propios turnos reservados (RF-08). "
        "El administrador no tiene permiso para registrar atención (403)."
    ),
)
def actualizar_estado_turno_agenda(
    turno_id: Annotated[int, Path(gt=0)],
    datos: AgendaEstadoActualizar,
    db: DbSession,
    usuario_actual: CurrentUser,
) -> TurnoRespuesta:
    """Marca un turno propio como atendido o ausente (RF-08)."""
    return agenda_service.marcar_estado_turno_profesional(
        db, turno_id, datos.estado, usuario_actual
    )
