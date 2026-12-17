from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.especialidad_repository import RepositorioEspecialidadesDB
from app.repositories.profesional_repository import RepositorioProfesionalesDB
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.profesional import (
    ProfesionalActualizar,
    ProfesionalActualizarPropio,
    ProfesionalCrear,
    ProfesionalRespuesta,
)
from app.services.profesional_service import ServicioProfesionales
from app.services.usuario_service import ServicioUsuarios

router = APIRouter(prefix="/profesionales", tags=["Profesionales"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))
admin_o_paciente = Depends(
    require_roles(RolUsuario.ADMINISTRADOR, RolUsuario.PACIENTE)
)
admin_paciente_o_profesional = Depends(
    require_roles(
        RolUsuario.ADMINISTRADOR,
        RolUsuario.PACIENTE,
        RolUsuario.PROFESIONAL,
    )
)

def get_servicio(db: DbSession) -> ServicioProfesionales:
    return ServicioProfesionales(
        db,
        RepositorioProfesionalesDB(db),
        RepositorioEspecialidadesDB(db),
        ServicioUsuarios(db, RepositorioUsuariosDB(db)),
    )


ServicioProfesionalesDep = Annotated[ServicioProfesionales, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    response_model=ProfesionalRespuesta,
    summary="Crear profesional",
    description="Solo administrador. La contraseña inicial la define el admin y no se devuelve.",
    dependencies=[solo_administrador],
)
def crear_profesional(
    datos: ProfesionalCrear,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.crear(actual, datos)


# ──── READ ────

@router.get(
    "",
    response_model=list[ProfesionalRespuesta],
    summary="Listar profesionales",
    description="Solo administrador. Por defecto solo activos.",
    dependencies=[solo_administrador],
)
def listar_profesionales(
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
    pagina: int = Query(1, ge=1),
    tamano: int = Query(20, ge=1, le=100),
    solo_activos: bool = True,
):
    return servicio.listar(actual, pagina=pagina, tamano=tamano, solo_activos=solo_activos)


@router.get(
    "/disponibles",
    response_model=list[ProfesionalRespuesta],
    summary="Listar profesionales disponibles para reservar",
    description="Administrador o paciente. Solo activos.",
    dependencies=[admin_o_paciente],
)
def listar_disponibles(
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
    pagina: int = Query(1, ge=1),
    tamano: int = Query(20, ge=1, le=100),
):
    return servicio.listar_disponibles(actual, pagina=pagina, tamano=tamano)


@router.get(
    "/{profesional_id}",
    response_model=ProfesionalRespuesta,
    summary="Obtener profesional por ID",
    description="Administrador, paciente (solo activos) o el propio profesional autenticado.",
    dependencies=[admin_paciente_o_profesional],
)
def obtener_profesional(
    profesional_id: int,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.leer(actual, profesional_id)


# ──── UPDATE ────

@router.patch(
    "/{profesional_id}",
    response_model=ProfesionalRespuesta,
    summary="Actualizar datos administrativos",
    description="Solo administrador. Puede cambiar nombre, apellido, especialidad y duración.",
    dependencies=[solo_administrador],
)
def actualizar_profesional(
    profesional_id: int,
    datos: ProfesionalActualizar,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.actualizar(actual, profesional_id, datos)


@router.patch(
    "/{profesional_id}/perfil",
    response_model=ProfesionalRespuesta,
    summary="Actualizar mis datos personales",
    description="Solo el profesional dueño del perfil. Puede cambiar nombre y apellido.",
)
def actualizar_perfil_propio(
    profesional_id: int,
    datos: ProfesionalActualizarPropio,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.actualizar_propio(actual, profesional_id, datos)


# ──── ESTADO ────

@router.patch(
    "/{profesional_id}/desactivar",
    response_model=ProfesionalRespuesta,
    summary="Desactivar profesional",
    description="Solo administrador. Bloquea también el login de la cuenta.",
    dependencies=[solo_administrador],
)
def desactivar_profesional(
    profesional_id: int,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.desactivar(actual, profesional_id)


@router.patch(
    "/{profesional_id}/activar",
    response_model=ProfesionalRespuesta,
    summary="Activar profesional",
    description="Solo administrador. Habilita también el login de la cuenta.",
    dependencies=[solo_administrador],
)
def activar_profesional(
    profesional_id: int,
    actual: CurrentUser,
    servicio: ServicioProfesionalesDep,
):
    return servicio.activar(actual, profesional_id)