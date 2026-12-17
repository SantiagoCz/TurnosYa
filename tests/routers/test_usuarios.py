from app.main import app
from app.routers import usuarios as router
from app.services.usuario_service import ServicioUsuarios
from tests.services.fakes import CLAVE


def _servicio(db, repo):
    return lambda: ServicioUsuarios(db, repo)


def test_crear_administrador_responde_201_sin_password_hash(cliente, admin, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)

    respuesta = cliente.post("/usuarios", json={"email": "nuevo@x.com", "password": CLAVE})

    assert respuesta.status_code == 201
    cuerpo = respuesta.json()
    assert set(cuerpo) == {"id", "email", "rol", "activo"}
    assert CLAVE not in respuesta.text


def test_paciente_no_puede_crear_administrador(cliente, paciente_autenticado, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)

    respuesta = cliente.post("/usuarios", json={"email": "x@x.com", "password": CLAVE})

    assert respuesta.status_code == 403


def test_email_repetido_devuelve_409(cliente, admin, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)
    cliente.post("/usuarios", json={"email": "nuevo@x.com", "password": CLAVE})

    respuesta = cliente.post("/usuarios", json={"email": "nuevo@x.com", "password": CLAVE})

    assert respuesta.status_code == 409


def test_listar_solo_admin(cliente, admin, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)

    respuesta = cliente.get("/usuarios")

    assert respuesta.status_code == 200
    assert isinstance(respuesta.json(), list)


def test_listar_paciente_responde_403(cliente, paciente_autenticado, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)

    assert cliente.get("/usuarios").status_code == 403


def test_cambiar_password_propia_responde_200(cliente, paciente_autenticado, repo_usuarios, db):
    app.dependency_overrides[router.get_servicio] = _servicio(db, repo_usuarios)

    respuesta = cliente.patch(
        "/usuarios/me/password",
        json={"password_actual": CLAVE, "password_nueva": "nueva12345"},
    )

    assert respuesta.status_code == 200