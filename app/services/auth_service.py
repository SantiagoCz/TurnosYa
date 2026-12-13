from app.core.security import create_access_token, verify_password
from app.exceptions.domain import InvalidCredentialsError, UserNotAvailableError
from app.repositories.usuario_repository import RepositorioUsuarios


class ServicioAuth:
    def __init__(self, repositorio: RepositorioUsuarios):
        self.repositorio = repositorio

    def login(self, email: str, password: str) -> str:
        usuario = self.repositorio.buscar_por_email(email)
        if usuario is None or not verify_password(password, usuario.password_hash):
            raise InvalidCredentialsError("Email o contraseña incorrectos")
        if not usuario.activo:
            raise UserNotAvailableError("El usuario está inactivo")
        return create_access_token(usuario.id)