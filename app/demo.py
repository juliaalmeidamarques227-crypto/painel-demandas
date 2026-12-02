"""Dados de exemplo para demonstração (DEMO=1). Só roda com o banco vazio.

Os nomes são fictícios. A senha de todos na demonstração é "demo123".
"""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .modelos import Demanda, NovoCliente, Pessoa, Status, agora
from .painel import hoje_local
from .seguranca import gerar_hash

EQUIPE = [
    # nome, setor, login, cor, admin
    ("Rodrigo", "Diretoria", "rodrigo", "#0B3A4A", True),
    ("Ana", "Departamento Pessoal", "ana", "#1F7A8C", False),
    ("Bruno", "Fiscal", "bruno", "#C0392B", False),
    ("Carla", "Contábil", "carla", "#7D3C98", False),
    ("Diego", "Societário", "diego", "#D68910", False),
]

DEMANDAS = [
    # login, título, cliente, prioridade, status, dias até o prazo
    ("rodrigo", "Reunião de planejamento tributário", "Padaria Pão Dourado", "alta", "a_fazer", 2),
    ("rodrigo", "Revisar proposta de honorários", "Clínica Bem Viver", "normal", "fazendo", 4),
    ("ana", "Fechar folha de novembro", "Mercado Bom Preço", "urgente", "fazendo", 0),
    ("ana", "Enviar eSocial S-1200", "Mercado Bom Preço", "alta", "a_fazer", 1),
    ("ana", "Calcular rescisão do João", "Auto Peças Silva", "alta", "a_fazer", -1),
    ("ana", "Admissão de 2 funcionários", "Clínica Bem Viver", "normal", "feito", 0),
    ("bruno", "Apurar Simples Nacional", "Padaria Pão Dourado", "alta", "a_fazer", 3),
    ("bruno", "Entregar EFD-Reinf", "Auto Peças Silva", "urgente", "a_fazer", -2),
    ("bruno", "Emitir guias de ICMS", "Mercado Bom Preço", "normal", "fazendo", 5),
    ("carla", "Conciliação bancária de outubro", "Clínica Bem Viver", "normal", "fazendo", 6),
    ("carla", "Balancete trimestral", "Auto Peças Silva", "alta", "a_fazer", 8),
    ("carla", "Lançar notas de entrada", "Padaria Pão Dourado", "baixa", "feito", 0),
    ("diego", "Alteração contratual (novo sócio)", "Clínica Bem Viver", "alta", "a_fazer", 7),
    ("diego", "Renovar alvará de funcionamento", "Mercado Bom Preço", "urgente", "a_fazer", 1),
]

NOVOS_CLIENTES = [
    ("Pet Shop Amigo Fiel", "Abertura de empresa"),
    ("Studio Bella Forma", "Troca de contador"),
    ("Construtora Horizonte", ""),
]


def popular(sessao: Session) -> None:
    if sessao.scalar(select(func.count(Pessoa.id))):
        return
    senha = gerar_hash("demo123")
    pessoas = {}
    for ordem, (nome, setor, login, cor, admin) in enumerate(EQUIPE):
        pessoas[login] = Pessoa(nome=nome, setor=setor, login=login, senha_hash=senha,
                                cor=cor, admin=admin, ordem=ordem)
    sessao.add_all(pessoas.values())
    hoje = hoje_local()
    for login, titulo, cliente, prioridade, status, dias in DEMANDAS:
        sessao.add(Demanda(
            titulo=titulo, cliente=cliente, prioridade=prioridade, status=status,
            prazo=hoje + timedelta(days=dias), responsavel=pessoas[login],
            criado_por="Rodrigo", atualizado_por=pessoas[login].nome,
            concluido_em=agora() if status == Status.FEITO else None,
        ))
    mes = hoje.strftime("%Y-%m")
    for nome, detalhe in NOVOS_CLIENTES:
        sessao.add(NovoCliente(nome=nome, detalhe=detalhe, mes=mes, criado_por="Rodrigo"))
    sessao.commit()
