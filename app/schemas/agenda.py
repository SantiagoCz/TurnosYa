"""Esquemas Pydantic v2 para disponibilidad (RF-04) y agenda profesional (RF-08)."""

from datetime import date, datetime

from pydantic import BaseModel

from app.models.enums import EstadoTurno


class DisponibilidadRespuesta(BaseModel):
    """Horarios libres de un profesional en una fecha determinada (RF-04)."""

    profesional_id: int
    fecha: date
    duracion_turno_minutos: int
    horarios_libres: list[datetime]

    model_config = {"from_attributes": True}


class AgendaEstadoActualizar(BaseModel):
    """Datos para marcar un turno como atendido o ausente (RF-08)."""

    estado: EstadoTurno
