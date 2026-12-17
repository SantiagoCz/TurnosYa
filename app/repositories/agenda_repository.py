"""Consultas SQLAlchemy 2.0 para disponibilidad (RF-04) y agenda profesional (RF-08)."""

from datetime import date, datetime, time, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.enums import EstadoTurno
from app.models.horario_atencion import HorarioAtencion
from app.models.profesional import Profesional
from app.models.turno import Turno


def obtener_profesional_por_id(db: Session, profesional_id: int) -> Profesional | None:
    """Busca un profesional por su ID."""
    return db.get(Profesional, profesional_id)


def obtener_profesional_por_usuario(db: Session, usuario_id: int) -> Profesional | None:
    """Busca el perfil de profesional asociado a un usuario."""
    stmt = select(Profesional).where(Profesional.usuario_id == usuario_id)
    return db.scalar(stmt)


def listar_horarios_profesional_en_dia(
    db: Session,
    profesional_id: int,
    dia_semana: int,
) -> list[HorarioAtencion]:
    """Devuelve las franjas de atención de un profesional para un día (0=lunes..6=domingo)."""
    stmt = (
        select(HorarioAtencion)
        .where(
            HorarioAtencion.profesional_id == profesional_id,
            HorarioAtencion.dia_semana == dia_semana,
        )
        .order_by(HorarioAtencion.hora_desde.asc())
    )
    return list(db.scalars(stmt).all())


def listar_fechas_ocupadas_en_dia(
    db: Session,
    profesional_id: int,
    fecha: date,
) -> set[datetime]:
    """Devuelve el conjunto de horarios con turnos no cancelados en una fecha."""
    inicio_dia = datetime.combine(fecha, time.min)
    fin_dia = inicio_dia + timedelta(days=1)

    stmt = select(Turno.fecha_hora).where(
        Turno.profesional_id == profesional_id,
        Turno.estado != EstadoTurno.CANCELADO.value,
        Turno.fecha_hora >= inicio_dia,
        Turno.fecha_hora < fin_dia,
    )
    return set(db.scalars(stmt).all())


def listar_agenda_profesional(
    db: Session,
    profesional_id: int,
    fecha: date | None = None,
) -> list[Turno]:
    """Lista los turnos de un profesional, opcionalmente filtrados por fecha."""
    stmt = select(Turno).where(Turno.profesional_id == profesional_id)

    if fecha is not None:
        inicio_dia = datetime.combine(fecha, time.min)
        fin_dia = inicio_dia + timedelta(days=1)
        stmt = stmt.where(
            Turno.fecha_hora >= inicio_dia,
            Turno.fecha_hora < fin_dia,
        )

    stmt = stmt.order_by(Turno.fecha_hora.asc(), Turno.id.asc())
    return list(db.scalars(stmt).all())


def obtener_turno_de_profesional(
    db: Session,
    turno_id: int,
    profesional_id: int,
) -> Turno | None:
    """Obtiene un turno verificando pertenencia al profesional en el mismo WHERE."""
    stmt = select(Turno).where(
        Turno.id == turno_id,
        Turno.profesional_id == profesional_id,
    )
    return db.scalar(stmt)


def guardar_turno(db: Session, turno: Turno) -> Turno:
    """Persiste los cambios de un turno y devuelve la instancia refrescada."""
    db.add(turno)
    db.commit()
    db.refresh(turno)
    return turno
