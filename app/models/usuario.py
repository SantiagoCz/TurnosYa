"""Modelo ORM para la entidad Usuario."""

from __future__ import annotations

from typing import TYPE_CHECKING

from sqlalchemy import Boolean, CheckConstraint, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.paciente import Paciente
    from app.models.profesional import Profesional


class Usuario(Base):
    """Cuenta de acceso al sistema (1:0..1 con Profesional o Paciente)."""

    __tablename__ = "usuarios"
    __table_args__ = (
        CheckConstraint(
            "rol IN ('administrador', 'profesional', 'paciente')",
            name="ck_usuarios_rol",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(
        String(255), unique=True, index=True, nullable=False
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    rol: Mapped[str] = mapped_column(String(20), nullable=False)
    activo: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    profesional: Mapped[Profesional | None] = relationship(
        back_populates="usuario", uselist=False
    )
    paciente: Mapped[Paciente | None] = relationship(
        back_populates="usuario", uselist=False
    )

    def __repr__(self) -> str:
        return f"Usuario(id={self.id!r}, email={self.email!r}, rol={self.rol!r})"
