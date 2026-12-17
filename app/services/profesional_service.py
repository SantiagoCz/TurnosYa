from sqlalchemy.orm import Session

from app.exceptions.domain import (
    AccessDeniedError,
    EspecialidadNoEncontradaError,
    ProfesionalNoEncontradoError,
)
from app.models.enums import RolUsuario
from app.models.especialidad import Especialidad
from app.models.profesional import Profesional
from app.models.usuario import Usuario
from app.repositories.especialidad_repository import RepositorioEspecialidades
from app.repositories.profesional_repository import RepositorioProfesionales
from app.schemas.profesional import (
    ProfesionalActualizar,
    ProfesionalActualizarPropio,
    ProfesionalCrear,
)
from app.services.permisos import exigir_administrador, exigir_roles
from app.services.usuario_service import ServicioUsuarios


class ServicioProfesionales:
    def __init__(
        self,
        db: Session,
        repo_profesionales: RepositorioProfesionales,
        repo_especialidades: RepositorioEspecialidades,
        servicio_usuarios: ServicioUsuarios,
    ):
        self.db = db
        self.repo_profesionales = repo_profesionales
        self.repo_especialidades = repo_especialidades
        self.servicio_usuarios = servicio_usuarios


    # ──── CREATE ────

    def crear(self, actor: Usuario, datos: ProfesionalCrear) -> Profesional:
        exigir_administrador(actor)
        self._exigir_especialidad_activa(datos.especialidad_id)

        usuario = self.servicio_usuarios.crear_usuario_con_rol(
            datos.email, datos.password, RolUsuario.PROFESIONAL
        )
        profesional = self.repo_profesionales.guardar(
            Profesional(
                usuario_id=usuario.id,
                especialidad_id=datos.especialidad_id,
                nombre=datos.nombre,
                apellido=datos.apellido,
                matricula=datos.matricula,
                duracion_turno_minutos=datos.duracion_turno_minutos,
                activo=True,
            )
        )
        self.db.commit()
        return profesional

    # ──── READ ────

    def listar(
        self,
        actor: Usuario,
        pagina: int = 1,
        tamano: int = 20,
        solo_activos: bool = True,
    ) -> list[Profesional]:
        exigir_administrador(actor)
        return self.repo_profesionales.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
            activo=True if solo_activos else None,
        )

    def listar_disponibles(
        self, actor: Usuario, pagina: int = 1, tamano: int = 20
    ) -> list[Profesional]:
        exigir_roles(actor, RolUsuario.ADMINISTRADOR, RolUsuario.PACIENTE)
        return self.repo_profesionales.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
            activo=True,
        )

    def leer(self, actor: Usuario, profesional_id: int) -> Profesional:
        exigir_roles(
            actor,
            RolUsuario.ADMINISTRADOR,
            RolUsuario.PACIENTE,
            RolUsuario.PROFESIONAL,
        )
        profesional = self.repo_profesionales.buscar_por_id(profesional_id)
        if profesional is None:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

        if actor.rol == RolUsuario.PROFESIONAL.value:
            if profesional.usuario_id != actor.id:
                raise AccessDeniedError(
                    "No tenés permiso para ver el perfil de otro profesional"
                )
            return profesional

        if actor.rol == RolUsuario.PACIENTE.value and not profesional.activo:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

        return profesional

    # ──── UPDATE ────

    def actualizar(
        self, actor: Usuario, profesional_id: int, datos: ProfesionalActualizar
    ) -> Profesional:
        exigir_administrador(actor)
        profesional = self.repo_profesionales.buscar_por_id(profesional_id)
        if profesional is None:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

        cambios = datos.model_dump(exclude_unset=True)
        if "especialidad_id" in cambios:
            self._exigir_especialidad_activa(cambios["especialidad_id"])

        for campo, valor in cambios.items():
            setattr(profesional, campo, valor)
        self.repo_profesionales.guardar(profesional)
        self.db.commit()
        return profesional

    def actualizar_propio(
        self, actor: Usuario, profesional_id: int, datos: ProfesionalActualizarPropio
    ) -> Profesional:
        exigir_roles(actor, RolUsuario.PROFESIONAL)
        profesional = self.repo_profesionales.buscar_por_id(profesional_id)
        if profesional is None or profesional.usuario_id != actor.id:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

        for campo, valor in datos.model_dump(exclude_unset=True).items():
            setattr(profesional, campo, valor)
        self.repo_profesionales.guardar(profesional)
        self.db.commit()
        return profesional

    # ──── ESTADO ────

    def _cambiar_estado(
        self, actor: Usuario, profesional_id: int, activo: bool
    ) -> Profesional:
        exigir_administrador(actor)
        profesional = self.repo_profesionales.buscar_por_id(profesional_id)
        if profesional is None:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

        profesional.activo = activo
        profesional.usuario.activo = activo
        self.repo_profesionales.guardar(profesional)
        self.db.commit()
        return profesional

    def desactivar(self, actor: Usuario, profesional_id: int) -> Profesional:
        return self._cambiar_estado(actor, profesional_id, activo=False)

    def activar(self, actor: Usuario, profesional_id: int) -> Profesional:
        return self._cambiar_estado(actor, profesional_id, activo=True)

    # ──── AUX ────

    def _exigir_especialidad_activa(self, especialidad_id: int) -> Especialidad:
        especialidad = self.repo_especialidades.buscar_por_id(especialidad_id)
        if especialidad is None or not especialidad.activo:
            raise EspecialidadNoEncontradaError("Especialidad no encontrada")
        return especialidad