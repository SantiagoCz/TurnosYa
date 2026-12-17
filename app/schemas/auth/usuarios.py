from pydantic import BaseModel

from app.schemas.common import EmailNormalizado, PasswordValidador


class UsuarioAdminCrear(BaseModel):
    email: EmailNormalizado
    password: PasswordValidador


class UsuarioCambiarPassword(BaseModel):
    password_actual: str
    password_nueva: PasswordValidador


class UsuarioRespuesta(BaseModel):
    id: int
    email: str
    rol: str
    activo: bool

    model_config = {"from_attributes": True}