"""Endpoints HTTP para la gestión de Turnos (RF-05, RF-06, RF-07)."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.enums import EstadoTurno
from app.models.usuario import Usuario
from app.schemas.turno import TurnoCrear, TurnoRespuesta
from app.services import turno_service

router = APIRouter(prefix="/turnos", tags=["Turnos"])


def obtener_usuario_actual() -> Usuario:
    """Dependencia de autenticación pendiente de enlazar con el módulo de Dev 3.

    Al integrar la rama `feature/auth-roles`, reemplazar por la dependencia JWT
    real de Dev 3 o sobrescribir mediante `app.dependency_overrides` en tests.
    """
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )


DbSession = Annotated[Session, Depends(get_db)]
UsuarioActual = Annotated[Usuario, Depends(obtener_usuario_actual)]


@router.post(
    "",
    response_model=TurnoRespuesta,
    status_code=status.HTTP_201_CREATED,
    summary="Reservar un turno",
)
def reservar_turno(
    datos: TurnoCrear,
    db: DbSession,
    usuario_actual: UsuarioActual,
) -> TurnoRespuesta:
    """Reserva un turno para el paciente autenticado o por un administrador (RF-05/06)."""
    return turno_service.reservar_turno(db, datos, usuario_actual)


@router.get(
    "",
    response_model=list[TurnoRespuesta],
    summary="Listar turnos",
)
def listar_turnos(
    db: DbSession,
    usuario_actual: UsuarioActual,
    profesional_id: Annotated[int | None, Query(gt=0)] = None,
    paciente_id: Annotated[int | None, Query(gt=0)] = None,
    estado: Annotated[EstadoTurno | None, Query()] = None,
) -> list[TurnoRespuesta]:
    """Lista los turnos propios del paciente o todos los turnos para administrador."""
    return turno_service.listar_turnos_usuario(
        db,
        usuario_actual,
        profesional_id=profesional_id,
        paciente_id=paciente_id,
        estado=estado,
    )


@router.get(
    "/{turno_id}",
    response_model=TurnoRespuesta,
    summary="Obtener un turno por ID",
)
def obtener_turno(
    turno_id: int,
    db: DbSession,
    usuario_actual: UsuarioActual,
) -> TurnoRespuesta:
    """Devuelve un turno verificando permisos y propiedad del recurso."""
    return turno_service.obtener_turno_usuario(db, turno_id, usuario_actual)


@router.patch(
    "/{turno_id}/cancelar",
    response_model=TurnoRespuesta,
    summary="Cancelar un turno",
)
def cancelar_turno(
    turno_id: int,
    db: DbSession,
    usuario_actual: UsuarioActual,
) -> TurnoRespuesta:
    """Cancela un turno y libera automáticamente su horario (RF-07)."""
    return turno_service.cancelar_turno(db, turno_id, usuario_actual)
