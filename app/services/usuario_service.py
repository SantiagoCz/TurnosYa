from app.core.security import hash_password
from app.exceptions.domain import (
    AccessDeniedError,
    NotAllowedOperationError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from app.models.enums import RolUsuario
from app.models.usuario import Usuario
from app.repositories.usuario_repository import RepositorioUsuarios


def _exigir_administrador(actor: Usuario) -> None:
    if RolUsuario(actor.rol) != RolUsuario.ADMINISTRADOR:
        raise AccessDeniedError("Solo un administrador puede realizar esta acción")


class ServicioUsuarios:
    def __init__(self, repositorio: RepositorioUsuarios):
        self.repositorio = repositorio

    # ──── CREATE ────

    def construir_usuario(self, email: str, password: str, rol: RolUsuario) -> Usuario:
        if self.repositorio.buscar_por_email(email) is not None:
            raise UserAlreadyExistsError("Ya existe un usuario con ese email")
        return Usuario(
            email=email,
            password_hash=hash_password(password),
            rol=RolUsuario(rol).value,
            activo=True,
        )

    def crear(self, actor: Usuario, email: str, password: str, rol: RolUsuario) -> Usuario:
        _exigir_administrador(actor)
        return self.repositorio.guardar(self.construir_usuario(email, password, rol))

    # ──── READ ────

    def leer(self, actor: Usuario, usuario_id: int) -> Usuario:
        _exigir_administrador(actor)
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
        _exigir_administrador(actor)
        return self.repositorio.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
            rol=RolUsuario(rol).value if rol is not None else None,
            activo=activo,
        )

    # ──── UPDATE ────

    def actualizar(
        self,
        actor: Usuario,
        usuario_id: int,
        rol: RolUsuario | None = None,
        activo: bool | None = None,
    ) -> Usuario:
        usuario = self.leer(actor, usuario_id)

        if usuario.id == actor.id:
            if activo is False:
                raise NotAllowedOperationError("No podés desactivar tu propia cuenta")
            if rol is not None and RolUsuario(rol) != RolUsuario.ADMINISTRADOR:
                raise NotAllowedOperationError("No podés quitarte el rol de administrador")

        if rol is not None:
            usuario.rol = RolUsuario(rol).value
        if activo is not None:
            usuario.activo = activo
        return self.repositorio.guardar(usuario)

    def resetear_password(self, actor: Usuario, usuario_id: int, password_nueva: str) -> Usuario:
        usuario = self.leer(actor, usuario_id)
        usuario.password_hash = hash_password(password_nueva)
        return self.repositorio.guardar(usuario)

    # ──── UPDATE / (Estado)────

    def desactivar(self, actor: Usuario, usuario_id: int) -> Usuario:
        return self.actualizar(actor, usuario_id, activo=False)

    def activar(self, actor: Usuario, usuario_id: int) -> Usuario:
        return self.actualizar(actor, usuario_id, activo=True)
