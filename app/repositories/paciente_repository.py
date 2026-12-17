from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.paciente import Paciente


class RepositorioPacientes(Protocol):
    def buscar_por_id(self, paciente_id: int) -> Paciente | None: ...
    def buscar_por_usuario_id(self, usuario_id: int) -> Paciente | None: ...
    def listar(self, desde: int, cantidad: int) -> list[Paciente]: ...
    def guardar(self, paciente: Paciente) -> Paciente: ...


class RepositorioPacientesDB:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, paciente_id: int) -> Paciente | None:
        return self.db.get(Paciente, paciente_id)

    def buscar_por_usuario_id(self, usuario_id: int) -> Paciente | None:
        return self.db.scalar(
            select(Paciente).where(Paciente.usuario_id == usuario_id)
        )

    def listar(self, desde: int, cantidad: int) -> list[Paciente]:
        consulta = (
            select(Paciente)
            .order_by(Paciente.apellido, Paciente.nombre)
            .offset(desde)
            .limit(cantidad)
        )
        return list(self.db.scalars(consulta))

    def guardar(self, paciente: Paciente) -> Paciente:
        self.db.add(paciente)
        self.db.flush()
        return paciente