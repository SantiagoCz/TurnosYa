"""Excepciones de dominio de TurnosYa con su código HTTP asociado."""


class DomainError(Exception):
    """Base de todas las excepciones de negocio."""

    status_code: int = 400

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


# ── Excepciones de negocio (turnos) ──

class AccessDeniedError(DomainError):
    """El usuario autenticado no tiene permisos para realizar esta acción."""

    status_code = 403


class TurnoNoEncontradoError(DomainError):
    """El turno solicitado no existe o no pertenece al usuario."""

    status_code = 404


class ProfesionalNoEncontradoError(DomainError):
    """El profesional indicado no existe."""

    status_code = 404


class PacienteNoEncontradoError(DomainError):
    """El paciente indicado no existe."""

    status_code = 404


class RecursoInactivoError(DomainError):
    """Profesional, especialidad o usuario inactivo para operar turnos."""

    status_code = 409


class TurnoEnElPasadoError(DomainError):
    """No se permite reservar turnos en una fecha/hora pasada."""

    status_code = 409


class TurnoFueraDeHorarioError(DomainError):
    """La fecha/hora no encaja dentro de un horario de atención del profesional."""

    status_code = 409


class HorarioNoDisponibleError(DomainError):
    """Ya existe un turno activo para ese profesional en el mismo horario."""

    status_code = 409


class EstadoTurnoInvalidoError(DomainError):
    """Transición de estado no permitida para el turno."""

    status_code = 409


class PacienteRequeridoError(DomainError):
    """El administrador debe indicar el paciente_id al reservar un turno."""

    status_code = 422

# ── Excepciones de negocio (profesionales - pacientes) ──

class EspecialidadNoEncontradaError(DomainError):
    """La especialidad indicada no existe o está inactiva."""

    status_code = 404


class EspecialidadDuplicadaError(DomainError):
    """Ya existe una especialidad con ese nombre."""

    status_code = 409


class EspecialidadEnUsoError(DomainError):
    """La especialidad no puede desactivarse porque tiene profesionales activos."""

    status_code = 409


class HorarioNoEncontradoError(DomainError):
    """El horario de atención indicado no existe."""

    status_code = 404


class HorarioSuperpuestoError(DomainError):
    """La franja se superpone con un horario de atención existente del profesional."""

    status_code = 409

# ── Excepciones de autenticación ──

class InvalidCredentialsError(DomainError):
    """Email o contraseña incorrectos."""

    status_code = 401


class InvalidTokenError(DomainError):
    """Token ausente, inválido o vencido."""

    status_code = 401


class UserNotAvailableError(DomainError):
    """El usuario está inactivo o no existe."""

    status_code = 401


class UserNotFoundError(DomainError):
    """El usuario indicado no existe."""

    status_code = 404


class UserAlreadyExistsError(DomainError):
    """Ya existe un usuario con ese email."""

    status_code = 409

class NotAllowedOperationError(DomainError):
    """Acción que el sistema no permite sobre una cuenta."""

    status_code = 409