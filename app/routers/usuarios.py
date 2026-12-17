from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.usuarios import (
    UsuarioAdminCrear,
    UsuarioCambiarPassword,
    UsuarioRespuesta,
)
from app.services.usuario_service import ServicioUsuarios

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))


def get_servicio(db: DbSession) -> ServicioUsuarios:
    return ServicioUsuarios(db, RepositorioUsuariosDB(db))


ServicioUsuariosDep = Annotated[ServicioUsuarios, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    response_model=UsuarioRespuesta,
    summary="Crear usuario administrador",
    description="Solo administrador. Crea una cuenta de administrador.",
    dependencies=[solo_administrador],
)
def crear_usuario(
    datos: UsuarioAdminCrear,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    return servicio.crear_administrador(actual, datos.email, datos.password)


# ──── READ ────

@router.get(
    "",
    response_model=list[UsuarioRespuesta],
    summary="Listar usuarios",
    description="Solo administrador. Paginado, con filtros opcionales por rol y estado.",
    dependencies=[solo_administrador],
)
def listar_usuarios(
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
    pagina: int = Query(1, ge=1),
    tamano: int = Query(20, ge=1, le=100),
    rol: RolUsuario | None = None,
    activo: bool | None = None,
):
    return servicio.listar(actual, pagina=pagina, tamano=tamano, rol=rol, activo=activo)


@router.get(
    "/{usuario_id}",
    response_model=UsuarioRespuesta,
    summary="Obtener usuario por ID",
    dependencies=[solo_administrador],
)
def obtener_usuario(
    usuario_id: int,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    return servicio.leer(actual, usuario_id)


# ──── UPDATE (contraseña) ────

@router.patch(
    "/me/password",
    summary="Cambiar mi contraseña",
    description="Cualquier usuario logueado. Requiere la contraseña actual.",
)
def cambiar_mi_password(
    datos: UsuarioCambiarPassword,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    servicio.cambiar_password_propia(actual, datos.password_actual, datos.password_nueva)
    return {"mensaje": "Contraseña actualizada"}


# ──── ESTADO ────

@router.patch(
    "/{usuario_id}/desactivar",
    response_model=UsuarioRespuesta,
    summary="Desactivar usuario",
    dependencies=[solo_administrador],
)
def desactivar_usuario(
    usuario_id: int,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    return servicio.desactivar(actual, usuario_id)


@router.patch(
    "/{usuario_id}/activar",
    response_model=UsuarioRespuesta,
    summary="Activar usuario",
    dependencies=[solo_administrador],
)
def activar_usuario(
    usuario_id: int,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    return servicio.activar(actual, usuario_id)