from typing import Protocol

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RolUsuario
from app.models.usuario import Usuario


class RepositorioUsuarios(Protocol):
    def buscar_por_id(self, usuario_id: int) -> Usuario | None: ...
    def buscar_por_email(self, email: str) -> Usuario | None: ...
    def listar(
        self,
        desde: int,
        cantidad: int,
        rol: str | None = None,
        activo: bool | None = None,
    ) -> list[Usuario]: ...
    def guardar(self, usuario: Usuario) -> Usuario: ...


class RepositorioUsuariosDB:
    def __init__(self, db: Session):
        self.db = db

    def buscar_por_id(self, usuario_id: int) -> Usuario | None:
        return self.db.get(Usuario, usuario_id)

    def buscar_por_email(self, email: str) -> Usuario | None:
        return self.db.scalar(select(Usuario).where(Usuario.email == email))

    def listar(
        self,
        desde: int,
        cantidad: int,
        rol: str | None = None,
        activo: bool | None = None,
    ) -> list[Usuario]:
        consulta = select(Usuario)
        if rol is not None:
            consulta = consulta.where(Usuario.rol == rol)
        if activo is not None:
            consulta = consulta.where(Usuario.activo == activo)
        consulta = consulta.order_by(Usuario.id).offset(desde).limit(cantidad)
        return list(self.db.scalars(consulta))

    def guardar(self, usuario: Usuario) -> Usuario:
        self.db.add(usuario)
        # flush, no commit: el commit lo hace quien orquesta la operación
        self.db.flush()
        return usuario

    def existe_administrador(self) -> bool:
        consulta = (
            select(Usuario.id)
            .where(Usuario.rol == RolUsuario.ADMINISTRADOR.value)
            .limit(1)
        )
        return self.db.scalar(consulta) is not None