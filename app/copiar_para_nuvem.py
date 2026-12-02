"""Copia tudo do banco do escritório (dados/demandas.db) para o banco na nuvem (Neon).

Uso, no computador do sistema, com o sistema desligado:
    .venv\\Scripts\\python -m app.copiar_para_nuvem "postgresql://..."

Só copia para um banco novo, sem ninguém cadastrado, para não duplicar nada.
"""

from __future__ import annotations

import sys

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from . import banco
from .modelos import Demanda, NovoCliente, Pessoa

TABELAS = [Pessoa, Demanda, NovoCliente]  # nesta ordem: demandas dependem das pessoas


def copiar(url_origem: str, url_destino: str) -> dict[str, int]:
    origem = banco.criar_motor(url_origem)
    destino = banco.criar_motor(url_destino)
    banco.Base.metadata.create_all(origem)
    banco.Base.metadata.create_all(destino)
    with Session(origem) as de, Session(destino) as para:
        if para.scalar(select(func.count(Pessoa.id))):
            raise SystemExit("O banco da nuvem já tem gente cadastrada. Nada foi copiado.")
        copiados = {}
        for modelo in TABELAS:
            colunas = [c.key for c in modelo.__table__.columns]
            linhas = [{c: getattr(obj, c) for c in colunas} for obj in de.scalars(select(modelo))]
            if linhas:
                para.execute(modelo.__table__.insert(), linhas)
            copiados[modelo.__tablename__] = len(linhas)
        para.commit()
        # No PostgreSQL, o contador de ids precisa continuar depois do maior id copiado
        if destino.dialect.name == "postgresql":
            for modelo in TABELAS:
                t = modelo.__tablename__
                para.execute(text(
                    f"SELECT setval(pg_get_serial_sequence('{t}', 'id'), "
                    f"COALESCE((SELECT MAX(id) FROM {t}), 1))"))
            para.commit()
    return copiados


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    url = sys.argv[1].strip()
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            url = "postgresql+psycopg://" + url[len(prefixo):]
    resultado = copiar("sqlite:///dados/demandas.db", url)
    print("Copiado para a nuvem:", ", ".join(f"{n} {t}" for t, n in resultado.items()))
