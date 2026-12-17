from sqlalchemy.orm import Session

from app.exceptions.domain import PacienteNoEncontradoError
from app.models.enums import RolUsuario
from app.models.paciente import Paciente
from app.models.usuario import Usuario
from app.repositories.paciente_repository import RepositorioPacientes
from app.schemas.paciente import PacienteActualizar, PacienteCrear
from app.services.permisos import exigir_administrador, exigir_roles
from app.services.usuario_service import ServicioUsuarios


class ServicioPacientes:
    def __init__(
        self,
        db: Session,
        repo_pacientes: RepositorioPacientes,
        servicio_usuarios: ServicioUsuarios,
    ):
        self.db = db
        self.repo_pacientes = repo_pacientes
        self.servicio_usuarios = servicio_usuarios


    # ──── CREATE ────

    def registrar(self, datos: PacienteCrear) -> Paciente:
        usuario = self.servicio_usuarios.crear_usuario_con_rol(
            datos.email, datos.password, RolUsuario.PACIENTE
        )
        paciente = self.repo_pacientes.guardar(
            Paciente(
                usuario_id=usuario.id,
                nombre=datos.nombre,
                apellido=datos.apellido,
                documento=datos.documento,
                telefono=datos.telefono,
            )
        )
        self.db.commit()
        return paciente

    # ──── READ ────

    def listar(
        self, actor: Usuario, pagina: int = 1, tamano: int = 20
    ) -> list[Paciente]:
        exigir_administrador(actor)
        return self.repo_pacientes.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
        )

    def leer(self, actor: Usuario, paciente_id: int) -> Paciente:
        exigir_roles(actor, RolUsuario.ADMINISTRADOR, RolUsuario.PACIENTE)
        paciente = self.repo_pacientes.buscar_por_id(paciente_id)
        if paciente is None:
            raise PacienteNoEncontradoError("Paciente no encontrado")
        if actor.rol == RolUsuario.PACIENTE.value and paciente.usuario_id != actor.id:
            raise PacienteNoEncontradoError("Paciente no encontrado")
        return paciente

    # ──── UPDATE ────

    def actualizar_propio(
        self, actor: Usuario, paciente_id: int, datos: PacienteActualizar
    ) -> Paciente:
        exigir_roles(actor, RolUsuario.PACIENTE)
        paciente = self.repo_pacientes.buscar_por_id(paciente_id)
        if paciente is None or paciente.usuario_id != actor.id:
            raise PacienteNoEncontradoError("Paciente no encontrado")

        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(paciente, campo, valor)
        self.repo_pacientes.guardar(paciente)
        self.db.commit()
        return paciente

    # ──── ESTADO ────

    def _cambiar_estado(
        self, actor: Usuario, paciente_id: int, activo: bool
    ) -> Paciente:
        exigir_administrador(actor)
        paciente = self.repo_pacientes.buscar_por_id(paciente_id)
        if paciente is None:
            raise PacienteNoEncontradoError("Paciente no encontrado")

        paciente.usuario.activo = activo
        self.repo_pacientes.guardar(paciente)
        self.db.commit()
        return paciente

    def desactivar(self, actor: Usuario, paciente_id: int) -> Paciente:
        return self._cambiar_estado(actor, paciente_id, activo=False)

    def activar(self, actor: Usuario, paciente_id: int) -> Paciente:
        return self._cambiar_estado(actor, paciente_id, activo=True)