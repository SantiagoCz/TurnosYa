from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.paciente_repository import RepositorioPacientesDB
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.paciente import PacienteActualizar, PacienteCrear, PacienteRespuesta
from app.services.paciente_service import ServicioPacientes
from app.services.usuario_service import ServicioUsuarios

router = APIRouter(prefix="/pacientes", tags=["Pacientes"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))


def get_servicio(db: DbSession) -> ServicioPacientes:
    return ServicioPacientes(
        db,
        RepositorioPacientesDB(db),
        ServicioUsuarios(db, RepositorioUsuariosDB(db)),
    )


ServicioPacientesDep = Annotated[ServicioPacientes, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    response_model=PacienteRespuesta,
    summary="Registrar paciente",
    description="Público, con rate limit por IP. El rol se fija en el servidor.",
)
@limiter.limit("5/minute")
def registrar_paciente(
    request: Request,
    datos: PacienteCrear,
    servicio: ServicioPacientesDep,
):
    return servicio.registrar(datos)


# ──── READ ────
# Rutas fijas antes de /{paciente_id}.

@router.get(
    "",
    response_model=list[PacienteRespuesta],
    summary="Listar pacientes",
    description="Solo administrador. Paginado.",
    dependencies=[solo_administrador],
)
def listar_pacientes(
    actual: CurrentUser,
    servicio: ServicioPacientesDep,
    pagina: int = Query(1, ge=1),
    tamano: int = Query(20, ge=1, le=100),
):
    return servicio.listar(actual, pagina=pagina, tamano=tamano)


@router.get(
    "/{paciente_id}",
    response_model=PacienteRespuesta,
    summary="Obtener paciente por ID",
    description="Administrador o el propio paciente.",
)
def obtener_paciente(
    paciente_id: int,
    actual: CurrentUser,
    servicio: ServicioPacientesDep,
):
    return servicio.leer(actual, paciente_id)


# ──── UPDATE ────

@router.patch(
    "/{paciente_id}",
    response_model=PacienteRespuesta,
    summary="Actualizar mis datos personales",
    description="Solo el propio paciente. El documento no es editable.",
)
def actualizar_paciente(
    paciente_id: int,
    datos: PacienteActualizar,
    actual: CurrentUser,
    servicio: ServicioPacientesDep,
):
    return servicio.actualizar_propio(actual, paciente_id, datos)


# ──── ESTADO ────

@router.patch(
    "/{paciente_id}/desactivar",
    response_model=PacienteRespuesta,
    summary="Desactivar paciente",
    dependencies=[solo_administrador],
)
def desactivar_paciente(
    paciente_id: int,
    actual: CurrentUser,
    servicio: ServicioPacientesDep,
):
    return servicio.desactivar(actual, paciente_id)


@router.patch(
    "/{paciente_id}/activar",
    response_model=PacienteRespuesta,
    summary="Activar paciente",
    dependencies=[solo_administrador],
)
def activar_paciente(
    paciente_id: int,
    actual: CurrentUser,
    servicio: ServicioPacientesDep,
):
    return servicio.activar(actual, paciente_id)