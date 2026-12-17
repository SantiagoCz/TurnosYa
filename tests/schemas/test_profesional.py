import pytest
from pydantic import ValidationError

from app.schemas.profesional import (
    ProfesionalActualizar,
    ProfesionalActualizarPropio,
    ProfesionalCrear,
    ProfesionalRespuesta,
)


def _datos_profesional(**overrides):
    base = {
        "email": "prof@ejemplo.com",
        "password": "password123",
        "nombre": "ana",
        "apellido": "pérez",
        "matricula": "MP-1234",
        "especialidad_id": 1,
    }
    base.update(overrides)
    return ProfesionalCrear(**base)


class TestProfesionalCrear:
    def test_valores_por_defecto_y_normalizacion(self):
        schema = _datos_profesional(
            email="  MEDICO@CLINICA.COM ",
            nombre="  carlos   andrés ",
            apellido="  Dra.   méndez ",
        )
        assert schema.email == "medico@clinica.com"
        assert schema.nombre == "Carlos Andrés"
        assert schema.apellido == "Dra. Méndez"
        assert schema.duracion_turno_minutos == 30

    @pytest.mark.parametrize("duracion", [1, 30, 240])
    def test_duracion_turno_en_rango_valido(self, duracion: int):
        schema = _datos_profesional(duracion_turno_minutos=duracion)
        assert schema.duracion_turno_minutos == duracion

    @pytest.mark.parametrize("duracion_invalida", [0, -15, 241])
    def test_duracion_turno_fuera_de_rango(self, duracion_invalida: int):
        with pytest.raises(ValidationError):
            _datos_profesional(duracion_turno_minutos=duracion_invalida)

    @pytest.mark.parametrize("especialidad_invalida", [0, -1])
    def test_especialidad_id_debe_ser_positivo(self, especialidad_invalida: int):
        with pytest.raises(ValidationError):
            _datos_profesional(especialidad_id=especialidad_invalida)


class TestProfesionalActualizarYRespuesta:
    def test_actualizar_admin_y_propio(self):
        admin_upd = ProfesionalActualizar(duracion_turno_minutos=45)
        assert admin_upd.duracion_turno_minutos == 45
        assert admin_upd.especialidad_id is None

        propio_upd = ProfesionalActualizarPropio(apellido="  Lic.   ruiz ")
        assert propio_upd.apellido == "Lic. Ruiz"

    def test_respuesta_desde_atributos(self):
        class ProfesionalFake:
            id = 3
            nombre = "Carlos Andrés"
            apellido = "Lic. Ruiz"
            matricula = "MP-1234"
            especialidad_id = 1
            duracion_turno_minutos = 45
            activo = True

        resp = ProfesionalRespuesta.model_validate(ProfesionalFake())
        assert resp.id == 3
        assert resp.duracion_turno_minutos == 45
        assert resp.activo is True