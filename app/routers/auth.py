from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.auth.auth import LoginRequest, TokenResponse
from app.services.auth_service import ServicioAuth

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post("/login", response_model=TokenResponse)
def login(datos: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    servicio = ServicioAuth(RepositorioUsuariosDB(db))
    return TokenResponse(access_token=servicio.login(datos.email, datos.password))