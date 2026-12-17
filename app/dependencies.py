from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.database import get_db
from app.exceptions.domain import InvalidTokenError, UserNotAvailableError
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.services.permisos import exigir_roles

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

    usuario = RepositorioUsuariosDB(db).buscar_por_id(usuario_id)
    if usuario is None or not usuario.activo:
        raise UserNotAvailableError("Usuario no disponible")
    return usuario


CurrentUser = Annotated[Usuario, Depends(get_current_user)]


def require_roles(*roles: RolUsuario) -> Callable[..., Usuario]:
    def verificar(actual: CurrentUser) -> Usuario:
        exigir_roles(actual, *roles)
        return actual

    return verificar