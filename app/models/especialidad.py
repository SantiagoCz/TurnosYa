"""Modelo ORM para la entidad Especialidad."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.profesional import Profesional


class Especialidad(Base):
    """Especialidad médica que agrupa a muchos profesionales (1:N)."""

    __tablename__ = "especialidades"

    id: Mapped[int] = mapped_column(primary_key=True)
    nombre: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    profesionales: Mapped[list[Profesional]] = relationship(
        back_populates="especialidad"
    )

    def __repr__(self) -> str:
        return f"Especialidad(id={self.id!r}, nombre={self.nombre!r})"
