# app/services/permisos.py
from app.exceptions.domain import AccessDeniedError
from app.models.enums import RolUsuario
from app.models.usuario import Usuario


def exigir_roles(actor: Usuario, *roles: RolUsuario) -> None:
    if RolUsuario(actor.rol) not in roles:
        raise AccessDeniedError("No tenés permisos para realizar esta acción")


def exigir_administrador(actor: Usuario) -> None:
    exigir_roles(actor, RolUsuario.ADMINISTRADOR)


def exigir_profesional(actor: Usuario) -> None:
    exigir_roles(actor, RolUsuario.PROFESIONAL)


def exigir_paciente(actor: Usuario) -> None:
    exigir_roles(actor, RolUsuario.PACIENTE)