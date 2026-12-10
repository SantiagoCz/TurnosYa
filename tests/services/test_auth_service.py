import pytest

from app.core.security import hash_password
from app.exceptions.domain import InvalidCredentialsError, UserNotAvailableError
from app.models.usuario import Usuario
from app.services.auth_service import ServicioAuth
from tests.services.repositorio_memoria_usuarios import RepositorioMemoriaUsuarios

CLAVE = "clave12345"

@pytest.fixture
def repositorio():
    repositorio = RepositorioMemoriaUsuarios()
    repositorio.guardar(
        Usuario(
            email="a@x.com",
            password_hash=hash_password(CLAVE),
            rol="paciente",
            activo=True,
        )
    )
    repositorio.guardar(
        Usuario(
            email="inactivo@x.com",
            password_hash=hash_password(CLAVE),
            rol="paciente",
            activo=False,
        )
    )
    return repositorio


class TestLogin:
    def test_credenciales_correctas_devuelven_token(self, repositorio):
        token = ServicioAuth(repositorio).login("a@x.com", CLAVE)
        assert isinstance(token, str)

    def test_contrasena_incorrecta_se_rechaza(self, repositorio):
        with pytest.raises(InvalidCredentialsError):
            ServicioAuth(repositorio).login("a@x.com", "mal")

    def test_email_inexistente_se_rechaza(self, repositorio):
        with pytest.raises(InvalidCredentialsError):
            ServicioAuth(repositorio).login("nadie@x.com", CLAVE)

    def test_usuario_inactivo_no_puede_entrar(self, repositorio):
        with pytest.raises(UserNotAvailableError):
            ServicioAuth(repositorio).login("inactivo@x.com", CLAVE)