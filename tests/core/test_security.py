from datetime import timedelta

import jwt
import pytest

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_dos_hashes_de_la_misma_clave_son_distintos():
    assert hash_password("clave123") != hash_password("clave123")


def test_verificar_contrasena_acepta_la_clave_correcta():
    assert verify_password("clave123", hash_password("clave123"))


def test_verificar_contrasena_rechaza_otra_clave():
    assert not verify_password("otra", hash_password("clave123"))


def test_token_valido_contiene_el_usuario_en_sub():
    payload = decode_access_token(create_access_token(42))
    assert payload["sub"] == "42"


def test_token_vencido_se_rechaza():
    token = create_access_token(42, expires_delta=timedelta(seconds=-1))
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(token)


def test_token_con_firma_alterada_se_rechaza():
    header, _, signature = create_access_token(42).split(".")
    _, otro_payload, _ = create_access_token(99).split(".")
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(f"{header}.{otro_payload}.{signature}")