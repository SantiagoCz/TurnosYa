from pydantic import BaseModel, EmailStr, field_validator

from app.models.enums import RolUsuario


class UsuarioCrear(BaseModel):
    email: EmailStr
    password: str
    rol: RolUsuario

    @field_validator("password")
    @classmethod
    def password_minimo_ocho(cls, valor: str) -> str:
        if len(valor) < 8:
            raise ValueError("La contraseña debe tener al menos 8 caracteres")
        return valor


class UsuarioActualizar(BaseModel):
    rol: RolUsuario | None = None
    activo: bool | None = None