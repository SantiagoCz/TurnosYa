from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr


def _normalizar_email(valor: object) -> object:
    if isinstance(valor, str):
        return valor.strip().lower()
    return valor


def _normalizar_nombre(valor: object) -> object:
    if isinstance(valor, str):
        return " ".join(valor.split()).title()
    return valor


def _normalizar_nombre_especialidad(valor: object) -> object:
    if isinstance(valor, str):
        return " ".join(valor.split()).title()
    return valor


def _validar_password_minimo_ocho(valor: str) -> str:
    if len(valor) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    return valor


EmailNormalizado = Annotated[EmailStr, BeforeValidator(_normalizar_email)]
NombreNormalizado = Annotated[str, BeforeValidator(_normalizar_nombre)]
NombreEspecialidadNormalizado = Annotated[str, BeforeValidator(_normalizar_nombre_especialidad)]
PasswordValidador = Annotated[str, AfterValidator(_validar_password_minimo_ocho)]