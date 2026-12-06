"""Modelo ORM para la entidad HorarioAtencion."""

from __future__ import annotations

from datetime import time
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, ForeignKey, Integer, Time
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.profesional import Profesional


class HorarioAtencion(Base):
    """Franja horaria semanal en la que atiende un profesional (0=lunes .. 6=domingo)."""

    __tablename__ = "horarios_atencion"
    __table_args__ = (
        CheckConstraint(
            "dia_semana >= 0 AND dia_semana <= 6",
            name="ck_horarios_atencion_dia_semana",
        ),
        CheckConstraint(
            "hora_desde < hora_hasta",
            name="ck_horarios_atencion_rango_valido",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    profesional_id: Mapped[int] = mapped_column(
        ForeignKey("profesionales.id"), index=True, nullable=False
    )
    dia_semana: Mapped[int] = mapped_column(Integer, nullable=False)
    hora_desde: Mapped[time] = mapped_column(Time, nullable=False)
    hora_hasta: Mapped[time] = mapped_column(Time, nullable=False)

    profesional: Mapped[Profesional] = relationship(back_populates="horarios_atencion")

    def __repr__(self) -> str:
        return (
            f"HorarioAtencion(id={self.id!r}, profesional_id={self.profesional_id!r}, "
            f"dia_semana={self.dia_semana!r}, {self.hora_desde}-{self.hora_hasta})"
        )
