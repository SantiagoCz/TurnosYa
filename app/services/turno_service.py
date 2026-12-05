"""Reglas de negocio de Turnos: reserva, validaciones y cancelación (RF-05..07)."""

import logging
from datetime import datetime, time

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.exceptions.domain import (
    AccessDeniedError,
    EstadoTurnoInvalidoError,
    HorarioNoDisponibleError,
    PacienteNoEncontradoError,
    PacienteRequeridoError,
    ProfesionalNoEncontradoError,
    RecursoInactivoError,
    TurnoEnElPasadoError,
    TurnoFueraDeHorarioError,
    TurnoNoEncontradoError,
)
from app.models.enums import EstadoTurno, RolUsuario
from app.models.horario_atencion import HorarioAtencion
from app.models.paciente import Paciente
from app.models.turno import Turno
from app.models.usuario import Usuario
from app.repositories import turno_repository
from app.schemas.turno import TurnoCrear

logger = logging.getLogger(__name__)


def _normalizar_fecha_hora(fecha_hora: datetime) -> datetime:
    """Normaliza a hora local naive para comparaciones consistentes con PostgreSQL."""
    if fecha_hora.tzinfo is not None:
        return fecha_hora.astimezone().replace(tzinfo=None)
    return fecha_hora


def _minutos_desde_medianoche(hora: time) -> int:
    return hora.hour * 60 + hora.minute


def _encaja_en_horario(
    fecha_hora: datetime,
    duracion_minutos: int,
    horarios: list[HorarioAtencion],
) -> bool:
    """Verifica que el turno esté dentro de una franja activa y alineado a la grilla."""
    if fecha_hora.second != 0 or fecha_hora.microsecond != 0:
        return False

    inicio_min = _minutos_desde_medianoche(fecha_hora.time())
    fin_min = inicio_min + duracion_minutos

    for horario in horarios:
        desde_min = _minutos_desde_medianoche(horario.hora_desde)
        hasta_min = _minutos_desde_medianoche(horario.hora_hasta)
        if (
            desde_min <= inicio_min
            and fin_min <= hasta_min
            and (inicio_min - desde_min) % duracion_minutos == 0
        ):
            return True

    return False


def _resolver_paciente_para_reserva(
    db: Session,
    datos: TurnoCrear,
    usuario_actual: Usuario,
) -> Paciente:
    """Determina el paciente de la reserva según el rol del usuario autenticado."""
    if usuario_actual.rol == RolUsuario.PACIENTE.value:
        paciente = turno_repository.obtener_paciente_por_usuario(db, usuario_actual.id)
        if paciente is None:
            raise PacienteNoEncontradoError(
                "No existe un perfil de paciente asociado al usuario autenticado"
            )
        if datos.paciente_id is not None and datos.paciente_id != paciente.id:
            raise AccessDeniedError(
                "Un paciente solo puede reservar turnos para sí mismo"
            )
        return paciente

    if usuario_actual.rol == RolUsuario.ADMINISTRADOR.value:
        if datos.paciente_id is None:
            raise PacienteRequeridoError(
                "El administrador debe indicar paciente_id para reservar un turno"
            )
        paciente = turno_repository.obtener_paciente_por_id(db, datos.paciente_id)
        if paciente is None:
            raise PacienteNoEncontradoError(
                f"No existe un paciente con id {datos.paciente_id}"
            )
        if not paciente.usuario.activo:
            raise RecursoInactivoError(
                "No se puede reservar un turno para un paciente inactivo"
            )
        return paciente

    raise AccessDeniedError("Solo pacientes y administradores pueden reservar turnos")


def reservar_turno(
    db: Session,
    datos: TurnoCrear,
    usuario_actual: Usuario,
    *,
    ahora: datetime | None = None,
) -> Turno:
    """Reserva un turno aplicando RF-05 y todas las reglas de RF-06."""
    paciente = _resolver_paciente_para_reserva(db, datos, usuario_actual)

    profesional = turno_repository.obtener_profesional(db, datos.profesional_id)
    if profesional is None:
        raise ProfesionalNoEncontradoError(
            f"No existe un profesional con id {datos.profesional_id}"
        )

    if (
        not profesional.activo
        or not profesional.usuario.activo
        or not profesional.especialidad.activo
    ):
        raise RecursoInactivoError(
            "El profesional o su especialidad no se encuentran activos"
        )

    fecha_hora = _normalizar_fecha_hora(datos.fecha_hora)
    referencia = _normalizar_fecha_hora(ahora) if ahora is not None else datetime.now()

    if fecha_hora <= referencia:
        raise TurnoEnElPasadoError("No se puede reservar un turno en el pasado")

    horarios = turno_repository.obtener_horarios_profesional_en_dia(
        db, profesional.id, fecha_hora.weekday()
    )
    if not _encaja_en_horario(fecha_hora, profesional.duracion_turno_minutos, horarios):
        raise TurnoFueraDeHorarioError(
            "La fecha y hora solicitada está fuera del horario de atención del "
            "profesional o no coincide con la duración de sus turnos"
        )

    if turno_repository.existe_turno_activo_en_horario(db, profesional.id, fecha_hora):
        raise HorarioNoDisponibleError(
            "El profesional ya tiene un turno activo en ese horario"
        )

    nuevo_turno = Turno(
        profesional_id=profesional.id,
        paciente_id=paciente.id,
        fecha_hora=fecha_hora,
        estado=EstadoTurno.RESERVADO.value,
        motivo=datos.motivo,
    )

    try:
        turno_creado = turno_repository.crear_turno(db, nuevo_turno)
    except IntegrityError as exc:
        db.rollback()
        logger.warning(
            "Conflicto de concurrencia al reservar turno: profesional_id=%s "
            "fecha_hora=%s",
            profesional.id,
            fecha_hora.isoformat(),
        )
        raise HorarioNoDisponibleError(
            "El profesional ya tiene un turno activo en ese horario"
        ) from exc

    logger.info(
        "Turno reservado: id=%s profesional_id=%s paciente_id=%s fecha_hora=%s "
        "por usuario_id=%s",
        turno_creado.id,
        turno_creado.profesional_id,
        turno_creado.paciente_id,
        turno_creado.fecha_hora.isoformat(),
        usuario_actual.id,
    )
    return turno_creado


def listar_turnos_usuario(
    db: Session,
    usuario_actual: Usuario,
    *,
    profesional_id: int | None = None,
    paciente_id: int | None = None,
    estado: EstadoTurno | None = None,
) -> list[Turno]:
    """Lista turnos respetando el alcance de cada rol (Sección 2.1 del SRS)."""
    if usuario_actual.rol == RolUsuario.ADMINISTRADOR.value:
        return turno_repository.listar_turnos(
            db,
            paciente_id=paciente_id,
            profesional_id=profesional_id,
            estado=estado,
        )

    if usuario_actual.rol == RolUsuario.PACIENTE.value:
        paciente = turno_repository.obtener_paciente_por_usuario(db, usuario_actual.id)
        if paciente is None:
            return []
        return turno_repository.listar_turnos(
            db,
            paciente_id=paciente.id,
            profesional_id=profesional_id,
            estado=estado,
        )

    raise AccessDeniedError(
        "Los profesionales deben consultar su agenda desde el módulo de agenda"
    )


def obtener_turno_usuario(db: Session, turno_id: int, usuario_actual: Usuario) -> Turno:
    """Obtiene un turno verificando permisos y propiedad del recurso."""
    if usuario_actual.rol == RolUsuario.ADMINISTRADOR.value:
        turno = turno_repository.obtener_turno_por_id(db, turno_id)
        if turno is None:
            raise TurnoNoEncontradoError("Turno no encontrado")
        return turno

    if usuario_actual.rol == RolUsuario.PACIENTE.value:
        paciente = turno_repository.obtener_paciente_por_usuario(db, usuario_actual.id)
        if paciente is None:
            raise TurnoNoEncontradoError("Turno no encontrado")
        turno = turno_repository.obtener_turno_de_paciente(db, turno_id, paciente.id)
        if turno is None:
            raise TurnoNoEncontradoError("Turno no encontrado")
        return turno

    raise AccessDeniedError("No tiene permisos para consultar este turno")


def cancelar_turno(db: Session, turno_id: int, usuario_actual: Usuario) -> Turno:
    """Cancela un turno (RF-07) liberando el horario en el índice único parcial."""
    if usuario_actual.rol == RolUsuario.ADMINISTRADOR.value:
        turno = turno_repository.obtener_turno_por_id(db, turno_id)
    elif usuario_actual.rol == RolUsuario.PACIENTE.value:
        paciente = turno_repository.obtener_paciente_por_usuario(db, usuario_actual.id)
        if paciente is None:
            raise TurnoNoEncontradoError("Turno no encontrado")
        turno = turno_repository.obtener_turno_de_paciente(db, turno_id, paciente.id)
    else:
        raise AccessDeniedError(
            "Solo pacientes (propios) y administradores pueden cancelar turnos"
        )

    if turno is None:
        raise TurnoNoEncontradoError("Turno no encontrado")

    if turno.estado != EstadoTurno.RESERVADO.value:
        raise EstadoTurnoInvalidoError(
            f"No se puede cancelar un turno en estado '{turno.estado}'"
        )

    turno.estado = EstadoTurno.CANCELADO.value
    turno_actualizado = turno_repository.guardar_turno(db, turno)

    logger.info(
        "Turno cancelado: id=%s profesional_id=%s fecha_hora=%s por usuario_id=%s",
        turno_actualizado.id,
        turno_actualizado.profesional_id,
        turno_actualizado.fecha_hora.isoformat(),
        usuario_actual.id,
    )
    return turno_actualizado
