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