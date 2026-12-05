"""Esquemas Pydantic v2 para el módulo de Turnos."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import EstadoTurno


class TurnoCrear(BaseModel):
    """Datos de entrada para reservar un turno (RF-05).

    - Si reserva un paciente, paciente_id se omite (se obtiene del usuario autenticado).
    - Si reserva un administrador, paciente_id es obligatorio.
    """

    profesional_id: int = Field(gt=0)
    fecha_hora: datetime
    motivo: str | None = Field(default=None, max_length=255)
    paciente_id: int | None = Field(default=None, gt=0)


class TurnoRespuesta(BaseModel):
    """Representación de salida de un turno."""

    id: int
    profesional_id: int
    paciente_id: int
    fecha_hora: datetime
    estado: EstadoTurno
    motivo: str | None

    model_config = ConfigDict(from_attributes=True)
