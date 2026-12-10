from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.exceptions.domain import (
    AccessDeniedError,
    InvalidTokenError,
    UserNotAvailableError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario

bearer = HTTPBearer(auto_error=False)

DbSession = Annotated[Session, Depends(get_db)]


def get_current_user(
    creds: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
    db: DbSession,
) -> Usuario:
    if creds is None:
        raise InvalidTokenError("Token requerido")

    try:
        payload = decode_access_token(creds.credentials)
        usuario_id = int(payload["sub"])
    except (jwt.InvalidTokenError, KeyError, ValueError) as err:
        raise InvalidTokenError("Token inválido o vencido") from err

    usuario = db.scalar(select(Usuario).where(Usuario.id == usuario_id))
    if usuario is None or not usuario.activo:
        raise UserNotAvailableError("Usuario no disponible")
    return usuario


CurrentUser = Annotated[Usuario, Depends(get_current_user)]


def require_roles(*roles: RolUsuario) -> Callable[[Usuario], Usuario]:
    def verificar(actual: CurrentUser) -> Usuario:
        if RolUsuario(actual.rol) not in roles:
            raise AccessDeniedError("No tenés permisos para realizar esta acción")
        return actual

    return verificar