import pytest

from app.models.especialidad import Especialidad
from app.services.usuario_service import ServicioUsuarios
from tests.services.fakes import (
    FakeSession,
    RepositorioMemoriaEspecialidades,
    RepositorioMemoriaHorarios,
    RepositorioMemoriaPacientes,
    RepositorioMemoriaProfesionales,
    profesional_de,
    usuario,
)
from tests.services.repositorio_memoria_usuarios import RepositorioMemoriaUsuarios


@pytest.fixture
def db():
    return FakeSession()


@pytest.fixture
def repo_usuarios():
    return RepositorioMemoriaUsuarios()


@pytest.fixture
def repo_profesionales():
    return RepositorioMemoriaProfesionales()


@pytest.fixture
def repo_especialidades():
    return RepositorioMemoriaEspecialidades()


@pytest.fixture
def repo_horarios():
    return RepositorioMemoriaHorarios()


@pytest.fixture
def repo_pacientes():
    return RepositorioMemoriaPacientes()


@pytest.fixture
def servicio_usuarios(db, repo_usuarios):
    return ServicioUsuarios(db, repo_usuarios)


@pytest.fixture
def administrador(repo_usuarios):
    return repo_usuarios.guardar(usuario("admin@x.com", "administrador"))


@pytest.fixture
def especialidad_activa(repo_especialidades):
    return repo_especialidades.guardar(Especialidad(nombre="Odontología", activo=True))


@pytest.fixture
def profesional_activo(repo_usuarios, repo_profesionales, especialidad_activa):
    cuenta = repo_usuarios.guardar(usuario("prof.activo@x.com", "profesional"))
    return repo_profesionales.guardar(profesional_de(cuenta, especialidad_activa.id))