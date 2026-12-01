import pytest
from fastapi.testclient import TestClient
from sqlalchemy.pool import StaticPool

from app import banco, main


@pytest.fixture
def cliente(monkeypatch):
    """Servidor com banco SQLite em memória, novo a cada teste."""
    monkeypatch.setenv("ADMIN_LOGIN", "rodrigo")
    monkeypatch.setenv("ADMIN_SENHA", "senha-admin")
    monkeypatch.setenv("TV_CHAVE", "chave-da-tv")
    monkeypatch.delenv("DEMO", raising=False)
    from sqlalchemy import create_engine
    motor = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    from app import modelos  # noqa: F401
    banco.Base.metadata.create_all(motor)
    banco.FabricaSessao.configure(bind=motor)
    monkeypatch.setattr(banco, "motor", motor)
    with TestClient(main.app) as c:
        yield c


def entrar(cliente, login="rodrigo", senha="senha-admin"):
    r = cliente.post("/api/login", json={"login": login, "senha": senha})
    assert r.status_code == 200, r.text
    return r.json()


@pytest.fixture
def admin(cliente):
    entrar(cliente)
    return cliente


@pytest.fixture
def equipe(admin):
    """Admin logado + duas colaboradoras cadastradas. Devolve {login: id}."""
    ids = {"rodrigo": admin.get("/api/eu").json()["id"]}
    for login, setor in [("ana", "Departamento Pessoal"), ("bia", "Fiscal")]:
        r = admin.post("/api/pessoas", json={"nome": login.title(), "setor": setor,
                                             "login": login, "senha": "senha-" + login})
        assert r.status_code == 201, r.text
        ids[login] = r.json()["id"]
    return ids
