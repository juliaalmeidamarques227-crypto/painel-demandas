from datetime import timedelta

from app.main import agora_local
from conftest import entrar


def test_admin_marca_reuniao_e_ela_aparece_no_mes(admin):
    r = admin.post("/api/reunioes", json={"titulo": " Reunião geral ", "inicio": "2026-12-10T10:00",
                                          "formato": "presencial", "local": "Sala de reunião"})
    assert r.status_code == 201, r.text
    assert r.json()["titulo"] == "Reunião geral" and r.json()["criado_por"] == "Rodrigo"
    dezembro = admin.get("/api/reunioes?mes=2026-12").json()
    assert [x["titulo"] for x in dezembro] == ["Reunião geral"]
    assert admin.get("/api/reunioes?mes=2027-01").json() == []


def test_so_o_admin_cria_edita_e_apaga(cliente, equipe):
    reuniao = cliente.post("/api/reunioes", json={"titulo": "Alinhamento", "inicio": "2026-12-15T16:30"}).json()
    cliente.post("/api/logout")
    entrar(cliente, "ana", "senha-ana")
    assert cliente.get("/api/reunioes?mes=2026-12").status_code == 200  # a equipe vê
    assert cliente.post("/api/reunioes", json={"titulo": "X", "inicio": "2026-12-15T09:00"}).status_code == 403
    assert cliente.put(f"/api/reunioes/{reuniao['id']}",
                       json={"titulo": "X", "inicio": "2026-12-15T09:00"}).status_code == 403
    assert cliente.delete(f"/api/reunioes/{reuniao['id']}").status_code == 403


def test_editar_e_apagar_reuniao(admin):
    r = admin.post("/api/reunioes", json={"titulo": "Fechamento", "inicio": "2026-12-15T16:30"}).json()
    editada = admin.put(f"/api/reunioes/{r['id']}", json={"titulo": "Fechamento da folha",
                        "inicio": "2026-12-15T17:00", "formato": "online", "local": "Google Meet"}).json()
    assert editada["formato"] == "online" and editada["inicio"].startswith("2026-12-15T17:00")
    assert admin.delete(f"/api/reunioes/{r['id']}").status_code == 204
    assert admin.get("/api/reunioes?mes=2026-12").json() == []


def test_formato_so_aceita_presencial_ou_online(admin):
    r = admin.post("/api/reunioes", json={"titulo": "Teste", "inicio": "2026-12-10T10:00", "formato": "talvez"})
    assert r.status_code == 422


def test_proximas_mostra_so_as_que_ainda_vao_acontecer(admin):
    agora = agora_local()
    for titulo, quando in [("Passou", agora - timedelta(hours=2)), ("Amanhã", agora + timedelta(days=1)),
                           ("Daqui a pouco", agora + timedelta(minutes=30))]:
        admin.post("/api/reunioes", json={"titulo": titulo, "inicio": quando.strftime("%Y-%m-%dT%H:%M")})
    proximas = admin.get("/api/reunioes/proximas").json()
    assert [x["titulo"] for x in proximas] == ["Daqui a pouco", "Amanhã"]