class DomainError(Exception):
    """Base de todas las excepciones de negocio.

    El código HTTP vive en la propia excepción
    para que la traducción a HTTP quede junto al significado del error
    """
    status_code: int = 400

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class InvalidCredentialsError(DomainError):
    status_code = 401


class InvalidTokenError(DomainError):
    status_code = 401


class UserNotAvailableError(DomainError):
    status_code = 401


class UserNotFoundError(DomainError):
    status_code = 404


class UserAlreadyExistsError(DomainError):
    status_code = 409


class AccessDeniedError(DomainError):
    status_code = 403


class InvalidPasswordError(DomainError):
    status_code = 400


class UserConflictError(DomainError):
    status_code = 409
