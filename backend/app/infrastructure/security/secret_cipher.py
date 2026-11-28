"""Encriptação simétrica autenticada (HMAC-SHA256 + SHA-256 CTR) sem dependências C externas."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets

_PREFIX = "enc:v1:"


def _derive_keys(master_key: str) -> tuple[bytes, bytes]:
    raw = master_key.encode("utf-8")
    enc_key = hashlib.sha256(b"viabiliza-enc:" + raw).digest()
    mac_key = hashlib.sha256(b"viabiliza-mac:" + raw).digest()
    return enc_key, mac_key


def _keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    total = 0
    while total < length:
        block = hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest()
        blocks.append(block)
        total += len(block)
        counter += 1
    return b"".join(blocks)[:length]


def is_encrypted_secret(value: object) -> bool:
    return isinstance(value, str) and value.startswith(_PREFIX)


def encrypt_secret(plaintext: str, master_key: str) -> str:
    if not plaintext:
        return ""
    if is_encrypted_secret(plaintext):
        return plaintext
    if not master_key:
        raise ValueError("Chave de encriptação em falta")

    enc_key, mac_key = _derive_keys(master_key)
    nonce = secrets.token_bytes(16)
    pt_bytes = plaintext.encode("utf-8")
    stream = _keystream(enc_key, nonce, len(pt_bytes))
    ct_bytes = bytes(a ^ b for a, b in zip(pt_bytes, stream))
    tag = hmac.new(mac_key, nonce + ct_bytes, hashlib.sha256).digest()

    return (
        f"{_PREFIX}"
        f"{base64.urlsafe_b64encode(nonce).decode('ascii')}:"
        f"{base64.urlsafe_b64encode(tag).decode('ascii')}:"
        f"{base64.urlsafe_b64encode(ct_bytes).decode('ascii')}"
    )


def decrypt_secret(value: str, master_key: str) -> str:
    if not value:
        return ""
    if not is_encrypted_secret(value):
        return value
    if not master_key:
        raise ValueError("Chave de encriptação em falta para desencriptar segredo")

    body = value[len(_PREFIX) :]
    parts = body.split(":")
    if len(parts) != 3:
        raise ValueError("Formato de segredo encriptado inválido")

    nonce = base64.urlsafe_b64decode(parts[0].encode("ascii"))
    tag = base64.urlsafe_b64decode(parts[1].encode("ascii"))
    ct_bytes = base64.urlsafe_b64decode(parts[2].encode("ascii"))

    enc_key, mac_key = _derive_keys(master_key)
    expected_tag = hmac.new(mac_key, nonce + ct_bytes, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Falha de integridade ao desencriptar segredo")

    stream = _keystream(enc_key, nonce, len(ct_bytes))
    pt_bytes = bytes(a ^ b for a, b in zip(ct_bytes, stream))
    return pt_bytes.decode("utf-8")
