"""Pruebas de integración HTTP para disponibilidad (RF-04) y agenda profesional (RF-08)."""

from datetime import date, datetime, time, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token
from app.models import (
    EstadoTurno,
    HorarioAtencion,
    Profesional,
    RolUsuario,
    Turno,
    Usuario,
)
from tests.conftest import autenticar_como


def _proximo_lunes() -> date:
    """Devuelve la fecha de un lunes futuro garantizado."""
    hoy = date.today()
    dias_hasta_lunes = (0 - hoy.weekday()) % 7
    if dias_hasta_lunes == 0:
        dias_hasta_lunes = 7
    return hoy + timedelta(days=dias_hasta_lunes)


def _crear_otro_profesional(
    db: Session, especialidad_id: int
) -> tuple[Usuario, Profesional]:
    """Crea un segundo profesional para probar aislamiento de agenda (anti-enumeración)."""
    usuario = Usuario(
        email="dr.perez@turnoya.test",
        password_hash="hash_ficticio_prof2",
        rol=RolUsuario.PROFESIONAL.value,
        activo=True,
    )
    db.add(usuario)
    db.flush()

    profesional = Profesional(
        usuario_id=usuario.id,
        especialidad_id=especialidad_id,
        nombre="Carlos",
        apellido="Pérez",
        matricula="MP-2002",
        duracion_turno_minutos=30,
        activo=True,
    )
    db.add(profesional)
    db.commit()
    db.refresh(profesional)
    return usuario, profesional


# ── RF-04: Consulta de disponibilidad ──


def test_rf04_disponibilidad_requiere_autenticacion(
    client: TestClient,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    resp = client.get(
        f"/profesionales/{datos_base['profesional'].id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp.status_code == 401


def test_rf04_calcula_slots_y_se_sincroniza_con_reservas_y_cancelaciones(
    client: TestClient,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    profesional_id = datos_base["profesional"].id

    autenticar_como(datos_base["usuario_pac_1"])

    # Lunes 09:00 a 12:00 cada 30 min → 6 slots libres
    resp_inicial = client.get(
        f"/profesionales/{profesional_id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_inicial.status_code == 200
    body_inicial = resp_inicial.json()
    assert body_inicial["profesional_id"] == profesional_id
    assert body_inicial["fecha"] == lunes.isoformat()
    assert body_inicial["duracion_turno_minutos"] == 30
    assert len(body_inicial["horarios_libres"]) == 6

    slot_10_00 = datetime.combine(lunes, time(10, 0)).isoformat()
    assert slot_10_00 in body_inicial["horarios_libres"]

    # Reservar las 10:00 (RF-05) → desaparece de disponibilidad
    resp_reserva = client.post(
        "/turnos",
        json={
            "profesional_id": profesional_id,
            "fecha_hora": slot_10_00,
            "motivo": "Control anual",
        },
    )
    assert resp_reserva.status_code == 201
    turno_id = resp_reserva.json()["id"]

    resp_ocupado = client.get(
        f"/profesionales/{profesional_id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_ocupado.status_code == 200
    assert len(resp_ocupado.json()["horarios_libres"]) == 5
    assert slot_10_00 not in resp_ocupado.json()["horarios_libres"]

    # Cancelar el turno (RF-07) → el slot 10:00 reaparece disponible
    resp_cancel = client.patch(f"/turnos/{turno_id}/cancelar")
    assert resp_cancel.status_code == 200

    resp_liberado = client.get(
        f"/profesionales/{profesional_id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_liberado.status_code == 200
    assert len(resp_liberado.json()["horarios_libres"]) == 6
    assert slot_10_00 in resp_liberado.json()["horarios_libres"]


def test_rf04_multiple_franjas_y_dia_sin_atencion_o_pasado(
    client: TestClient,
    db_session: Session,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    martes = lunes + timedelta(days=1)
    ayer = date.today() - timedelta(days=1)
    profesional = datos_base["profesional"]

    # Agregamos una franja por la tarde el mismo lunes (15:00 a 16:00 → +2 slots)
    db_session.add(
        HorarioAtencion(
            profesional_id=profesional.id,
            dia_semana=0,
            hora_desde=time(15, 0),
            hora_hasta=time(16, 0),
        )
    )
    db_session.commit()

    autenticar_como(datos_base["usuario_admin"])

    resp_lunes = client.get(
        f"/profesionales/{profesional.id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_lunes.status_code == 200
    assert len(resp_lunes.json()["horarios_libres"]) == 8

    # Martes sin horarios cargados → lista vacía
    resp_martes = client.get(
        f"/profesionales/{profesional.id}/disponibilidad",
        params={"fecha": martes.isoformat()},
    )
    assert resp_martes.status_code == 200
    assert resp_martes.json()["horarios_libres"] == []

    # Fecha pasada → lista vacía
    resp_ayer = client.get(
        f"/profesionales/{profesional.id}/disponibilidad",
        params={"fecha": ayer.isoformat()},
    )
    assert resp_ayer.status_code == 200
    assert resp_ayer.json()["horarios_libres"] == []


def test_rf04_profesional_inexistente_o_inactivo(
    client: TestClient,
    db_session: Session,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    autenticar_como(datos_base["usuario_pac_1"])

    resp_404 = client.get(
        "/profesionales/9999/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_404.status_code == 404

    datos_base["profesional"].activo = False
    db_session.commit()

    resp_409 = client.get(
        f"/profesionales/{datos_base['profesional'].id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
    )
    assert resp_409.status_code == 409


# ── RF-08: Agenda propia del profesional y marcado atendido/ausente ──


def test_rf08_agenda_filtra_por_fecha_y_aisla_por_profesional(
    client: TestClient,
    db_session: Session,
    datos_base: dict,
) -> None:
    lunes_1 = _proximo_lunes()
    lunes_2 = lunes_1 + timedelta(days=7)

    _, otro_prof = _crear_otro_profesional(db_session, datos_base["especialidad"].id)

    turno_lunes_1 = Turno(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=datetime.combine(lunes_1, time(9, 0)),
        estado=EstadoTurno.RESERVADO.value,
        motivo="Primera consulta",
    )
    turno_lunes_2 = Turno(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=datetime.combine(lunes_2, time(9, 30)),
        estado=EstadoTurno.RESERVADO.value,
        motivo="Seguimiento",
    )
    turno_ajeno = Turno(
        profesional_id=otro_prof.id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=datetime.combine(lunes_1, time(10, 0)),
        estado=EstadoTurno.RESERVADO.value,
        motivo="Otro médico",
    )
    db_session.add_all([turno_lunes_1, turno_lunes_2, turno_ajeno])
    db_session.commit()

    autenticar_como(datos_base["usuario_prof"])

    # Sin filtro de fecha: solo sus 2 turnos (nunca el del otro profesional)
    resp_todos = client.get("/agenda")
    assert resp_todos.status_code == 200
    ids_todos = [t["id"] for t in resp_todos.json()]
    assert ids_todos == [turno_lunes_1.id, turno_lunes_2.id]

    # Filtrado por fecha: solo el turno de lunes_1
    resp_fecha = client.get("/agenda", params={"fecha": lunes_1.isoformat()})
    assert resp_fecha.status_code == 200
    assert [t["id"] for t in resp_fecha.json()] == [turno_lunes_1.id]


def test_rf08_marcar_atendido_y_ausente_y_bloquear_transiciones_invalidas(
    client: TestClient,
    db_session: Session,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    turno_1 = Turno(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=datetime.combine(lunes, time(9, 0)),
        estado=EstadoTurno.RESERVADO.value,
    )
    turno_2 = Turno(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_2"].id,
        fecha_hora=datetime.combine(lunes, time(9, 30)),
        estado=EstadoTurno.RESERVADO.value,
    )
    db_session.add_all([turno_1, turno_2])
    db_session.commit()

    autenticar_como(datos_base["usuario_prof"])

    # Marcar turno 1 como atendido
    resp_atendido = client.patch(
        f"/agenda/turnos/{turno_1.id}/estado",
        json={"estado": "atendido"},
    )
    assert resp_atendido.status_code == 200
    assert resp_atendido.json()["estado"] == EstadoTurno.ATENDIDO.value

    # No se puede volver a cambiar un turno ya atendido (409)
    resp_reintento = client.patch(
        f"/agenda/turnos/{turno_1.id}/estado",
        json={"estado": "ausente"},
    )
    assert resp_reintento.status_code == 409

    # No se permite marcar con estados fuera de atendido/ausente (409)
    for estado_invalido in ("reservado", "cancelado"):
        resp_estado_inv = client.patch(
            f"/agenda/turnos/{turno_2.id}/estado",
            json={"estado": estado_invalido},
        )
        assert resp_estado_inv.status_code == 409

    # Marcar turno 2 como ausente
    resp_ausente = client.patch(
        f"/agenda/turnos/{turno_2.id}/estado",
        json={"estado": "ausente"},
    )
    assert resp_ausente.status_code == 200
    assert resp_ausente.json()["estado"] == EstadoTurno.AUSENTE.value


def test_rf08_permisos_admin_paciente_403_y_otro_profesional_404(
    client: TestClient,
    db_session: Session,
    datos_base: dict,
) -> None:
    lunes = _proximo_lunes()
    otro_usuario_prof, _ = _crear_otro_profesional(
        db_session, datos_base["especialidad"].id
    )
    turno = Turno(
        profesional_id=datos_base["profesional"].id,
        paciente_id=datos_base["paciente_1"].id,
        fecha_hora=datetime.combine(lunes, time(10, 0)),
        estado=EstadoTurno.RESERVADO.value,
    )
    db_session.add(turno)
    db_session.commit()

    # SRS §2.1: ni administrador ni paciente pueden ver /agenda ni marcar atención (403)
    for usuario_sin_permiso in (
        datos_base["usuario_admin"],
        datos_base["usuario_pac_1"],
    ):
        autenticar_como(usuario_sin_permiso)
        assert client.get("/agenda").status_code == 403
        resp_patch = client.patch(
            f"/agenda/turnos/{turno.id}/estado",
            json={"estado": "atendido"},
        )
        assert resp_patch.status_code == 403

    # Otro profesional intenta marcar un turno que no es suyo → 404 anti-enumeración
    autenticar_como(otro_usuario_prof)
    resp_ajeno = client.patch(
        f"/agenda/turnos/{turno.id}/estado",
        json={"estado": "atendido"},
    )
    assert resp_ajeno.status_code == 404


def test_rf04_y_rf08_flujo_completo_con_jwt_real(
    client: TestClient,
    datos_base: dict,
) -> None:
    """Valida RF-04 y RF-08 de punta a punta usando JWT reales (sin override de auth)."""
    lunes = _proximo_lunes()
    profesional_id = datos_base["profesional"].id

    token_pac = create_access_token(datos_base["usuario_pac_1"].id)
    token_prof = create_access_token(datos_base["usuario_prof"].id)
    headers_pac = {"Authorization": f"Bearer {token_pac}"}
    headers_prof = {"Authorization": f"Bearer {token_prof}"}

    # 1. Paciente consulta disponibilidad con JWT real
    resp_disp = client.get(
        f"/profesionales/{profesional_id}/disponibilidad",
        params={"fecha": lunes.isoformat()},
        headers=headers_pac,
    )
    assert resp_disp.status_code == 200
    primer_slot = resp_disp.json()["horarios_libres"][0]

    # 2. Paciente reserva el primer slot libre
    resp_res = client.post(
        "/turnos",
        json={
            "profesional_id": profesional_id,
            "fecha_hora": primer_slot,
            "motivo": "Chequeo",
        },
        headers=headers_pac,
    )
    assert resp_res.status_code == 201
    turno_id = resp_res.json()["id"]

    # 3. Profesional consulta su agenda con JWT real y marca el turno atendido
    resp_agenda = client.get(
        "/agenda",
        params={"fecha": lunes.isoformat()},
        headers=headers_prof,
    )
    assert resp_agenda.status_code == 200
    assert [t["id"] for t in resp_agenda.json()] == [turno_id]

    resp_mark = client.patch(
        f"/agenda/turnos/{turno_id}/estado",
        json={"estado": "atendido"},
        headers=headers_prof,
    )
    assert resp_mark.status_code == 200
    assert resp_mark.json()["estado"] == EstadoTurno.ATENDIDO.value
