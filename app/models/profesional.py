"""Modelo ORM para la entidad Profesional."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.especialidad import Especialidad
    from app.models.horario_atencion import HorarioAtencion
    from app.models.turno import Turno
    from app.models.usuario import Usuario


class Profesional(Base):
    """Profesional de salud vinculado 1:1 con Usuario y N:1 con Especialidad."""

    __tablename__ = "profesionales"
    __table_args__ = (
        CheckConstraint(
            "duracion_turno_minutos > 0",
            name="ck_profesionales_duracion_turno_positiva",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), unique=True, nullable=False
    )
    especialidad_id: Mapped[int] = mapped_column(
        ForeignKey("especialidades.id"), index=True, nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)
    matricula: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    duracion_turno_minutos: Mapped[int] = mapped_column(
        Integer, default=30, nullable=False
    )
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    usuario: Mapped[Usuario] = relationship(back_populates="profesional")
    especialidad: Mapped[Especialidad] = relationship(back_populates="profesionales")
    horarios_atencion: Mapped[list[HorarioAtencion]] = relationship(
        back_populates="profesional"
    )
    turnos: Mapped[list[Turno]] = relationship(back_populates="profesional")

    def __repr__(self) -> str:
        return (
            f"Profesional(id={self.id!r}, nombre={self.nombre!r}, "
            f"apellido={self.apellido!r}, matricula={self.matricula!r})"
        )
