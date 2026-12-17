from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.especialidad import Especialidad


class RepositorioEspecialidades(Protocol):
    def buscar_por_id(self, especialidad_id: int) -> Especialidad | None: ...
    def buscar_por_nombre(self, nombre: str) -> Especialidad | None: ...
    def listar(
        self, desde: int, cantidad: int, activo: bool | None = None
    ) -> list[Especialidad]: ...
    def guardar(self, especialidad: Especialidad) -> Especialidad: ...


class RepositorioEspecialidadesDB:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, especialidad_id: int) -> Especialidad | None:
        return self.db.get(Especialidad, especialidad_id)

    def buscar_por_nombre(self, nombre: str) -> Especialidad | None:
        return self.db.scalar(
            select(Especialidad).where(
                func.lower(Especialidad.nombre) == nombre.lower()
            )
        )

    def listar(
        self, desde: int, cantidad: int, activo: bool | None = None
    ) -> list[Especialidad]:
        consulta = select(Especialidad)
        if activo is not None:
            consulta = consulta.where(Especialidad.activo == activo)
        consulta = consulta.order_by(Especialidad.nombre).offset(desde).limit(cantidad)
        return list(self.db.scalars(consulta))

    def guardar(self, especialidad: Especialidad) -> Especialidad:
        self.db.add(especialidad)
        self.db.flush()
        return especialidad