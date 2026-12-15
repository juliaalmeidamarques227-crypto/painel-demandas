"""Conexão com o banco de dados.

Localmente usa um arquivo SQLite em dados/demandas.db, sem instalar nada.
Em produção, a variável DATABASE_URL aponta para um PostgreSQL (por exemplo, Neon
ou Render). O disco dos planos gratuitos é apagado a cada reinício, então o SQLite
só serve para desenvolvimento.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import Engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker


class Base(DeclarativeBase):
    pass


def url_do_banco() -> str:
    url = os.environ.get("DATABASE_URL", "").strip()
    if not url:
        Path("dados").mkdir(exist_ok=True)
        return "sqlite:///dados/demandas.db"
    # Render e Neon entregam "postgres://..."; o SQLAlchemy precisa saber o driver.
    for prefixo in ("postgres://", "postgresql://"):
        if url.startswith(prefixo):
            return "postgresql+psycopg://" + url[len(prefixo):]
    return url


def criar_motor(url: str | None = None) -> Engine:
    url = url or url_do_banco()
    extras = {"check_same_thread": False} if url.startswith("sqlite") else {}
    # pool_pre_ping reconecta sozinho se o banco gratuito "dormiu"
    return create_engine(url, connect_args=extras, pool_pre_ping=True)


motor: Engine | None = None
FabricaSessao = sessionmaker(autoflush=False, expire_on_commit=False)


def iniciar(url: str | None = None) -> Engine:
    """Cria o motor e as tabelas. Chamado ao subir o servidor (e nos testes)."""
    global motor
    from . import modelos  # noqa: F401  registra as tabelas no Base

    motor = criar_motor(url)
    FabricaSessao.configure(bind=motor)
    Base.metadata.create_all(motor)
    adicionar_colunas_novas(motor)
    return motor


def adicionar_colunas_novas(motor: Engine) -> None:
    """O create_all só cria tabelas que não existem; ele não adiciona colunas novas
    numa tabela que já está no banco (como no Neon). Aqui a gente adiciona na mão."""
    colunas = {c["name"] for c in inspect(motor).get_columns("novos_clientes")}
    if "pendente" not in colunas:
        with motor.begin() as conexao:
            conexao.execute(text("ALTER TABLE novos_clientes ADD COLUMN pendente BOOLEAN NOT NULL DEFAULT FALSE"))
    colunas_demandas = {c["name"] for c in inspect(motor).get_columns("demandas")}
    if "posicao" not in colunas_demandas: 
        with motor.begin() as conexao:
            conexao.execute(text("ALTER TABLE demandas ADD COLUMN posicao INTEGER"))


def obter_sessao() -> Iterator[Session]:
    """Dependência do FastAPI: uma sessão do banco por requisição."""
    with FabricaSessao() as sessao:
        yield sessao
