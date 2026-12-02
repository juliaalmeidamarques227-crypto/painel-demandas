from datetime import date

import pytest
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import banco
from app.copiar_para_nuvem import copiar
from app.modelos import Demanda, NovoCliente, Pessoa


def test_copia_equipe_demandas_e_novos_clientes(tmp_path):
    origem = f"sqlite:///{tmp_path}/escritorio.db"
    destino = f"sqlite:///{tmp_path}/nuvem.db"
    motor = create_engine(origem)
    banco.Base.metadata.create_all(motor)
    with Session(motor) as s:
        p = Pessoa(nome="Ana", login="ana", senha_hash="x")
        s.add_all([p, Demanda(titulo="Folha", responsavel=p, prazo=date(2026, 12, 5)),
                   NovoCliente(nome="Padaria", mes="2026-12")])
        s.commit()
    assert copiar(origem, destino) == {"pessoas": 1, "demandas": 1, "novos_clientes": 1}
    with Session(create_engine(destino)) as s:
        d = s.scalar(select(Demanda))
        assert d.titulo == "Folha" and d.responsavel.login == "ana" and d.prazo == date(2026, 12, 5)
    with pytest.raises(SystemExit):
        copiar(origem, destino)  # não duplica
