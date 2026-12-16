from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.dependencies import CurrentUser, require_roles
from app.models.enums import RolUsuario
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.usuarios import UsuarioAdminCrear, UsuarioCambiarPassword
from app.services.usuario_service import ServicioUsuarios

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])

DbSession = Annotated[Session, Depends(get_db)]

solo_administrador = Depends(require_roles(RolUsuario.ADMINISTRADOR))


def get_servicio(db: DbSession) -> ServicioUsuarios:
    return ServicioUsuarios(RepositorioUsuariosDB(db))


ServicioUsuariosDep = Annotated[ServicioUsuarios, Depends(get_servicio)]


# ──── CREATE ────

@router.post(
    "",
    status_code=201,
    summary="Crear usuario administrador",
    description="Solo administrador. Crea una cuenta de administrador.",
    dependencies=[solo_administrador],
)
def crear_usuario(
    datos: UsuarioAdminCrear,
    actual: CurrentUser,
    db: DbSession,
    servicio: ServicioUsuariosDep,
):
    usuario = servicio.crear_administrador(actual, datos.email, datos.password)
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