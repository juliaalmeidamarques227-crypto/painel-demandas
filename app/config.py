"""Lê o arquivo .env da pasta do projeto, se existir.

Assim o sistema roda num computador do escritório (inclusive Windows) só com
`iniciar.bat`, sem precisar exportar variáveis à mão. Variáveis já definidas no
sistema têm prioridade sobre o arquivo.
"""

from __future__ import annotations

import os
from pathlib import Path


def carregar_env(caminho: Path = Path(".env")) -> None:
    if not caminho.is_file():
        return
    for linha in caminho.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        chave, valor = linha.split("=", 1)
        os.environ.setdefault(chave.strip(), valor.strip().strip('"').strip("'"))
