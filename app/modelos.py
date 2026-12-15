"""Tabelas do banco: quem trabalha no escritório e as demandas de cada um."""

from __future__ import annotations

from datetime import date, datetime, timezone
from enum import StrEnum

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .banco import Base


def agora() -> datetime:
    """Hora atual em UTC, sem fuso (o SQLite não guarda fuso)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class Status(StrEnum):
    A_FAZER = "a_fazer"
    FAZENDO = "fazendo"
    FEITO = "feito"


class Prioridade(StrEnum):
    BAIXA = "baixa"
    NORMAL = "normal"
    ALTA = "alta"
    URGENTE = "urgente"


class Pessoa(Base):
    """Colaborador do escritório. Cada pessoa com `no_painel` vira uma coluna na TV."""

    __tablename__ = "pessoas"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(60))
    setor: Mapped[str] = mapped_column(String(60), default="")
    login: Mapped[str] = mapped_column(String(40), unique=True, index=True)
    senha_hash: Mapped[str] = mapped_column(String(200))
    admin: Mapped[bool] = mapped_column(Boolean, default=False)
    cor: Mapped[str] = mapped_column(String(7), default="#1F5F70")
    ordem: Mapped[int] = mapped_column(Integer, default=0)
    no_painel: Mapped[bool] = mapped_column(Boolean, default=True)
    ativo: Mapped[bool] = mapped_column(Boolean, default=True)

    demandas: Mapped[list[Demanda]] = relationship(back_populates="responsavel")


class Demanda(Base):
    __tablename__ = "demandas"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(120))
    descricao: Mapped[str] = mapped_column(Text, default="")
    cliente: Mapped[str] = mapped_column(String(80), default="")
    responsavel_id: Mapped[int] = mapped_column(ForeignKey("pessoas.id"), index=True)
    prioridade: Mapped[str] = mapped_column(String(10), default=Prioridade.NORMAL)
    status: Mapped[str] = mapped_column(String(10), default=Status.A_FAZER, index=True)
    prazo: Mapped[date | None] = mapped_column(Date, nullable=True)
    criado_por: Mapped[str] = mapped_column(String(60), default="")
    atualizado_por: Mapped[str] = mapped_column(String(60), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)
    atualizado_em: Mapped[datetime] = mapped_column(DateTime, default=agora, onupdate=agora)
    concluido_em: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    posicao: Mapped[int | None] = mapped_column(Integer, nullable=True)  # ordem que a pessoa escolheu arrastando

    responsavel: Mapped[Pessoa] = relationship(back_populates="demandas")


class NovoCliente(Base):
    """Empresa que virou cliente do escritório num mês. Aparece na TV, na tela de boas-vindas."""

    __tablename__ = "novos_clientes"

    id: Mapped[int] = mapped_column(primary_key=True)
    nome: Mapped[str] = mapped_column(String(100))
    mes: Mapped[str] = mapped_column(String(7), index=True)  # "2026-12"
    detalhe: Mapped[str] = mapped_column(String(80), default="")  # ex.: "Abertura de empresa"
    pendente: Mapped[bool] = mapped_column(Boolean, default=False)  # a equipe marca quando falta algo
    criado_por: Mapped[str] = mapped_column(String(60), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)


class Mensagem(Base):
    """Mensagem do chat da equipe. Só quem tem login escreve; as últimas aparecem na TV."""

    __tablename__ = "mensagens"

    id: Mapped[int] = mapped_column(primary_key=True)
    autor_id: Mapped[int] = mapped_column(ForeignKey("pessoas.id"), index=True)
    texto: Mapped[str] = mapped_column(Text)
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora, index=True)

    autor: Mapped[Pessoa] = relationship()
    reacoes: Mapped[list[Reacao]] = relationship(cascade="all, delete-orphan")


EMOJIS_REACAO = ["✅", "❌", "👀"]  # as reações que a tela oferece


class Reacao(Base):
    """Reação de uma pessoa a uma mensagem do chat (ex.: 👍). Cada pessoa reage uma vez com cada emoji."""

    __tablename__ = "reacoes"
    __table_args__ = (UniqueConstraint("mensagem_id", "pessoa_id", "emoji"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    mensagem_id: Mapped[int] = mapped_column(ForeignKey("mensagens.id"), index=True)
    pessoa_id: Mapped[int] = mapped_column(ForeignKey("pessoas.id"))
    emoji: Mapped[str] = mapped_column(String(16))


class Reuniao(Base):
    """Reunião marcada pelo administrador. Aparece na aba Calendário e gera os lembretes."""

    __tablename__ = "reunioes"

    id: Mapped[int] = mapped_column(primary_key=True)
    titulo: Mapped[str] = mapped_column(String(120))
    inicio: Mapped[datetime] = mapped_column(DateTime, index=True)  # dia e hora, no horário de Brasília
    formato: Mapped[str] = mapped_column(String(10), default="presencial")  # "presencial" ou "online"
    local: Mapped[str] = mapped_column(String(300), default="")  # sala ou link da reunião
    observacao: Mapped[str] = mapped_column(Text, default="")
    criado_por: Mapped[str] = mapped_column(String(60), default="")
    criado_em: Mapped[datetime] = mapped_column(DateTime, default=agora)