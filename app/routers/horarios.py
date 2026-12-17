from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.horario_repository import RepositorioHorariosDB
from app.repositories.profesional_repository import RepositorioProfesionalesDB
from app.schemas.horario_atencion import HorarioAtencionCrear, HorarioAtencionRespuesta
from app.services.horario_service import ServicioHorarios

router = APIRouter(tags=["Horarios"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))


def get_servicio(db: DbSession) -> ServicioHorarios:
    return ServicioHorarios(
        db,
        RepositorioHorariosDB(db),
        RepositorioProfesionalesDB(db),
    )


ServicioHorariosDep = Annotated[ServicioHorarios, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "/profesionales/{profesional_id}/horarios",
    status_code=201,
    response_model=HorarioAtencionRespuesta,
    summary="Agregar horario de atención",
    description="Solo administrador. Rechaza franjas superpuestas y profesionales inactivos.",
    dependencies=[solo_administrador],
)
def agregar_horario(
    profesional_id: int,
    datos: HorarioAtencionCrear,
    actual: CurrentUser,
    servicio: ServicioHorariosDep,
):
    return servicio.agregar(actual, profesional_id, datos)


# ──── READ ────

@router.get(
    "/profesionales/{profesional_id}/horarios",
    response_model=list[HorarioAtencionRespuesta],
    summary="Listar horarios de un profesional",
    description="Solo administrador.",
    dependencies=[solo_administrador],
)
def listar_horarios(
    profesional_id: int,
    actual: CurrentUser,
    servicio: ServicioHorariosDep,
):
    return servicio.listar(actual, profesional_id)


# ──── DELETE ────

@router.delete(
    "/horarios/{horario_id}",
    status_code=204,
    summary="Eliminar horario de atención",
    description="Solo administrador.",
    dependencies=[solo_administrador],
)
def eliminar_horario(
    horario_id: int,
    actual: CurrentUser,
    servicio: ServicioHorariosDep,
):
    servicio.eliminar(actual, horario_id)