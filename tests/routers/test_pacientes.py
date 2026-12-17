from app.core.rate_limit import limiter
from app.main import app
from app.routers import pacientes as router
from app.services.paciente_service import ServicioPacientes
from app.services.usuario_service import ServicioUsuarios
from tests.services.fakes import (
    CLAVE,
    RepositorioMemoriaPacientes,
    paciente_de,
    usuario,
)


def _servicio(db, repo_usuarios, repo_pacientes):
    return lambda: ServicioPacientes(
        db, repo_pacientes, ServicioUsuarios(db, repo_usuarios)
    )


def _datos_registro(i):
    return {
        "email": f"pac{i}@x.com",
        "password": CLAVE,
        "nombre": "Juan",
        "apellido": "Gómez",
        "documento": f"3012{i:04d}",
    }


def test_registro_es_publico_y_no_devuelve_password(cliente, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)

    respuesta = cliente.post(
        "/pacientes",
        json={
            "email": "pac@x.com",
            "password": CLAVE,
            "nombre": "Juan",
            "apellido": "Gómez",
            "documento": "30123456",
        },
    )

    assert respuesta.status_code == 201
    assert CLAVE not in respuesta.text
    assert "password" not in respuesta.json()


def test_documento_invalido_devuelve_422(cliente, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)

    respuesta = cliente.post(
        "/pacientes",
        json={
            "email": "pac@x.com",
            "password": CLAVE,
            "nombre": "Juan",
            "apellido": "Gómez",
            "documento": "3012abcd",
        },
    )

    assert respuesta.status_code == 422


def test_registro_devuelve_429_al_sexto_intento(cliente, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)
    limiter.enabled = True
    limiter.reset()
    try:
        for i in range(5):
            assert cliente.post("/pacientes", json=_datos_registro(i)).status_code == 201

        respuesta = cliente.post("/pacientes", json=_datos_registro(5))

        assert respuesta.status_code == 429
    finally:
        limiter.enabled = False
        limiter.reset()


def test_paciente_no_puede_listar(cliente, paciente_autenticado, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)

    assert cliente.get("/pacientes").status_code == 403


def test_paciente_no_lee_perfil_ajeno(cliente, paciente_autenticado, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    otra = repo_usuarios.guardar(usuario("otro@x.com", "paciente"))
    ajeno = repo_pacientes.guardar(paciente_de(otra, documento="30999999"))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)

    assert cliente.get(f"/pacientes/{ajeno.id}").status_code == 404


def test_paciente_actualiza_sus_datos(cliente, paciente_autenticado, repo_usuarios, db):
    repo_pacientes = RepositorioMemoriaPacientes()
    propio = repo_pacientes.guardar(paciente_de(paciente_autenticado, documento="30111222"))
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios, repo_pacientes)

    respuesta = cliente.patch(f"/pacientes/{propio.id}", json={"telefono": "3764000000"})

    assert respuesta.status_code == 200
    assert respuesta.json()["telefono"] == "3764000000"