from pydantic import BaseModel, Field

from app.schemas.common import (
    ApellidoProfesionalNormalizado,
    EmailNormalizado,
    NombreNormalizado,
    PasswordValidador,
)


class ProfesionalCrear(BaseModel):
    email: EmailNormalizado
    password: PasswordValidador  # entrada: la define el admin, nunca se devuelve
    nombre: NombreNormalizado = Field(max_length=100)
    apellido: ApellidoProfesionalNormalizado = Field(max_length=100)
    matricula: str = Field(min_length=1, max_length=50)
    especialidad_id: int = Field(gt=0)
    duracion_turno_minutos: int = Field(default=30, gt=0, le=240)


class ProfesionalActualizar(BaseModel):
    nombre: NombreNormalizado | None = Field(default=None, max_length=100)
    apellido: ApellidoProfesionalNormalizado | None = Field(default=None, max_length=100)
    especialidad_id: int | None = Field(default=None, gt=0)
    duracion_turno_minutos: int | None = Field(default=None, gt=0, le=240)


class ProfesionalActualizarPropio(BaseModel):
    nombre: NombreNormalizado | None = Field(default=None, max_length=100)
    apellido: ApellidoProfesionalNormalizado | None = Field(default=None, max_length=100)


class ProfesionalRespuesta(BaseModel):
    id: int
    nombre: str
    apellido: str
    matricula: str
    especialidad_id: int
    duracion_turno_minutos: int
    activo: bool

    model_config = {"from_attributes": True}