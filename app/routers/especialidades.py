from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.especialidad_repository import RepositorioEspecialidadesDB
from app.repositories.profesional_repository import RepositorioProfesionalesDB
from app.schemas.especialidad import (
    EspecialidadActualizar,
    EspecialidadCrear,
    EspecialidadRespuesta,
)
from app.services.especialidad_service import ServicioEspecialidades

router = APIRouter(prefix="/especialidades", tags=["Especialidades"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))


def get_servicio(db: DbSession) -> ServicioEspecialidades:
    return ServicioEspecialidades(
        db,
        RepositorioEspecialidadesDB(db),
        RepositorioProfesionalesDB(db),
    )


ServicioEspecialidadesDep = Annotated[ServicioEspecialidades, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    response_model=EspecialidadRespuesta,
    summary="Crear especialidad",
    dependencies=[solo_administrador],
)
def crear_especialidad(
    datos: EspecialidadCrear,
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
):
    return servicio.crear(actual, datos)


# ──── READ ────

@router.get(
    "",
    response_model=list[EspecialidadRespuesta],
    summary="Listar especialidades",
    description="Paginado. Por defecto solo activas.",
    dependencies=[solo_administrador],
)
def listar_especialidades(
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
    pagina: int = Query(1, ge=1),
    tamano: int = Query(20, ge=1, le=100),
    solo_activas: bool = True,
):
    return servicio.listar(actual, pagina=pagina, tamano=tamano, solo_activas=solo_activas)


@router.get(
    "/{especialidad_id}",
    response_model=EspecialidadRespuesta,
    summary="Obtener especialidad por ID",
    dependencies=[solo_administrador],
)
def obtener_especialidad(
    especialidad_id: int,
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
):
    return servicio.leer(actual, especialidad_id)


# ──── UPDATE ────

@router.patch(
    "/{especialidad_id}",
    response_model=EspecialidadRespuesta,
    summary="Actualizar especialidad",
    dependencies=[solo_administrador],
)
def actualizar_especialidad(
    especialidad_id: int,
    datos: EspecialidadActualizar,
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
):
    return servicio.actualizar(actual, especialidad_id, datos)


# ──── ESTADO ────

@router.patch(
    "/{especialidad_id}/desactivar",
    response_model=EspecialidadRespuesta,
    summary="Desactivar especialidad",
    description="No permitido si tiene profesionales activos.",
    dependencies=[solo_administrador],
)
def desactivar_especialidad(
    especialidad_id: int,
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
):
    return servicio.desactivar(actual, especialidad_id)


@router.patch(
    "/{especialidad_id}/activar",
    response_model=EspecialidadRespuesta,
    summary="Activar especialidad",
    dependencies=[solo_administrador],
)
def activar_especialidad(
    especialidad_id: int,
    actual: CurrentUser,
    servicio: ServicioEspecialidadesDep,
):
    return servicio.activar(actual, especialidad_id)