from datetime import datetime, timedelta, timezone

from app import banco
from app.modelos import Demanda
from app.painel import hoje_local, montar_painel
from conftest import entrar


def criar(http, responsavel_id, **extra):
    dados = {"titulo": "Fechar folha", "responsavel_id": responsavel_id, **extra}
    r = http.post("/api/demandas", json=dados)
    assert r.status_code == 201, r.text
    return r.json()


def coluna(painel, pessoa_id):
    return next(c for c in painel["colunas"] if c["pessoa"]["id"] == pessoa_id)


def test_colaborador_cria_demanda_para_colega_e_fica_registrado(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    d = criar(cliente, equipe["bia"], cliente="Padaria", prioridade="alta")
    assert d["criado_por"] == "Ana" and d["status"] == "a_fazer"
    painel = cliente.get("/api/painel").json()
    assert [x["titulo"] for x in coluna(painel, equipe["bia"])["demandas"]] == ["Fechar folha"]


def test_dar_check_marca_feito_e_desmarcar_reabre(admin, equipe):
    d = criar(admin, equipe["ana"])
    feito = admin.patch(f"/api/demandas/{d['id']}", json={"status": "feito"}).json()
    assert feito["status"] == "feito" and feito["concluido_em"]
    reaberto = admin.patch(f"/api/demandas/{d['id']}", json={"status": "a_fazer"}).json()
    assert reaberto["concluido_em"] is None


def test_editar_muda_so_o_que_foi_enviado(admin, equipe):
    d = criar(admin, equipe["ana"], cliente="Mercado", prioridade="urgente")
    novo = admin.patch(f"/api/demandas/{d['id']}", json={"titulo": "Fechar folha de dezembro"}).json()
    assert novo["titulo"] == "Fechar folha de dezembro"
    assert novo["cliente"] == "Mercado" and novo["prioridade"] == "urgente"


def test_passar_demanda_para_outra_pessoa(admin, equipe):
    d = criar(admin, equipe["ana"])
    admin.patch(f"/api/demandas/{d['id']}", json={"responsavel_id": equipe["bia"]})
    painel = admin.get("/api/painel").json()
    assert coluna(painel, equipe["ana"])["abertas"] == 0
    assert coluna(painel, equipe["bia"])["abertas"] == 1


def test_responsavel_inexistente_e_recusado(admin, equipe):
    r = admin.post("/api/demandas", json={"titulo": "x", "responsavel_id": 999})
    assert r.status_code == 422


def test_cada_um_exclui_do_proprio_quadro_e_admin_de_todos(cliente, equipe):
    da_ana = criar(cliente, equipe["ana"])
    da_bia = criar(cliente, equipe["bia"])
    outra_da_bia = criar(cliente, equipe["bia"])
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    assert cliente.delete(f"/api/demandas/{da_bia['id']}").status_code == 403
    assert cliente.delete(f"/api/demandas/{da_ana['id']}").status_code == 204
    cliente.post("/api/logout")
    entrar(cliente)
    assert cliente.delete(f"/api/demandas/{outra_da_bia['id']}").status_code == 204


def test_painel_ordena_fazendo_atrasada_e_prioridade(admin, equipe):
    hoje = hoje_local()
    criar(admin, equipe["ana"], titulo="baixa", prioridade="baixa")
    criar(admin, equipe["ana"], titulo="urgente", prioridade="urgente")
    criar(admin, equipe["ana"], titulo="atrasada", prazo=str(hoje - timedelta(days=3)))
    criar(admin, equipe["ana"], titulo="fazendo", status="fazendo")
    c = coluna(admin.get("/api/painel").json(), equipe["ana"])
    assert [d["titulo"] for d in c["demandas"]] == ["fazendo", "atrasada", "urgente", "baixa"]
    assert c["atrasadas"] == 1 and c["abertas"] == 4


def test_feita_aparece_so_no_dia_da_conclusao(admin, equipe):
    d = criar(admin, equipe["ana"])
    admin.patch(f"/api/demandas/{d['id']}", json={"status": "feito"})
    assert coluna(admin.get("/api/painel").json(), equipe["ana"])["feitas_hoje"] == 1

    with banco.FabricaSessao() as sessao:
        amanha = datetime.now(timezone.utc) + timedelta(days=1)
        painel = montar_painel(sessao, agora_utc=amanha)
        c = next(c for c in painel.colunas if c.pessoa.id == equipe["ana"])
        assert c.demandas == []
        # continua no histórico
        assert sessao.get(Demanda, d["id"]) is not None
    assert len(admin.get("/api/demandas?status_=feito").json()) == 1


def test_quem_nao_aparece_na_tv_nao_vira_coluna(admin, equipe):
    admin.patch(f"/api/pessoas/{equipe['rodrigo']}", json={"no_painel": False})
    nomes = [c["pessoa"]["nome"] for c in admin.get("/api/painel").json()["colunas"]]
    assert nomes == ["Ana", "Bia"]


def test_ordem_das_colunas_segue_o_cadastro(admin, equipe):
    admin.patch(f"/api/pessoas/{equipe['bia']}", json={"ordem": -1})
    nomes = [c["pessoa"]["nome"] for c in admin.get("/api/painel").json()["colunas"]]
    assert nomes[0] == "Bia"


def test_arrastar_muda_a_ordem_da_coluna(admin, equipe):
    a = criar(admin, equipe["ana"], titulo="A")
    b = criar(admin, equipe["ana"], titulo="B")
    c = criar(admin, equipe["ana"], titulo="C")
    r = admin.put("/api/demandas/ordem", json={"ids": [c["id"], a["id"], b["id"]]})
    assert r.status_code == 204
    criar(admin, equipe["ana"], titulo="Nova")
    painel = admin.get("/api/painel").json()
    assert [x["titulo"] for x in coluna(painel, equipe["ana"])["demandas"]] == ["Nova", "C", "A", "B"]
