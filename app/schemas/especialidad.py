from pydantic import BaseModel, Field

from app.schemas.common import NombreEspecialidadNormalizado


class EspecialidadCrear(BaseModel):
    nombre: NombreEspecialidadNormalizado = Field(min_length=2, max_length=100)


class EspecialidadActualizar(BaseModel):
    nombre: NombreEspecialidadNormalizado | None = Field(
        default=None, min_length=2, max_length=100
    )


class EspecialidadRespuesta(BaseModel):
    id: int
    nombre: str
    activo: bool

    model_config = {"from_attributes": True}