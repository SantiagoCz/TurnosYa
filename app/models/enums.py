"""Enumeraciones de dominio para roles y estados de turno."""

from enum import StrEnum


class RolUsuario(StrEnum):
    """Roles definidos en la Sección 2.1 del SRS."""

    ADMINISTRADOR = "administrador"
    PROFESIONAL = "profesional"
    PACIENTE = "paciente"


class EstadoTurno(StrEnum):
    """Estados posibles de un turno según la Sección 2.2 del SRS."""

    RESERVADO = "reservado"
    CANCELADO = "cancelado"
    ATENDIDO = "atendido"
    AUSENTE = "ausente"
