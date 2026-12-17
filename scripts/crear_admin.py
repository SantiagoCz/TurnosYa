import getpass
import logging

from pydantic import TypeAdapter, ValidationError

from app.core.security import hash_password
from app.database import SessionLocal
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.usuario_repository import RepositorioUsuariosDB
from app.schemas.common import EmailNormalizado

_email_adapter = TypeAdapter(EmailNormalizado)

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)

MAX_INTENTOS = 3
MIN_BYTES = 8
MAX_BYTES = 72


def _pedir_email() -> str:
    for intento in range(1, MAX_INTENTOS + 1):
        raw = input("Email: ")
        try:
            return _email_adapter.validate_python(raw)
        except ValidationError as exc:
            primer_error = exc.errors()[0]["msg"].removeprefix("Value error, ")
            restantes = MAX_INTENTOS - intento
            if restantes > 0:
                print(f"Email inválido ({primer_error}). Intentos restantes: {restantes}.")
            else:
                raise SystemExit(f"Email inválido ({primer_error}). Se agotaron los {MAX_INTENTOS} intentos.") from exc
    raise SystemExit("No se pudo validar el email.")


def _pedir_password() -> str:
    print(f"La contraseña debe tener entre {MIN_BYTES} y {MAX_BYTES} bytes (no caracteres; se admiten tildes o emojis).")

    password = ""
    for intento in range(1, MAX_INTENTOS + 1):
        password = getpass.getpass("Contraseña (no se muestra): ")
        largo_bytes = len(password.encode("utf-8"))
        if MIN_BYTES <= largo_bytes <= MAX_BYTES:
            break
        restantes = MAX_INTENTOS - intento
        if restantes > 0:
            print(f"Tamaño inválido ({largo_bytes} bytes), probá de nuevo. Intentos restantes: {restantes}.")
        else:
            raise SystemExit(f"Tamaño inválido ({largo_bytes} bytes). Se agotaron los {MAX_INTENTOS} intentos.")

    for intento in range(1, MAX_INTENTOS + 1):
        repetida = getpass.getpass("Repetí la contraseña: ")
        if repetida == password:
            return password
        restantes = MAX_INTENTOS - intento
        if restantes > 0:
            print(f"No coinciden, probá de nuevo. Intentos restantes: {restantes}.")
        else:
            raise SystemExit(f"Las contraseñas no coinciden. Se agotaron los {MAX_INTENTOS} intentos.")

    raise SystemExit("No se pudo validar la contraseña.")


def main() -> None:
    print("Alta inicial del administrador\n")

    db = SessionLocal()
    try:
        repositorio = RepositorioUsuariosDB(db)

        if repositorio.existe_administrador():
            raise SystemExit("Ya existe un administrador. No se creó nada.")

        email = _pedir_email()
        if repositorio.buscar_por_email(email) is not None:
            raise SystemExit(f"Ya existe un usuario con email {email}. No se creó nada.")

        password = _pedir_password()

        repositorio.guardar(
            Usuario(
                email=email,
                password_hash=hash_password(password),
                rol=RolUsuario.ADMINISTRADOR.value,
                activo=True,
            )
        )
        db.commit()
        logger.info("Administrador creado: %s", email)
    finally:
        db.close()


if __name__ == "__main__":
    main()