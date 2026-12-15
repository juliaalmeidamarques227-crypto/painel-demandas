"""Regras do painel: o que aparece em cada coluna e em que ordem.

- Demandas abertas (a fazer e fazendo) sempre aparecem.
- Demandas feitas aparecem só no dia em que foram concluídas, para a equipe ver o
  que andou sem poluir a TV. O histórico continua no banco.
- Ordem: fazendo primeiro, depois atrasadas, depois por prioridade e prazo.
"""

from __future__ import annotations

import os
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from .esquemas import Coluna, DemandaSaida, Painel, PessoaSaida
from .modelos import Demanda, Pessoa, Status

PESO_PRIORIDADE = {"urgente": 0, "alta": 1, "normal": 2, "baixa": 3}
PESO_STATUS = {Status.FAZENDO: 0, Status.A_FAZER: 1, Status.FEITO: 2}


def fuso() -> ZoneInfo:
    return ZoneInfo(os.environ.get("FUSO_HORARIO", "America/Sao_Paulo"))


def hoje_local(agora_utc: datetime | None = None) -> date:
    agora_utc = agora_utc or datetime.now(timezone.utc)
    return agora_utc.astimezone(fuso()).date()


def inicio_do_dia_utc(dia: date) -> datetime:
    """Meia-noite do dia local, convertida para UTC sem fuso (como fica no banco)."""
    local = datetime(dia.year, dia.month, dia.day, tzinfo=fuso())
    return local.astimezone(timezone.utc).replace(tzinfo=None)


def esta_atrasada(d: Demanda, hoje: date) -> bool:
    return d.status != Status.FEITO and d.prazo is not None and d.prazo < hoje


def para_saida(d: Demanda, hoje: date) -> DemandaSaida:
    saida = DemandaSaida.model_validate(d)
    saida.atrasada = esta_atrasada(d, hoje)
    return saida


def chave_ordem(d: Demanda, hoje: date):
    return (
        d.status == Status.FEITO,  # feitas sempre no fim da coluna
        d.posicao is not None,  # demanda nova (ainda sem lugar) aparece em cima
        d.posicao or 0,  # depois, na ordem que a pessoa arrastou
        PESO_STATUS[Status(d.status)],
        0 if esta_atrasada(d, hoje) else 1,
        PESO_PRIORIDADE.get(d.prioridade, 2),
        d.prazo or date.max,
        d.id,
        
    )


def montar_painel(sessao: Session, agora_utc: datetime | None = None) -> Painel:
    agora_utc = agora_utc or datetime.now(timezone.utc)
    hoje = hoje_local(agora_utc)
    inicio = inicio_do_dia_utc(hoje)

    pessoas = sessao.scalars(
        select(Pessoa).where(Pessoa.ativo, Pessoa.no_painel).order_by(Pessoa.ordem, Pessoa.nome)
    ).all()
    demandas = sessao.scalars(
        select(Demanda).where(
            or_(Demanda.status != Status.FEITO, Demanda.concluido_em >= inicio)
        )
    ).all()

    por_pessoa: dict[int, list[Demanda]] = {}
    for d in demandas:
        por_pessoa.setdefault(d.responsavel_id, []).append(d)

    colunas = []
    for p in pessoas:
        lista = sorted(por_pessoa.get(p.id, []), key=lambda d: chave_ordem(d, hoje))
        colunas.append(Coluna(
            pessoa=PessoaSaida.model_validate(p),
            demandas=[para_saida(d, hoje) for d in lista],
            abertas=sum(d.status != Status.FEITO for d in lista),
            atrasadas=sum(esta_atrasada(d, hoje) for d in lista),
            feitas_hoje=sum(d.status == Status.FEITO for d in lista),
        ))
    return Painel(gerado_em=agora_utc.replace(tzinfo=None), hoje=hoje, colunas=colunas)
