from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions.domain import (
    EspecialidadDuplicadaError,
    EspecialidadEnUsoError,
    EspecialidadNoEncontradaError,
)
from app.models.especialidad import Especialidad
from app.models.usuario import Usuario
from app.repositories.especialidad_repository import RepositorioEspecialidades
from app.repositories.profesional_repository import RepositorioProfesionales
from app.schemas.especialidad import EspecialidadActualizar, EspecialidadCrear
from app.services.permisos import exigir_administrador


class ServicioEspecialidades:
    def __init__(
        self,
        db: Session,
        repo_especialidades: RepositorioEspecialidades,
        repo_profesionales: RepositorioProfesionales,
    ):
        self.db = db
        self.repo_especialidades = repo_especialidades
        self.repo_profesionales = repo_profesionales


    # ──── CREATE ────

    def crear(self, actor: Usuario, datos: EspecialidadCrear) -> Especialidad:
        exigir_administrador(actor)
        existente = self.repo_especialidades.buscar_por_nombre(datos.nombre)
        if existente is not None:
            if existente.activo:
                raise EspecialidadDuplicadaError("Ya existe una especialidad con ese nombre")
            # Estaba inactiva: se reactiva en lugar de crear un duplicado
            existente.activo = True
            self.repo_especialidades.guardar(existente)
            self.db.commit()
            return existente

        try:
            especialidad = self.repo_especialidades.guardar(
                Especialidad(nombre=datos.nombre, activo=True)
            )
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise EspecialidadDuplicadaError("Ya existe una especialidad con ese nombre")
        return especialidad

    # ──── READ ────

    def listar(
        self,
        actor: Usuario,
        pagina: int = 1,
        tamano: int = 20,
        solo_activas: bool = True,
    ) -> list[Especialidad]:
        exigir_administrador(actor)
        return self.repo_especialidades.listar(
            desde=(pagina - 1) * tamano,
            cantidad=tamano,
            activo=True if solo_activas else None,
        )

    def leer(self, actor: Usuario, especialidad_id: int) -> Especialidad:
        exigir_administrador(actor)
        especialidad = self.repo_especialidades.buscar_por_id(especialidad_id)
        if especialidad is None:
            raise EspecialidadNoEncontradaError("Especialidad no encontrada")
        return especialidad

    # ──── UPDATE ────

    def actualizar(
        self, actor: Usuario, especialidad_id: int, datos: EspecialidadActualizar
    ) -> Especialidad:
        exigir_administrador(actor)
        especialidad = self.leer(actor, especialidad_id)
        cambios = datos.model_dump(exclude_unset=True)
        if "nombre" in cambios:
            existente = self.repo_especialidades.buscar_por_nombre(cambios["nombre"])
            if existente is not None and existente.id != especialidad.id:
                raise EspecialidadDuplicadaError("Ya existe una especialidad con ese nombre")
        for campo, valor in cambios.items():
            setattr(especialidad, campo, valor)
        try:
            self.repo_especialidades.guardar(especialidad)
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            raise EspecialidadDuplicadaError("Ya existe una especialidad con ese nombre")
        return especialidad

    # ──── ESTADO ────

    def desactivar(self, actor: Usuario, especialidad_id: int) -> Especialidad:
        exigir_administrador(actor)
        especialidad = self.leer(actor, especialidad_id)
        if self.repo_profesionales.contar_activos_por_especialidad(especialidad.id) > 0:
            raise EspecialidadEnUsoError(
                "No se puede desactivar una especialidad con profesionales activos"
            )
        especialidad.activo = False
        self.repo_especialidades.guardar(especialidad)
        self.db.commit()
        return especialidad

    def activar(self, actor: Usuario, especialidad_id: int) -> Especialidad:
        exigir_administrador(actor)
        especialidad = self.leer(actor, especialidad_id)
        especialidad.activo = True
        self.repo_especialidades.guardar(especialidad)
        self.db.commit()
        return especialidad