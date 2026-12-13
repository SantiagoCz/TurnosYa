from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.auth import LoginRequest, TokenResponse
from app.services.auth_service import ServicioAuth

DbSession = Annotated[Session, Depends(get_db)]

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(datos: LoginRequest, db: DbSession) -> TokenResponse:
    servicio = ServicioAuth(RepositorioUsuariosDB(db))
    return TokenResponse(access_token=servicio.login(datos.email, datos.password))