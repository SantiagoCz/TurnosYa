from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.profesional import Profesional


class RepositorioProfesionales(Protocol):
    def buscar_por_id(self, profesional_id: int) -> Profesional | None: ...
    def buscar_por_usuario_id(self, usuario_id: int) -> Profesional | None: ...
    def listar(
        self,
        desde: int,
        cantidad: int,
        activo: bool | None = None,
    ) -> list[Profesional]: ...
    def guardar(self, profesional: Profesional) -> Profesional: ...

    def contar_activos_por_especialidad(self, especialidad_id: int) -> int: ...


class RepositorioProfesionalesDB:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, profesional_id: int) -> Profesional | None:
        return self.db.get(Profesional, profesional_id)

    def buscar_por_usuario_id(self, usuario_id: int) -> Profesional | None:
        return self.db.scalar(
            select(Profesional).where(Profesional.usuario_id == usuario_id)
        )

    def listar(
        self,
        desde: int,
        cantidad: int,
        activo: bool | None = None,
    ) -> list[Profesional]:
        consulta = select(Profesional)
        if activo is not None:
            consulta = consulta.where(Profesional.activo == activo)
        consulta = consulta.order_by(Profesional.apellido).offset(desde).limit(cantidad)
        return list(self.db.scalars(consulta))

    def guardar(self, profesional: Profesional) -> Profesional:
        # flush, no commit: el commit lo hace el servicio
        self.db.add(profesional)
        self.db.flush()
        return profesional

    def contar_activos_por_especialidad(self, especialidad_id: int) -> int:
        consulta = select(func.count(Profesional.id)).where(
            Profesional.especialidad_id == especialidad_id,
            Profesional.activo.is_(True),
        )
        return self.db.scalar(consulta) or 0