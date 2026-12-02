from app.painel import hoje_local
from conftest import entrar


def test_colaborador_cadastra_cliente_e_tv_ve_no_mes_atual(cliente, equipe):
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    mes = hoje_local().strftime("%Y-%m")
    r = cliente.post("/api/novos-clientes", json={"nome": " Padaria Pão Dourado ", "mes": mes,
                                                   "detalhe": "Abertura de empresa"})
    assert r.status_code == 201, r.text
    assert r.json()["nome"] == "Padaria Pão Dourado" and r.json()["criado_por"] == "Ana"
    cliente.post("/api/logout")
    tv = cliente.get("/api/novos-clientes?chave=chave-da-tv").json()
    assert tv["mes"] == mes
    assert [c["nome"] for c in tv["clientes"]] == ["Padaria Pão Dourado"]


def test_cada_mes_tem_a_sua_lista(admin):
    admin.post("/api/novos-clientes", json={"nome": "Clínica", "mes": "2026-11"})
    admin.post("/api/novos-clientes", json={"nome": "Mercado", "mes": "2026-12"})
    nov = admin.get("/api/novos-clientes?mes=2026-11").json()["clientes"]
    assert [c["nome"] for c in nov] == ["Clínica"]


def test_editar_e_excluir_cliente(admin):
    c = admin.post("/api/novos-clientes", json={"nome": "Mercadoo", "mes": "2026-12"}).json()
    r = admin.patch(f"/api/novos-clientes/{c['id']}", json={"nome": "Mercado"})
    assert r.json()["nome"] == "Mercado"
    assert admin.delete(f"/api/novos-clientes/{c['id']}").status_code == 204
    assert admin.get("/api/novos-clientes?mes=2026-12").json()["clientes"] == []


def test_sem_login_nem_chave_nao_ve_e_nao_cadastra(cliente):
    assert cliente.get("/api/novos-clientes").status_code == 401
    assert cliente.get("/api/novos-clientes?chave=errada").status_code == 401
    assert cliente.post("/api/novos-clientes", json={"nome": "X", "mes": "2026-12"}).status_code == 401


def test_mes_invalido_e_recusado(admin):
    assert admin.post("/api/novos-clientes", json={"nome": "X", "mes": "2026-13"}).status_code == 422
