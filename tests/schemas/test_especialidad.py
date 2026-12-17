import pytest
from pydantic import ValidationError

from app.schemas.especialidad import (
    EspecialidadActualizar,
    EspecialidadCrear,
    EspecialidadRespuesta,
)


class TestEspecialidadCrear:
    def test_normaliza_nombre(self):
        schema = EspecialidadCrear(nombre="  clínica   médica  ")
        assert schema.nombre == "Clínica Médica"

    def test_permite_guion_y_barra(self):
        assert EspecialidadCrear(nombre="cirugía general / trauma").nombre == (
            "Cirugía General / Trauma"
        )
        assert EspecialidadCrear(nombre="otorrino-laringología").nombre == (
            "Otorrino-Laringología"
        )

    @pytest.mark.parametrize("nombre_invalido", ["A", "x" * 101, "Cardiología 2", "Trauma@"])
    def test_rechaza_longitud_o_caracteres_invalidos(self, nombre_invalido: str):
        with pytest.raises(ValidationError):
            EspecialidadCrear(nombre=nombre_invalido)


class TestEspecialidadActualizarYRespuesta:
    def test_actualizar_parcial_y_normalizacion(self):
        parcial = EspecialidadActualizar()
        assert parcial.nombre is None

        actualizado = EspecialidadActualizar(nombre="  pediatría ")
        assert actualizado.nombre == "Pediatría"

    def test_respuesta_desde_atributos(self):
        class EspecialidadFake:
            id = 4
            nombre = "Pediatría"
            activo = True

        respuesta = EspecialidadRespuesta.model_validate(EspecialidadFake())
        assert respuesta.id == 4
        assert respuesta.nombre == "Pediatría"
        assert respuesta.activo is True