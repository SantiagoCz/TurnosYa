from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.horario_atencion import HorarioAtencion


class RepositorioHorarios(Protocol):
    def buscar_por_id(self, horario_id: int) -> HorarioAtencion | None: ...
    def listar_por_dia(
        self, profesional_id: int, dia_semana: int
    ) -> list[HorarioAtencion]: ...
    def listar_por_profesional(self, profesional_id: int) -> list[HorarioAtencion]: ...
    def guardar(self, horario: HorarioAtencion) -> HorarioAtencion: ...
    def eliminar(self, horario: HorarioAtencion) -> None: ...


class RepositorioHorariosDB:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, horario_id: int) -> HorarioAtencion | None:
        return self.db.get(HorarioAtencion, horario_id)

    def listar_por_dia(
        self, profesional_id: int, dia_semana: int
    ) -> list[HorarioAtencion]:
        consulta = (
            select(HorarioAtencion)
            .where(
                HorarioAtencion.profesional_id == profesional_id,
                HorarioAtencion.dia_semana == dia_semana,
            )
            .order_by(HorarioAtencion.hora_desde)
        )
        return list(self.db.scalars(consulta))

    def listar_por_profesional(self, profesional_id: int) -> list[HorarioAtencion]:
        consulta = (
            select(HorarioAtencion)
            .where(HorarioAtencion.profesional_id == profesional_id)
            .order_by(HorarioAtencion.dia_semana, HorarioAtencion.hora_desde)
        )
        return list(self.db.scalars(consulta))

    def guardar(self, horario: HorarioAtencion) -> HorarioAtencion:
        # flush, no commit: el commit lo hace el servicio
        self.db.add(horario)
        self.db.flush()
        return horario

    def eliminar(self, horario: HorarioAtencion) -> None:
        self.db.delete(horario)
        self.db.flush()