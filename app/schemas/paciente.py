import re

from pydantic import BaseModel, Field, field_validator

from app.schemas.common import EmailNormalizado, NombreNormalizado, PasswordValidador


class PacienteCrear(BaseModel):
    email: EmailNormalizado
    password: PasswordValidador
    nombre: NombreNormalizado = Field(max_length=100)
    apellido: NombreNormalizado = Field(max_length=100)
    documento: str
    telefono: str | None = Field(default=None, max_length=30)

    @field_validator("documento")
    @classmethod
    def validar_documento(cls, valor: str) -> str:
        if not re.fullmatch(r"\d{7,8}", valor):
            raise ValueError("El DNI debe tener exactamente 7 o 8 dígitos, sin puntos ni letras")
        return valor


class PacienteActualizar(BaseModel):
    nombre: NombreNormalizado | None = Field(default=None, max_length=100)
    apellido: NombreNormalizado | None = Field(default=None, max_length=100)
    telefono: str | None = Field(default=None, max_length=30)


class PacienteRespuesta(BaseModel):
    id: int
    usuario_id: int
    nombre: str
    apellido: str
    documento: str
    telefono: str | None

    model_config = {"from_attributes": True}