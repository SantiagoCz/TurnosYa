from typing import Annotated

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.core.rate_limit import limiter
from app.database import get_db
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.auth import LoginRequest, TokenResponse
from app.services.auth_service import ServicioAuth

DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
@limiter.limit("5/minute")
def login(request: Request, datos: LoginRequest, db: DbSession) -> TokenResponse:
    servicio = ServicioAuth(RepositorioUsuariosDB(db))
    return TokenResponse(access_token=servicio.login(datos.email, datos.password))