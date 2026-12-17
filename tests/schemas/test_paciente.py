import pytest
from pydantic import ValidationError

from app.schemas.paciente import (
    PacienteActualizar,
    PacienteCrear,
    PacienteRespuesta,
)


def _datos_paciente(**overrides):
    base = {
        "email": "paciente@ejemplo.com",
        "password": "password123",
        "nombre": "juan",
        "apellido": "gómez",
        "documento": "30123456",
        "telefono": None,
    }
    base.update(overrides)
    return PacienteCrear(**base)


class TestPacienteCrear:
    def test_normaliza_email_nombre_y_apellido(self):
        schema = _datos_paciente(
            email="  PACIENTE@TURNOSYA.COM  ",
            nombre="  maría   josé ",
            apellido="  de la   cruz ",
            documento="12345678",
            telefono="3764551122",
        )
        assert schema.email == "paciente@turnosya.com"
        assert schema.nombre == "María José"
        assert schema.apellido == "De La Cruz"
        assert schema.telefono == "3764551122"

    @pytest.mark.parametrize("dni_invalido", ["123456", "123456789", "12.345.678", "1234abcd"])
    def test_rechaza_documento_invalido(self, dni_invalido: str):
        with pytest.raises(ValidationError) as exc_info:
            _datos_paciente(documento=dni_invalido)
        assert "7 u 8 dígitos" in str(exc_info.value)

    def test_rechaza_password_corta_y_titulo_en_apellido(self):
        with pytest.raises(ValidationError):
            _datos_paciente(password="1234567")

        with pytest.raises(ValidationError):
            _datos_paciente(apellido="Dr. Gómez")


class TestPacienteActualizarYRespuesta:
    def test_actualizar_parcial_y_normalizacion(self):
        actualizacion = PacienteActualizar(apellido="  lópez ")
        assert actualizacion.apellido == "López"
        assert actualizacion.nombre is None
        assert actualizacion.telefono is None

    def test_respuesta_desde_atributos(self):
        class PacienteFake:
            id = 7
            usuario_id = 15
            nombre = "María José"
            apellido = "López"
            documento = "12345678"
            telefono = None

        resp = PacienteRespuesta.model_validate(PacienteFake())
        assert resp.id == 7
        assert resp.usuario_id == 15
        assert resp.telefono is None