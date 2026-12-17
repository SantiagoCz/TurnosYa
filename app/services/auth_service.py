from app.core.security import create_access_token, hash_password, verify_password
from app.exceptions.domain import InvalidCredentialsError, UserNotAvailableError
from app.repositories.usuario_repository import RepositorioUsuarios

_HASH_FICTICIO = hash_password("clave-que-nunca-coincide")


class ServicioAuth:
    def __init__(self, repositorio: RepositorioUsuarios):
        self.repositorio = repositorio

    def login(self, email: str, password: str) -> str:
        usuario = self.repositorio.buscar_por_email(email)
        # Siempre se ejecuta bcrypt, exista o no el usuario.
        hash_a_comparar = usuario.password_hash if usuario else _HASH_FICTICIO
        clave_ok = verify_password(password, hash_a_comparar)

        if usuario is None or not clave_ok:
            raise InvalidCredentialsError("Email o contraseña incorrectos")
        if not usuario.activo:
            raise UserNotAvailableError("El usuario está inactivo")
        return create_access_token(usuario.id)