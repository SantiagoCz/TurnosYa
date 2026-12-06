"""Modelo ORM para la entidad asociativa Turno."""

from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base
from app.models.enums import EstadoTurno

if TYPE_CHECKING:
    from app.models.paciente import Paciente
    from app.models.profesional import Profesional


class Turno(Base):
    """Entidad asociativa N:M entre Profesional y Paciente.

    Incluye un índice único parcial en PostgreSQL sobre (profesional_id, fecha_hora)
    para filas no canceladas, impidiendo doble reserva a nivel de base de datos (RF-06)
    y liberando el horario automáticamente al cancelar (RF-07).
    """

    __tablename__ = "turnos"
    __table_args__ = (
        CheckConstraint(
            "estado IN ('reservado', 'cancelado', 'atendido', 'ausente')",
            name="ck_turnos_estado",
        ),
        Index(
            "uq_turnos_profesional_fecha_activo",
            "profesional_id",
            "fecha_hora",
            unique=True,
            postgresql_where=text("estado != 'cancelado'"),
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    profesional_id: Mapped[int] = mapped_column(
        ForeignKey("profesionales.id"), index=True, nullable=False
    )
    paciente_id: Mapped[int] = mapped_column(
        ForeignKey("pacientes.id"), index=True, nullable=False
    )
    fecha_hora: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    estado: Mapped[str] = mapped_column(
        String(20), default=EstadoTurno.RESERVADO.value, nullable=False
    )
    motivo: Mapped[str | None] = mapped_column(String(255), nullable=True)

    profesional: Mapped[Profesional] = relationship(back_populates="turnos")
    paciente: Mapped[Paciente] = relationship(back_populates="turnos")

    def __repr__(self) -> str:
        return (
            f"Turno(id={self.id!r}, profesional_id={self.profesional_id!r}, "
            f"paciente_id={self.paciente_id!r}, fecha_hora={self.fecha_hora!r}, "
            f"estado={self.estado!r})"
        )
