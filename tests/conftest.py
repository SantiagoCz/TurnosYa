"""Fixtures compartidas para pruebas contra PostgreSQL real."""

from collections.abc import Generator
from datetime import time

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.main import app
from app.models import (
    Especialidad,
    HorarioAtencion,
    Paciente,
    Profesional,
    RolUsuario,
    Usuario,
)
from app.routers.turnos import obtener_usuario_actual


def _limpiar_tablas(db: Session) -> None:
    """Limpia todas las tablas de negocio preservando alembic_version."""
    db.execute(
        text(
            "TRUNCATE TABLE turnos, horarios_atencion, pacientes, "
            "profesionales, especialidades, usuarios RESTART IDENTITY CASCADE"
        )
    )
    db.commit()


@pytest.fixture
def db_session() -> Generator[Session, None, None]:
    """Entrega una sesión limpia de PostgreSQL para cada test."""
    db = SessionLocal()
    _limpiar_tablas(db)
    try:
        yield db
    finally:
        db.rollback()
        _limpiar_tablas(db)
        db.close()


@pytest.fixture
def datos_base(db_session: Session) -> dict:
    """Crea actores, especialidad, profesional y horario de atención ficticios."""
    especialidad = Especialidad(nombre="Cardiología", activo=True)
    db_session.add(especialidad)

    usuario_admin = Usuario(
        email="admin@turnoya.test",
        password_hash="hash_ficticio_admin",
        rol=RolUsuario.ADMINISTRADOR.value,
        activo=True,
    )
    usuario_prof = Usuario(
        email="dra.gomez@turnoya.test",
        password_hash="hash_ficticio_prof",
        rol=RolUsuario.PROFESIONAL.value,
        activo=True,
    )
    usuario_pac_1 = Usuario(
        email="ana@turnoya.test",
        password_hash="hash_ficticio_ana",
        rol=RolUsuario.PACIENTE.value,
        activo=True,
    )
    usuario_pac_2 = Usuario(
        email="bruno@turnoya.test",
        password_hash="hash_ficticio_bruno",
        rol=RolUsuario.PACIENTE.value,
        activo=True,
    )
    db_session.add_all([usuario_admin, usuario_prof, usuario_pac_1, usuario_pac_2])
    db_session.flush()

    profesional = Profesional(
        usuario_id=usuario_prof.id,
        especialidad_id=especialidad.id,
        nombre="Laura",
        apellido="Gómez",
        matricula="MP-1001",
        duracion_turno_minutos=30,
        activo=True,
    )
    paciente_1 = Paciente(
        usuario_id=usuario_pac_1.id,
        nombre="Ana",
        apellido="Pérez",
        documento="30111222",
        telefono="3764000001",
    )
    paciente_2 = Paciente(
        usuario_id=usuario_pac_2.id,
        nombre="Bruno",
        apellido="Díaz",
        documento="30333444",
        telefono="3764000002",
    )
    db_session.add_all([profesional, paciente_1, paciente_2])
    db_session.flush()

    # Lunes (dia_semana=0) de 09:00 a 12:00 (slots cada 30 min: 09:00 .. 11:30)
    horario_lunes = HorarioAtencion(
        profesional_id=profesional.id,
        dia_semana=0,
        hora_desde=time(9, 0),
        hora_hasta=time(12, 0),
    )
    db_session.add(horario_lunes)
    db_session.commit()

    return {
        "especialidad": especialidad,
        "usuario_admin": usuario_admin,
        "usuario_prof": usuario_prof,
        "usuario_pac_1": usuario_pac_1,
        "usuario_pac_2": usuario_pac_2,
        "profesional": profesional,
        "paciente_1": paciente_1,
        "paciente_2": paciente_2,
        "horario_lunes": horario_lunes,
    }


@pytest.fixture
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """Cliente HTTP de FastAPI conectado a la sesión de pruebas."""

    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()


def autenticar_como(usuario: Usuario) -> None:
    """Inyecta el usuario autenticado en la dependencia de rutas para tests."""
    app.dependency_overrides[obtener_usuario_actual] = lambda: usuario
