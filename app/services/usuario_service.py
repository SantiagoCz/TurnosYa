from sqlalchemy.orm import Session

from app.core.security import hash_password, verify_password
from app.exceptions.domain import (
    InvalidCredentialsError,
    NotAllowedOperationError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.usuario_repository import RepositorioUsuarios
from app.services.permisos import exigir_administrador


class ServicioUsuarios:
    def __init__(self, db: Session, repositorio: RepositorioUsuarios):
        self.db = db
        self.repositorio = repositorio

    # ──── CREATE ────

    def construir_usuario(self, email: str, password: str, rol: RolUsuario) -> Usuario:
        if self.repositorio.buscar_por_email(email) is not None:
            raise UserAlreadyExistsError("Ya existe un usuario con ese email")
        return Usuario(
            email=email,
            password_hash=hash_password(password),
            rol=rol.value,
            activo=True,
        )

    def crear_usuario_con_rol(
            self, email: str, password: str, rol: RolUsuario
    ) -> Usuario:
        usuario = self.construir_usuario(email, password, rol)
        self.repositorio.guardar(usuario)  # flush
        return usuario

    def crear_administrador(self, actor: Usuario, email: str, password: str) -> Usuario:
        exigir_administrador(actor)
        usuario = self.repositorio.guardar(
            self.construir_usuario(email, password, RolUsuario.ADMINISTRADOR)
        )
        self.db.commit()
        return usuario

    # ──── READ ────

    def leer(self, actor: Usuario, usuario_id: int) -> Usuario:
        exigir_administrador(actor)
        usuario = self.repositorio.buscar_por_id(usuario_id)
        if usuario is None:
            raise UserNotFoundError("Usuario no encontrado")
        return usuario

    def listar(
        self,
        actor: Usuario,
        pagina: int = 1,
        tamano: int = 20,
        rol: RolUsuario | None = None,
        activo: bool | None = None,
    ) -> list[Usuario]:
        exigir_administrador(actor)
        return self.repositorio.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
            rol=RolUsuario(rol).value if rol is not None else None,
            activo=activo,
        )

    # ──── UPDATE (contraseña) ────

    def cambiar_password_propia(
        self, actor: Usuario, password_actual: str, password_nueva: str
    ) -> Usuario:
        if not verify_password(password_actual, actor.password_hash):
            raise InvalidCredentialsError("La contraseña actual no es correcta")
        actor.password_hash = hash_password(password_nueva)
        self.repositorio.guardar(actor)
        self.db.commit()
        return actor

    # ──── ESTADO ────

    def _cambiar_estado(self, actor: Usuario, usuario_id: int, activo: bool) -> Usuario:
        usuario = self.leer(actor, usuario_id)
        if usuario.id == actor.id and not activo:
            raise NotAllowedOperationError("No podés desactivar tu propia cuenta")
        usuario.activo = activo
        self.repositorio.guardar(usuario)
        self.db.commit()
        return usuario

    def desactivar(self, actor: Usuario, usuario_id: int) -> Usuario:
        return self._cambiar_estado(actor, usuario_id, activo=False)

    def activar(self, actor: Usuario, usuario_id: int) -> Usuario:
        return self._cambiar_estado(actor, usuario_id, activo=True)