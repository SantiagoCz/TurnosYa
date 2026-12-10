"""Pruebas de integración HTTP para los endpoints de /turnos."""

from datetime import datetime, timedelta

from fastapi.testclient import TestClient

from app.core.security import create_access_token
from tests.conftest import autenticar_como


def _proximo_lunes_a_las(hora: int, minuto: int = 0) -> datetime:
    """Devuelve el próximo lunes futuro a la hora indicada."""
    hoy = datetime.now().replace(hour=hora, minute=minuto, second=0, microsecond=0)
    dias_hasta_lunes = (7 - hoy.weekday()) % 7 or 7
    return hoy + timedelta(days=dias_hasta_lunes)


def test_rutas_turnos_requieren_autenticacion(client: TestClient) -> None:
    resp_list = client.get("/turnos")
    resp_create = client.post(
        "/turnos",
        json={"profesional_id": 1, "fecha_hora": _proximo_lunes_a_las(9).isoformat()},
    )
    resp_cancel = client.patch("/turnos/1/cancelar")

    assert resp_list.status_code == 401
    assert resp_create.status_code == 401
    assert resp_cancel.status_code == 401


def test_flujo_completo_reserva_conflicto_y_cancelacion(
    client: TestClient, datos_base: dict
) -> None:
    fecha = _proximo_lunes_a_las(9, 0)
    payload = {
        "profesional_id": datos_base["profesional"].id,
        "fecha_hora": fecha.isoformat(),
        "motivo": "Primera consulta",
    }

    # 1. Paciente 1 reserva turno -> 201
    autenticar_como(datos_base["usuario_pac_1"])
    resp_creado = client.post("/turnos", json=payload)
    assert resp_creado.status_code == 201
    turno_id = resp_creado.json()["id"]
    assert resp_creado.json()["estado"] == "reservado"
    assert resp_creado.json()["paciente_id"] == datos_base["paciente_1"].id

    # 2. Paciente 2 intenta reservar mismo horario -> 409
    autenticar_como(datos_base["usuario_pac_2"])
    resp_conflicto = client.post("/turnos", json=payload)
    assert resp_conflicto.status_code == 409

    # 3. Paciente 2 no puede ver ni cancelar el turno de Paciente 1 -> 404
    assert client.get(f"/turnos/{turno_id}").status_code == 404
    assert client.patch(f"/turnos/{turno_id}/cancelar").status_code == 404
    assert client.get("/turnos").json() == []

    # 4. Paciente 1 cancela su turno -> 200 (estado cancelado)
    autenticar_como(datos_base["usuario_pac_1"])
    resp_cancelado = client.patch(f"/turnos/{turno_id}/cancelar")
    assert resp_cancelado.status_code == 200
    assert resp_cancelado.json()["estado"] == "cancelado"

    # 5. Paciente 2 ahora sí puede reservar el horario liberado -> 201
    autenticar_como(datos_base["usuario_pac_2"])
    resp_re_reservado = client.post("/turnos", json=payload)
    assert resp_re_reservado.status_code == 201
    assert resp_re_reservado.json()["paciente_id"] == datos_base["paciente_2"].id

    # 6. Administrador puede ver todos los turnos (el cancelado y el nuevo) -> 200
    autenticar_como(datos_base["usuario_admin"])
    resp_todos = client.get("/turnos")
    assert resp_todos.status_code == 200
    assert len(resp_todos.json()) == 2


def test_flujo_turnos_con_jwt_real(client: TestClient, datos_base: dict) -> None:
    """Prueba /turnos de punta a punta enviando tokens Bearer JWT reales."""
    fecha = _proximo_lunes_a_las(10, 0)
    payload = {
        "profesional_id": datos_base["profesional"].id,
        "fecha_hora": fecha.isoformat(),
        "motivo": "Consulta con JWT real",
    }

    # Token inválido -> 401
    resp_invalido = client.post(
        "/turnos",
        json=payload,
        headers={"Authorization": "Bearer token.invalido.aqui"},
    )
    assert resp_invalido.status_code == 401

    token_pac_1 = create_access_token(datos_base["usuario_pac_1"].id)
    token_pac_2 = create_access_token(datos_base["usuario_pac_2"].id)
    headers_pac_1 = {"Authorization": f"Bearer {token_pac_1}"}
    headers_pac_2 = {"Authorization": f"Bearer {token_pac_2}"}

    # Paciente 1 reserva con su JWT real -> 201
    resp_creado = client.post("/turnos", json=payload, headers=headers_pac_1)
    assert resp_creado.status_code == 201
    turno_id = resp_creado.json()["id"]
    assert resp_creado.json()["paciente_id"] == datos_base["paciente_1"].id

    # Paciente 2 con su JWT real no puede ver ni cancelar el turno de Paciente 1 -> 404
    assert client.get(f"/turnos/{turno_id}", headers=headers_pac_2).status_code == 404
    assert (
        client.patch(f"/turnos/{turno_id}/cancelar", headers=headers_pac_2).status_code
        == 404
    )

    # Paciente 1 cancela con su JWT real -> 200
    resp_cancelado = client.patch(f"/turnos/{turno_id}/cancelar", headers=headers_pac_1)
    assert resp_cancelado.status_code == 200
    assert resp_cancelado.json()["estado"] == "cancelado"
