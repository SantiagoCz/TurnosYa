from datetime import time

from pydantic import BaseModel, Field, model_validator


class HorarioAtencionCrear(BaseModel):
    dia_semana: int = Field(ge=0, le=6)
    hora_desde: time
    hora_hasta: time

    @model_validator(mode="after")
    def rango_valido(self):
        if self.hora_desde >= self.hora_hasta:
            raise ValueError("hora_desde debe ser anterior a hora_hasta")
        return self


class HorarioAtencionRespuesta(BaseModel):
    id: int
    dia_semana: int
    hora_desde: time
    hora_hasta: time

    model_config = {"from_attributes": True}