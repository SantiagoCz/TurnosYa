"""Punto de entrada de la aplicación FastAPI TurnosYa."""

import logging

from fastapi import FastAPI

from app.core.rate_limit import limiter
from app.exceptions.handler import register_exception_handlers
from app.routers import (
    agenda,
    auth,
    especialidades,
    horarios,
    pacientes,
    profesionales,
    usuarios,
)
from app.routers.turnos import router as turnos_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s [%(name)s] %(message)s",
)

app = FastAPI(
    title="TurnosYa API",
    description="Gestión administrativa de turnos de consultorio — Grupo SGMG. Software",
    version="0.1.0",
)

app.state.limiter = limiter
register_exception_handlers(app)
app.include_router(turnos_router)
app.include_router(agenda.router)
app.include_router(auth.router)
app.include_router(especialidades.router)
app.include_router(horarios.router)
app.include_router(pacientes.router)
app.include_router(profesionales.router)
app.include_router(usuarios.router)



@app.get("/health", tags=["Sistema"])
def healthcheck() -> dict[str, str]:
    """Endpoint mínimo de salud para monitoreo y contenedores."""
    return {"status": "ok"}
