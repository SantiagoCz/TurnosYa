from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.usuarios import (
    UsuarioCambiarPassword,
    UsuarioCrear,
    UsuarioResetearPassword,
)
from app.services.usuario_service import ServicioUsuarios

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))

# TODO: vincular un Usuario a un Profesional o Paciente existente (que esté activo y no tenga usuario)


def get_servicio(db: DbSession) -> ServicioUsuarios:
    return ServicioUsuarios(RepositorioUsuariosDB(db))


ServicioUsuariosDep = Annotated[ServicioUsuarios, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    summary="Crear usuario de cualquier rol",
    description="Solo administrador. Crea la cuenta; el alta de profesional o paciente es otra operación.",
    dependencies=[solo_administrador],
)
def crear_usuario(
    datos: UsuarioCrear,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    usuario = servicio.crear(actual, datos.email, datos.password, datos.rol)
    db.commit()
    return {"id": usuario.id, "email": usuario.email, "rol": usuario.rol, "activo": usuario.activo}


# ──── READ ────

@router.get(
    "",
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
    usuarios = servicio.listar(actual, pagina=pagina, tamano=tamano, rol=rol, activo=activo)
    return [{"id": u.id, "email": u.email, "rol": u.rol, "activo": u.activo} for u in usuarios]


@router.get(
    "/{usuario_id}",
    summary="Obtener usuario por ID",
    dependencies=[solo_administrador],
)
def obtener_usuario(
    usuario_id: int,
    actual: CurrentUser,
    servicio: ServicioUsuariosDep,
):
    u = servicio.leer(actual, usuario_id)
    return {"id": u.id, "email": u.email, "rol": u.rol, "activo": u.activo}


# ──── UPDATE (contraseña) ────

@router.patch(
    "/me/password",
    summary="Cambiar mi contraseña",
    description="Cualquier usuario logueado. Requiere la contraseña actual.",
)
def cambiar_mi_password(
    datos: UsuarioCambiarPassword,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    servicio.cambiar_password_propia(actual, datos.password_actual, datos.password_nueva)
    db.commit()
    return {"mensaje": "Contraseña actualizada"}


@router.patch(
    "/{usuario_id}/password",
    summary="Resetear contraseña de un usuario",
    description="Solo administrador. No pide la contraseña actual. Problema: el admin la elige.",
    dependencies=[solo_administrador],
)
def resetear_password(
    usuario_id: int,
    datos: UsuarioResetearPassword,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    servicio.resetear_password(actual, usuario_id, datos.password)
    db.commit()
    return {"id": usuario_id, "mensaje": "Contraseña restablecida"}


# ──── ESTADO ────

@router.patch(
    "/{usuario_id}/desactivar",
    summary="Desactivar usuario",
    dependencies=[solo_administrador],
)
def desactivar_usuario(
    usuario_id: int,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    u = servicio.desactivar(actual, usuario_id)
    db.commit()
    return {"id": u.id, "activo": u.activo}


@router.patch(
    "/{usuario_id}/activar",
    summary="Activar usuario",
    dependencies=[solo_administrador],
)
def activar_usuario(
    usuario_id: int,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    u = servicio.activar(actual, usuario_id)
    db.commit()
    return {"id": u.id, "activo": u.activo}