from sqlalchemy.orm import Session

from app.exceptions.domain import (
    HorarioNoEncontradoError,
    HorarioSuperpuestoError,
    ProfesionalNoEncontradoError,
    RecursoInactivoError,
)
from app.models.horario_atencion import HorarioAtencion
from app.models.usuario import Usuario
from app.repositories.horario_repository import RepositorioHorarios
from app.repositories.profesional_repository import RepositorioProfesionales
from app.schemas.horario_atencion import HorarioAtencionCrear
from app.services.permisos import exigir_administrador


class ServicioHorarios:
    def __init__(
        self,
        db: Session,
        repo_horarios: RepositorioHorarios,
        repo_profesionales: RepositorioProfesionales,
    ):
        self.db = db
        self.repo_horarios = repo_horarios
        self.repo_profesionales = repo_profesionales


    # ──── CREATE ────

    def agregar(
        self, actor: Usuario, profesional_id: int, datos: HorarioAtencionCrear
    ) -> HorarioAtencion:
        exigir_administrador(actor)
        self._exigir_profesional_activo(profesional_id)
        for h in self.repo_horarios.listar_por_dia(profesional_id, datos.dia_semana):
            if datos.hora_desde < h.hora_hasta and datos.hora_hasta > h.hora_desde:
                raise HorarioSuperpuestoError("La franja se superpone con un horario existente")
        horario = self.repo_horarios.guardar(
            HorarioAtencion(
                profesional_id=profesional_id,
                dia_semana=datos.dia_semana,
                hora_desde=datos.hora_desde,
                hora_hasta=datos.hora_hasta,
            )
        )
        self.db.commit()
        return horario

    # ──── READ ────

    def listar(self, actor: Usuario, profesional_id: int) -> list[HorarioAtencion]:
        exigir_administrador(actor)
        self._exigir_profesional_existente(profesional_id)
        return self.repo_horarios.listar_por_profesional(profesional_id)

    # ──── DELETE ────

    def eliminar(self, actor: Usuario, horario_id: int) -> None:
        exigir_administrador(actor)
        horario = self.repo_horarios.buscar_por_id(horario_id)
        if horario is None:
            raise HorarioNoEncontradoError("Horario no encontrado")
        self.repo_horarios.eliminar(horario)
        self.db.commit()

    # ──── AUX ────

    def _exigir_profesional_existente(self, profesional_id: int) -> None:
        if self.repo_profesionales.buscar_por_id(profesional_id) is None:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")

    def _exigir_profesional_activo(self, profesional_id: int) -> None:
        profesional = self.repo_profesionales.buscar_por_id(profesional_id)
        if profesional is None:
            raise ProfesionalNoEncontradoError("Profesional no encontrado")
        if not profesional.activo:
            raise RecursoInactivoError("El profesional está inactivo")