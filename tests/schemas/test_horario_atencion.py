from datetime import time

import pytest
from pydantic import ValidationError

from app.schemas.horario_atencion import (
    HorarioAtencionCrear,
    HorarioAtencionRespuesta,
)


class TestHorarioAtencionCrear:
    @pytest.mark.parametrize("dia", [0, 3, 6])
    def test_rango_valido_y_bordes_de_dia(self, dia: int):
        schema = HorarioAtencionCrear(
            dia_semana=dia,
            hora_desde=time(8, 0),
            hora_hasta=time(12, 30),
        )
        assert schema.dia_semana == dia
        assert schema.hora_desde < schema.hora_hasta

    @pytest.mark.parametrize("dia_invalido", [-1, 7])
    def test_rechaza_dia_fuera_de_rango(self, dia_invalido: int):
        with pytest.raises(ValidationError):
            HorarioAtencionCrear(
                dia_semana=dia_invalido,
                hora_desde=time(8, 0),
                hora_hasta=time(10, 0),
            )

    @pytest.mark.parametrize(
        ("desde", "hasta"),
        [
            (time(14, 0), time(10, 0)),
            (time(9, 0), time(9, 0)),
        ],
    )
    def test_rechaza_hora_desde_mayor_o_igual_a_hora_hasta(
        self, desde: time, hasta: time
    ):
        with pytest.raises(ValidationError) as exc_info:
            HorarioAtencionCrear(
                dia_semana=1,
                hora_desde=desde,
                hora_hasta=hasta,
            )
        assert "hora_desde debe ser anterior a hora_hasta" in str(exc_info.value)


class TestHorarioAtencionRespuesta:
    def test_respuesta_desde_atributos(self):
        class HorarioFake:
            id = 10
            dia_semana = 2
            hora_desde = time(9, 0)
            hora_hasta = time(13, 0)

        resp = HorarioAtencionRespuesta.model_validate(HorarioFake())
        assert resp.id == 10
        assert resp.hora_hasta == time(13, 0)