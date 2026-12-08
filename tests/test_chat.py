"""Testes do chat da equipe: quem pode ler, escrever e apagar, e a limpeza dos 90 dias."""

from datetime import timedelta

from app import banco
from app.modelos import Mensagem, agora
from conftest import entrar


def test_sem_login_nao_le_nem_escreve(cliente):
    assert cliente.get("/api/chat").status_code == 401
    assert cliente.post("/api/chat", json={"texto": "oi"}).status_code == 401


def test_colaboradora_envia_e_le_mensagem(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    r = cliente.post("/api/chat", json={"texto": "  Bom dia, pessoal!  "})
    assert r.status_code == 201, r.text
    m = r.json()
    assert m["texto"] == "Bom dia, pessoal!"  # tira os espaços das pontas
    assert m["autor_nome"] == "Ana" and m["autor_id"] == equipe["ana"]
    assert [x["texto"] for x in cliente.get("/api/chat").json()] == ["Bom dia, pessoal!"]


def test_mensagem_vazia_ou_gigante_e_recusada(admin):
    assert admin.post("/api/chat", json={"texto": "   "}).status_code == 422
    assert admin.post("/api/chat", json={"texto": "a" * 1001}).status_code == 422


def test_tv_le_com_a_chave_e_so_as_novas(cliente, equipe):
    primeira = cliente.post("/api/chat", json={"texto": "primeira"}).json()
    cliente.post("/api/chat", json={"texto": "segunda"})
    cliente.post("/api/logout")
    tv = cliente.get("/api/chat?chave=chave-da-tv").json()
    assert [m["texto"] for m in tv] == ["primeira", "segunda"]
    novas = cliente.get(f"/api/chat?chave=chave-da-tv&depois={primeira['id']}").json()
    assert [m["texto"] for m in novas] == ["segunda"]
    assert cliente.get("/api/chat?chave=chave-errada").status_code == 401


def test_so_quem_escreveu_ou_o_admin_apaga(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    m = cliente.post("/api/chat", json={"texto": "mensagem da Ana"}).json()
    cliente.post("/api/logout")
    entrar(cliente, "bia", "senha-bia")
    assert cliente.delete(f"/api/chat/{m['id']}").status_code == 403
    cliente.post("/api/logout")
    entrar(cliente)  # administrador
    assert cliente.delete(f"/api/chat/{m['id']}").status_code == 204
    assert cliente.get("/api/chat").json() == []


def test_mensagens_com_mais_de_90_dias_somem(admin):
    eu = admin.get("/api/eu").json()["id"]
    with banco.FabricaSessao() as sessao:
        sessao.add(Mensagem(autor_id=eu, texto="velha", criado_em=agora() - timedelta(days=91)))
        sessao.add(Mensagem(autor_id=eu, texto="recente", criado_em=agora() - timedelta(days=89)))
        sessao.commit()
    admin.post("/api/chat", json={"texto": "nova"})  # enviar dispara a limpeza
    assert [m["texto"] for m in admin.get("/api/chat").json()] == ["recente", "nova"]


def test_reagir_liga_e_desliga(cliente, equipe):
    m = cliente.post("/api/chat", json={"texto": "Guias enviadas"}).json()
    r = cliente.post(f"/api/chat/{m['id']}/reacoes", json={"emoji": "✅"})
    assert r.status_code == 200, r.text
    assert r.json()["reacoes"] == {"✅": [equipe["rodrigo"]]}
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    cliente.post(f"/api/chat/{m['id']}/reacoes", json={"emoji": "✅"})
    assert cliente.get("/api/chat").json()[0]["reacoes"] == {"✅": [equipe["rodrigo"], equipe["ana"]]}
    # clicar de novo tira a reação da Ana
    r = cliente.post(f"/api/chat/{m['id']}/reacoes", json={"emoji": "✅"})
    assert r.json()["reacoes"] == {"✅": [equipe["rodrigo"]]}


def test_so_reacoes_permitidas(admin):
    m = admin.post("/api/chat", json={"texto": "oi"}).json()
    assert admin.post(f"/api/chat/{m['id']}/reacoes", json={"emoji": "💩"}).status_code == 422


def test_apagar_mensagem_leva_as_reacoes_junto(admin):
    m = admin.post("/api/chat", json={"texto": "oi"}).json()
    admin.post(f"/api/chat/{m['id']}/reacoes", json={"emoji": "👀"})
    assert admin.delete(f"/api/chat/{m['id']}").status_code == 204
    from app.modelos import Reacao
    with banco.FabricaSessao() as sessao:
        assert sessao.query(Reacao).count() == 0


def test_paginas_nao_ficam_guardadas_no_navegador(cliente):
    assert cliente.get("/").headers["cache-control"] == "no-cache"
    assert cliente.get("/tv?chave=chave-da-tv").headers["cache-control"] == "no-cache"
