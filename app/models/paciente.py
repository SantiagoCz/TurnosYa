"""Modelo ORM para la entidad Paciente."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.turno import Turno
    from app.models.usuario import Usuario


class Paciente(Base):
    """Paciente del consultorio vinculado 1:1 con Usuario."""

    __tablename__ = "pacientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id"), unique=True, nullable=False
    )
    nombre: Mapped[str] = mapped_column(String(100), nullable=False)
    apellido: Mapped[str] = mapped_column(String(100), nullable=False)
    documento: Mapped[str] = mapped_column(
        String(30), unique=True, index=True, nullable=False
    )
    telefono: Mapped[str | None] = mapped_column(String(30), nullable=True)

    usuario: Mapped[Usuario] = relationship(back_populates="paciente")
    turnos: Mapped[list[Turno]] = relationship(back_populates="paciente")

    def __repr__(self) -> str:
        return (
            f"Paciente(id={self.id!r}, nombre={self.nombre!r}, "
            f"apellido={self.apellido!r}, documento={self.documento!r})"
        )
