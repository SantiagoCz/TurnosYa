
from app.main import app
from app.routers import horarios as router
from app.services.horario_service import ServicioHorarios
from tests.services.fakes import (
    RepositorioMemoriaHorarios,
    RepositorioMemoriaProfesionales,
    profesional_de,
    usuario,
)


def _servicio(db, repo_horarios, repo_profesionales):
    return lambda: ServicioHorarios(db, repo_horarios, repo_profesionales)


def _profesional(repo_usuarios, repo_prof, esp_id=1):
    cuenta = repo_usuarios.guardar(usuario("pro@x.com", "profesional"))
    return repo_prof.guardar(profesional_de(cuenta, esp_id))


def _franja(dia=0, desde="09:00", hasta="12:00"):
    return {"dia_semana": dia, "hora_desde": desde, "hora_hasta": hasta}


def test_admin_agrega_horario_201(cliente, admin, repo_usuarios, db):
    repo_h = RepositorioMemoriaHorarios()
    repo_prof = RepositorioMemoriaProfesionales()
    prof = _profesional(repo_usuarios, repo_prof)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_h, repo_prof)

    respuesta = cliente.post(f"/profesionales/{prof.id}/horarios", json=_franja())

    assert respuesta.status_code == 201
    assert respuesta.json()["dia_semana"] == 0


def test_franja_superpuesta_devuelve_409(cliente, admin, repo_usuarios, db):
    repo_h = RepositorioMemoriaHorarios()
    repo_prof = RepositorioMemoriaProfesionales()
    prof = _profesional(repo_usuarios, repo_prof)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_h, repo_prof)
    cliente.post(f"/profesionales/{prof.id}/horarios", json=_franja())

    respuesta = cliente.post(
        f"/profesionales/{prof.id}/horarios", json=_franja(desde="11:00", hasta="13:00")
    )

    assert respuesta.status_code == 409


def test_hora_desde_mayor_que_hasta_devuelve_422(cliente, admin, repo_usuarios, db):
    repo_h = RepositorioMemoriaHorarios()
    repo_prof = RepositorioMemoriaProfesionales()
    prof = _profesional(repo_usuarios, repo_prof)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_h, repo_prof)

    respuesta = cliente.post(
        f"/profesionales/{prof.id}/horarios", json=_franja(desde="12:00", hasta="09:00")
    )

    assert respuesta.status_code == 422


def test_paciente_no_puede_agregar_horario(cliente, paciente_autenticado, repo_usuarios, db):
    repo_h = RepositorioMemoriaHorarios()
    repo_prof = RepositorioMemoriaProfesionales()
    prof = _profesional(repo_usuarios, repo_prof)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_h, repo_prof)

    respuesta = cliente.post(f"/profesionales/{prof.id}/horarios", json=_franja())

    assert respuesta.status_code == 403


def test_eliminar_horario_responde_204(cliente, admin, repo_usuarios, db):
    repo_h = RepositorioMemoriaHorarios()
    repo_prof = RepositorioMemoriaProfesionales()
    prof = _profesional(repo_usuarios, repo_prof)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_h, repo_prof)
    horario_id = cliente.post(f"/profesionales/{prof.id}/horarios", json=_franja()).json()["id"]

    respuesta = cliente.delete(f"/horarios/{horario_id}")

    assert respuesta.status_code == 204