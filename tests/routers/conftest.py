import pytest
from fastapi.testclient import TestClient

from app.core.rate_limit import limiter
from app.database import get_db
from app.dependencies import get_current_user
from app.main import app
from tests.services.fakes import FakeSession, usuario
from tests.services.repositorio_memoria_usuarios import RepositorioMemoriaUsuarios


@pytest.fixture
def cliente():
    with TestClient(app) as c:
        yield c


@pytest.fixture(autouse=True)
def _limpiar_entorno():
    limiter.reset()
    yield
    limiter.reset()
    app.dependency_overrides.clear()


@pytest.fixture
def db():
    return FakeSession()


@pytest.fixture(autouse=True)
def _db_falsa_para_servicios(db):
    app.dependency_overrides[get_db] = lambda: db


@pytest.fixture
def repo_usuarios():
    return RepositorioMemoriaUsuarios()


@pytest.fixture
def admin(repo_usuarios):
    cuenta = repo_usuarios.guardar(usuario("admin@x.com", "administrador"))
    app.dependency_overrides[get_current_user] = lambda: cuenta
    return cuenta


@pytest.fixture
def paciente_autenticado(repo_usuarios):
    cuenta = repo_usuarios.guardar(usuario("pac@x.com", "paciente"))
    app.dependency_overrides[get_current_user] = lambda: cuenta
    return cuenta


@pytest.fixture
def profesional_autenticado(repo_usuarios):
    cuenta = repo_usuarios.guardar(usuario("prof@x.com", "profesional"))
    app.dependency_overrides[get_current_user] = lambda: cuenta
    return cuenta