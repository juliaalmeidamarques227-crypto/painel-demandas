"""Senhas e login.

As senhas nunca são guardadas: o banco guarda só o resultado do scrypt (uma função
lenta de propósito, que dificulta adivinhar a senha por tentativa) com um sal aleatório.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os

_N, _R, _P = 2**14, 8, 1  # custo do scrypt


def gerar_hash(senha: str) -> str:
    sal = os.urandom(16)
    chave = hashlib.scrypt(senha.encode(), salt=sal, n=_N, r=_R, p=_P)
    return "scrypt$" + base64.b64encode(sal).decode() + "$" + base64.b64encode(chave).decode()


def conferir_senha(senha: str, guardado: str) -> bool:
    try:
        _, sal_b64, chave_b64 = guardado.split("$")
        sal, chave = base64.b64decode(sal_b64), base64.b64decode(chave_b64)
    except ValueError:
        return False
    tentativa = hashlib.scrypt(senha.encode(), salt=sal, n=_N, r=_R, p=_P)
    # compare_digest evita descobrir a senha medindo o tempo de resposta
    return hmac.compare_digest(tentativa, chave)
