import re
from typing import Annotated

from pydantic import AfterValidator, BeforeValidator, EmailStr

# Título permitido solo al inicio del apellido de un profesional, con punto y espacio.
_TITULOS = r"(?:Dr|Dra|Lic)\. "

# Palabra de letras (incluye tildes y ñ), sin dígitos ni guion bajo.
_PARTE = r"[^\W\d_]+"

# Palabra que nunca puede ser un título sin punto, en ninguna posición.
_PARTE_SIN_TITULO = rf"(?!(?:Dr|Dra|Lic)\b){_PARTE}"

# Palabras separadas por espacio, apóstrofe o guion.
_PALABRAS = rf"{_PARTE_SIN_TITULO}(?:[ '\-]{_PARTE_SIN_TITULO})*"

# Nombre y apellido de persona: sin título.
_PATRON_NOMBRE = _PALABRAS
_PATRON_APELLIDO = _PALABRAS

# Apellido de profesional: admite título opcional al inicio.
_PATRON_APELLIDO_PROFESIONAL = rf"(?:{_TITULOS})?{_PALABRAS}"

# Nombre de especialidad: palabras separadas por espacios, guiones o barra (con o sin espacios).
_PATRON_ESPECIALIDAD = rf"{_PARTE}(?:(?:[ -]+| ?/ ?){_PARTE})*"


def _normalizar_email(valor: object) -> object:
    if isinstance(valor, str):
        return valor.strip().lower()
    return valor


def _normalizar_texto(valor: object) -> object:
    """Colapsa espacios internos y aplica capitalización de título."""
    if isinstance(valor, str):
        return " ".join(valor.split()).title()
    return valor


def _validar_nombre(valor: str) -> str:
    if not re.fullmatch(_PATRON_NOMBRE, valor):
        raise ValueError(
            "El nombre solo puede contener letras, espacios, guiones o apóstrofes"
        )
    return valor


def _validar_apellido(valor: str) -> str:
    if not re.fullmatch(_PATRON_APELLIDO, valor):
        raise ValueError(
            "El apellido solo puede contener letras, espacios, guiones o apóstrofes"
        )
    return valor


def _validar_apellido_profesional(valor: str) -> str:
    if not re.fullmatch(_PATRON_APELLIDO_PROFESIONAL, valor):
        raise ValueError(
            "El apellido solo puede contener letras, espacios, guiones o apóstrofes, "
            "y un título 'Dr.', 'Dra.' o 'Lic.' al inicio"
        )
    return valor


def _validar_nombre_especialidad(valor: str) -> str:
    if not re.fullmatch(_PATRON_ESPECIALIDAD, valor):
        raise ValueError(
            "El nombre de la especialidad solo puede contener letras, espacios, "
            "guiones o barras"
        )
    return valor


def _validar_password_minimo_ocho(valor: str) -> str:
    if len(valor) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")
    return valor


EmailNormalizado = Annotated[EmailStr, BeforeValidator(_normalizar_email)]

NombreNormalizado = Annotated[
    str,
    BeforeValidator(_normalizar_texto),
    AfterValidator(_validar_nombre),
]

ApellidoNormalizado = Annotated[
    str,
    BeforeValidator(_normalizar_texto),
    AfterValidator(_validar_apellido),
]

ApellidoProfesionalNormalizado = Annotated[
    str,
    BeforeValidator(_normalizar_texto),
    AfterValidator(_validar_apellido_profesional),
]

NombreEspecialidadNormalizado = Annotated[
    str,
    BeforeValidator(_normalizar_texto),
    AfterValidator(_validar_nombre_especialidad),
]

PasswordValidador = Annotated[str, AfterValidator(_validar_password_minimo_ocho)]