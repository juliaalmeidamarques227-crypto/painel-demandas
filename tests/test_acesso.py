from app import main
from conftest import entrar


def test_admin_inicial_e_criado_pelas_variaveis(cliente):
    eu = entrar(cliente)
    assert eu["login"] == "rodrigo" and eu["admin"] is True


def test_senha_errada_e_recusada(cliente):
    r = cliente.post("/api/login", json={"login": "rodrigo", "senha": "errada"})
    assert r.status_code == 401


def test_sem_login_nao_ve_nada(cliente):
    assert cliente.get("/api/painel").status_code == 401
    assert cliente.post("/api/demandas", json={"titulo": "x", "responsavel_id": 1}).status_code == 401


def test_tv_ve_o_painel_com_a_chave_certa(cliente):
    assert cliente.get("/api/painel?chave=chave-da-tv").status_code == 200
    assert cliente.get("/api/painel?chave=errada").status_code == 401


def test_pagina_da_tv_sem_chave_volta_para_o_login(cliente):
    r = cliente.get("/tv", follow_redirects=False)
    assert r.status_code == 307
    assert cliente.get("/tv?chave=chave-da-tv").status_code == 200


def test_sair_encerra_a_sessao(admin):
    admin.post("/api/logout")
    assert admin.get("/api/eu").status_code == 401


def test_colaborador_nao_gerencia_equipe(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    r = cliente.post("/api/pessoas", json={"nome": "X", "login": "x", "senha": "123456"})
    assert r.status_code == 403


def test_pessoa_inativa_nao_entra(admin, equipe):
    admin.patch(f"/api/pessoas/{equipe['ana']}", json={"ativo": False})
    r = admin.post("/api/login", json={"login": "ana", "senha": "senha-ana"})
    assert r.status_code == 401


def test_admin_nao_tira_o_proprio_acesso(admin, equipe):
    r = admin.patch(f"/api/pessoas/{equipe['rodrigo']}", json={"admin": False})
    assert r.status_code == 422


def test_login_repetido_e_recusado(admin, equipe):
    r = admin.post("/api/pessoas", json={"nome": "Ana 2", "login": "ana", "senha": "123456"})
    assert r.status_code == 409


def test_trocar_a_propria_senha(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    r = cliente.post("/api/minha-senha", json={"senha_atual": "senha-ana", "senha_nova": "nova-senha"})
    assert r.status_code == 200
    cliente.post("/api/logout")
    entrar(cliente, "ana", "nova-senha")


def test_admin_redefine_senha_de_colaborador(admin, equipe):
    admin.patch(f"/api/pessoas/{equipe['bia']}", json={"senha": "redefinida"})
    admin.post("/api/logout")
    entrar(admin, "bia", "redefinida")


def test_link_da_tv_so_para_admin(admin, equipe):
    assert admin.get("/api/tv/link").json()["link"].endswith("/tv?chave=chave-da-tv")
    admin.post("/api/logout")
    entrar(admin, "ana", "senha-ana")
    assert admin.get("/api/tv/link").status_code == 403


def test_link_da_tv_nunca_usa_localhost(admin, monkeypatch):
    monkeypatch.setattr(main, "ip_na_rede", lambda: "192.168.0.15")
    r = admin.get("/api/tv/link", headers={"host": "localhost:8000"}).json()
    assert r["link"] == "http://192.168.0.15:8000/tv?chave=chave-da-tv"
    assert r["sistema"] == "http://192.168.0.15:8000/"


def test_endereco_publico_fixo_tem_prioridade(admin, monkeypatch):
    monkeypatch.setenv("ENDERECO_PUBLICO", "https://painel.exemplo.com.br/")
    r = admin.get("/api/tv/link").json()
    assert r["link"] == "https://painel.exemplo.com.br/tv?chave=chave-da-tv"


def test_admin_cria_demanda_para_qualquer_pessoa(admin, equipe):
    for login in ("ana", "bia"):
        r = admin.post("/api/demandas", json={"titulo": "Conferir guias", "responsavel_id": equipe[login]})
        assert r.status_code == 201 and r.json()["criado_por"] == "Rodrigo"
