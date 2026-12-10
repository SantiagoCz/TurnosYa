from pydantic import BaseModel

from app.models.enums import RolUsuario
from app.schemas.common import EmailNormalizado, NombreNormalizado, PasswordValidador


class UsuarioCrear(BaseModel):
    email: EmailNormalizado
    password: PasswordValidador
    rol: RolUsuario


class UsuarioResetearPassword(BaseModel):
    password: PasswordValidador


class UsuarioCambiarPassword(BaseModel):
    password_actual: str
    password_nueva: PasswordValidador