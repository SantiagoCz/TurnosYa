from pydantic import BaseModel

from app.schemas.common import EmailNormalizado, PasswordValidador


class UsuarioAdminCrear(BaseModel):
    email: EmailNormalizado
    password: PasswordValidador


class UsuarioResetearPassword(BaseModel):
    password: PasswordValidador


class UsuarioCambiarPassword(BaseModel):
    password_actual: str
    password_nueva: PasswordValidador