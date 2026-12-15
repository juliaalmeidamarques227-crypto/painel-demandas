"""Formato dos dados que entram e saem da API (validados pelo FastAPI)."""

from __future__ import annotations

from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from .modelos import Prioridade, Status

COR = r"^#[0-9A-Fa-f]{6}$"


class Login(BaseModel):
    login: str = Field(min_length=1, max_length=40)
    senha: str = Field(min_length=1, max_length=200)


class TrocaSenha(BaseModel):
    senha_atual: str = Field(min_length=1, max_length=200)
    senha_nova: str = Field(min_length=6, max_length=200)


class DemandaEntrada(BaseModel):
    titulo: str = Field(min_length=1, max_length=120)
    descricao: str = Field("", max_length=2000)
    cliente: str = Field("", max_length=80)
    responsavel_id: int
    prioridade: Prioridade = Prioridade.NORMAL
    status: Status = Status.A_FAZER
    prazo: date | None = None


class DemandaAlteracao(BaseModel):
    """Tudo opcional: só muda o que vier preenchido."""

    titulo: str | None = Field(None, min_length=1, max_length=120)
    descricao: str | None = Field(None, max_length=2000)
    cliente: str | None = Field(None, max_length=80)
    responsavel_id: int | None = None
    prioridade: Prioridade | None = None
    status: Status | None = None
    prazo: date | None = None


class DemandaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    descricao: str
    cliente: str
    responsavel_id: int
    prioridade: Prioridade
    status: Status
    prazo: date | None
    criado_por: str
    atualizado_por: str
    criado_em: datetime
    atualizado_em: datetime
    concluido_em: datetime | None
    atrasada: bool = False


class PessoaEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=60)
    setor: str = Field("", max_length=60)
    login: str = Field(min_length=2, max_length=40, pattern=r"^[a-z0-9._-]+$")
    senha: str | None = Field(None, min_length=6, max_length=200)
    admin: bool = False
    cor: str = Field("#1F5F70", pattern=COR)
    ordem: int = 0
    no_painel: bool = True
    ativo: bool = True


class PessoaAlteracao(BaseModel):
    nome: str | None = Field(None, min_length=1, max_length=60)
    setor: str | None = Field(None, max_length=60)
    senha: str | None = Field(None, min_length=6, max_length=200)
    admin: bool | None = None
    cor: str | None = Field(None, pattern=COR)
    ordem: int | None = None
    no_painel: bool | None = None
    ativo: bool | None = None


class PessoaSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    setor: str
    login: str
    admin: bool
    cor: str
    ordem: int
    no_painel: bool
    ativo: bool


class Coluna(BaseModel):
    """Uma coluna do painel: a pessoa e as demandas dela."""

    pessoa: PessoaSaida
    demandas: list[DemandaSaida]
    abertas: int
    atrasadas: int
    feitas_hoje: int


class Painel(BaseModel):
    gerado_em: datetime
    hoje: date
    colunas: list[Coluna]


MES = r"^\d{4}-(0[1-9]|1[0-2])$"


class NovoClienteEntrada(BaseModel):
    nome: str = Field(min_length=1, max_length=100)
    mes: str = Field(pattern=MES)
    detalhe: str = Field("", max_length=80)
    pendente: bool = False


class NovoClienteAlteracao(BaseModel):
    nome: str | None = Field(None, min_length=1, max_length=100)
    mes: str | None = Field(None, pattern=MES)
    detalhe: str | None = Field(None, max_length=80)
    pendente: bool | None = None


class NovoClienteSaida(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    nome: str
    mes: str
    detalhe: str
    pendente: bool
    criado_por: str
    criado_em: datetime


class NovosClientesDoMes(BaseModel):
    mes: str
    clientes: list[NovoClienteSaida]


class MensagemEntrada(BaseModel):
    """O que chega quando alguém envia uma mensagem no chat."""

    texto: str = Field(min_length=1, max_length=1000)


class MensagemSaida(BaseModel):
    """O que o sistema devolve para mostrar uma mensagem na tela ou na TV."""

    id: int
    autor_id: int
    autor_nome: str
    autor_cor: str
    texto: str
    criado_em: datetime
    reacoes: dict[str, list[int]] = {}  # emoji -> números de quem reagiu


class ReacaoEntrada(BaseModel):
    """O emoji clicado. Se a pessoa já tinha reagido com ele, a reação sai (liga/desliga)."""

    emoji: str = Field(min_length=1, max_length=16)

FORMATO = r"^(presencial|online)$"


class ReuniaoEntrada(BaseModel):
    """O que o administrador manda ao criar ou editar uma reunião."""

    titulo: str = Field(min_length=1, max_length=120)
    inicio: datetime
    formato: str = Field("presencial", pattern=FORMATO)
    local: str = Field("", max_length=300)
    observacao: str = Field("", max_length=1000)


class ReuniaoSaida(BaseModel):
    """O que o sistema devolve para mostrar a reunião no calendário."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    titulo: str
    inicio: datetime
    formato: str
    local: str
    observacao: str
    criado_por: str


class OrdemDemandas(BaseModel):
    """Lista com os números das demandas, na ordem em que a pessoa arrumou a coluna."""

    ids: list[int] = Field(max_length=500)