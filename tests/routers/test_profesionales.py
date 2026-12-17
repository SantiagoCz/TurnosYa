
from app.main import app
from app.models.especialidad import Especialidad
from app.routers import profesionales as router
from app.services.profesional_service import ServicioProfesionales
from app.services.usuario_service import ServicioUsuarios
from tests.services.fakes import (
    CLAVE,
    RepositorioMemoriaEspecialidades,
    RepositorioMemoriaProfesionales,
    profesional_de,
    usuario,
)


def _servicio(db, repo_usuarios, repo_prof, repo_esp):
    return lambda: ServicioProfesionales(
        db, repo_prof, repo_esp, ServicioUsuarios(db, repo_usuarios)
    )


def _esp(repo_esp):
    return repo_esp.guardar(Especialidad(nombre="Odontología", activo=True))


def test_admin_crea_profesional_sin_devolver_password(cliente, admin, repo_usuarios, db):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_prof, repo_esp)

    respuesta = cliente.post(
        "/profesionales",
        json={
            "email": "pro@x.com",
            "password": CLAVE,
            "nombre": "Ana",
            "apellido": "Pérez",
            "matricula": "MP-1",
            "especialidad_id": esp.id,
        },
    )

    assert respuesta.status_code == 201
    assert CLAVE not in respuesta.text
    assert "password" not in respuesta.json()


def test_paciente_no_puede_crear_profesional(cliente, paciente_autenticado, repo_usuarios, db):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_prof, repo_esp)

    respuesta = cliente.post(
        "/profesionales",
        json={
            "email": "pro@x.com",
            "password": CLAVE,
            "nombre": "Ana",
            "apellido": "Pérez",
            "matricula": "MP-1",
            "especialidad_id": esp.id,
        },
    )

    assert respuesta.status_code == 403


def test_paciente_ve_disponibles_solo_activos(cliente, paciente_autenticado, repo_usuarios, db):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    cuenta = repo_usuarios.guardar(usuario("pro@x.com", "profesional"))
    repo_prof.guardar(profesional_de(cuenta, esp.id))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_prof, repo_esp)

    respuesta = cliente.get("/profesionales/disponibles")

    assert respuesta.status_code == 200
    assert len(respuesta.json()) == 1


def test_disponibles_no_se_confunde_con_id(cliente, paciente_autenticado, repo_usuarios, db):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_prof, repo_esp)

    assert cliente.get("/profesionales/disponibles").status_code == 200


def test_profesional_no_puede_editar_perfil_ajeno(cliente, profesional_autenticado, repo_usuarios, db):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    otra = repo_usuarios.guardar(usuario("otro@x.com", "profesional"))
    ajeno = repo_prof.guardar(profesional_de(otra, esp.id))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_prof, repo_esp)

    respuesta = cliente.patch(
        f"/profesionales/{ajeno.id}/perfil", json={"apellido": "Hack"}
    )

    assert respuesta.status_code == 404


def test_profesional_puede_ver_su_propio_perfil(
    cliente, profesional_autenticado, repo_usuarios, db
):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    propio = repo_prof.guardar(
        profesional_de(profesional_autenticado, esp.id)
    )
    app.dependency_overrides[router.get_servicio] = _servicio(
        db, repo_usuarios, repo_prof, repo_esp
    )

    respuesta = cliente.get(f"/profesionales/{propio.id}")

    assert respuesta.status_code == 200
    assert respuesta.json()["id"] == propio.id


def test_profesional_no_puede_ver_perfil_ajeno(
    cliente, profesional_autenticado, repo_usuarios, db
):
    repo_prof = RepositorioMemoriaProfesionales()
    repo_esp = RepositorioMemoriaEspecialidades()
    esp = _esp(repo_esp)
    otra = repo_usuarios.guardar(usuario("otro@x.com", "profesional"))
    ajeno = repo_prof.guardar(profesional_de(otra, esp.id))
    app.dependency_overrides[router.get_servicio] = _servicio(
        db, repo_usuarios, repo_prof, repo_esp
    )

    respuesta = cliente.get(f"/profesionales/{ajeno.id}")

    assert respuesta.status_code == 403