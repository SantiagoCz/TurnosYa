from app.main import app
from app.models.especialidad import Especialidad
from app.routers import especialidades as router
from app.services.especialidad_service import ServicioEspecialidades
from tests.services.fakes import (
    RepositorioMemoriaEspecialidades,
    RepositorioMemoriaProfesionales,
    profesional_de,
    usuario,
)


def _repos():
    return RepositorioMemoriaEspecialidades(), RepositorioMemoriaProfesionales()


def _servicio(db, repo_esp, repo_prof):
    return lambda: ServicioEspecialidades(db, repo_esp, repo_prof)


def test_crear_especialidad_responde_201(cliente, admin, db):
    repo_esp, repo_prof = _repos()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_esp, repo_prof)

    respuesta = cliente.post("/especialidades", json={"nombre": "Pediatría"})

    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "Pediatría"
    assert respuesta.json()["activo"] is True


def test_nombre_repetido_devuelve_409(cliente, admin, db):
    repo_esp, repo_prof = _repos()
    repo_esp.guardar(Especialidad(nombre="Odontología", activo=True))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_esp, repo_prof)

    respuesta = cliente.post("/especialidades", json={"nombre": "odontología"})

    assert respuesta.status_code == 409


def test_desactivar_con_profesionales_activos_devuelve_409(cliente, admin, db, repo_usuarios):
    repo_esp, repo_prof = _repos()
    esp = repo_esp.guardar(Especialidad(nombre="Odontología", activo=True))
    cuenta = repo_usuarios.guardar(usuario("prof@x.com", "profesional"))
    repo_prof.guardar(profesional_de(cuenta, esp.id))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_esp, repo_prof)

    respuesta = cliente.patch(f"/especialidades/{esp.id}/desactivar")

    assert respuesta.status_code == 409


def test_paciente_no_puede_listar_especialidades(cliente, paciente_autenticado, db):
    repo_esp, repo_prof = _repos()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_esp, repo_prof)

    assert cliente.get("/especialidades").status_code == 403


def test_especialidad_inexistente_devuelve_404(cliente, admin, db):
    repo_esp, repo_prof = _repos()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_esp, repo_prof)

    assert cliente.get("/especialidades/999").status_code == 404