"""Repositorio de acceso a datos para Turnos (SQLAlchemy 2.0)."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EstadoTurno
from app.models.horario_atencion import HorarioAtencion
from app.models.paciente import Paciente
from app.models.profesional import Profesional
from app.models.turno import Turno


def obtener_turno_por_id(db: Session, turno_id: int) -> Turno | None:
    """Busca un turno por su clave primaria."""
    return db.get(Turno, turno_id)


def obtener_turno_de_paciente(
    db: Session, turno_id: int, paciente_id: int
) -> Turno | None:
    """Busca un turno verificando en la misma consulta que pertenezca al paciente."""
    stmt = select(Turno).where(
        Turno.id == turno_id,
        Turno.paciente_id == paciente_id,
    )
    return db.scalar(stmt)


def listar_turnos(
    db: Session,
    *,
    paciente_id: int | None = None,
    profesional_id: int | None = None,
    estado: EstadoTurno | None = None,
) -> list[Turno]:
    """Lista turnos con filtros opcionales ordenados cronológicamente."""
    stmt = select(Turno)
    if paciente_id is not None:
        stmt = stmt.where(Turno.paciente_id == paciente_id)
    if profesional_id is not None:
        stmt = stmt.where(Turno.profesional_id == profesional_id)
    if estado is not None:
        stmt = stmt.where(Turno.estado == estado.value)
    stmt = stmt.order_by(Turno.fecha_hora.asc(), Turno.id.asc())
    return list(db.scalars(stmt).all())


def obtener_profesional(db: Session, profesional_id: int) -> Profesional | None:
    """Obtiene un profesional por id."""
    return db.get(Profesional, profesional_id)


def obtener_paciente_por_id(db: Session, paciente_id: int) -> Paciente | None:
    """Obtiene un paciente por id."""
    return db.get(Paciente, paciente_id)


def obtener_paciente_por_usuario(db: Session, usuario_id: int) -> Paciente | None:
    """Obtiene el perfil Paciente asociado a un Usuario (relación 1:0..1)."""
    stmt = select(Paciente).where(Paciente.usuario_id == usuario_id)
    return db.scalar(stmt)


def obtener_horarios_profesional_en_dia(
    db: Session, profesional_id: int, dia_semana: int
) -> list[HorarioAtencion]:
    """Devuelve las franjas de atención de un profesional para un día (0..6)."""
    stmt = (
        select(HorarioAtencion)
        .where(
            HorarioAtencion.profesional_id == profesional_id,
            HorarioAtencion.dia_semana == dia_semana,
        )
        .order_by(HorarioAtencion.hora_desde.asc())
    )
    return list(db.scalars(stmt).all())


def existe_turno_activo_en_horario(
    db: Session, profesional_id: int, fecha_hora: datetime
) -> bool:
    """Verifica si ya existe un turno no cancelado del profesional en ese horario."""
    stmt = select(Turno.id).where(
        Turno.profesional_id == profesional_id,
        Turno.fecha_hora == fecha_hora,
        Turno.estado != EstadoTurno.CANCELADO.value,
    )
    return db.scalar(stmt) is not None


def crear_turno(db: Session, turno: Turno) -> Turno:
    """Inserta un turno nuevo y confirma la transacción."""
    db.add(turno)
    db.commit()
    db.refresh(turno)
    return turno


def guardar_turno(db: Session, turno: Turno) -> Turno:
    """Persiste cambios sobre un turno existente."""
    db.commit()
    db.refresh(turno)
    return turno
