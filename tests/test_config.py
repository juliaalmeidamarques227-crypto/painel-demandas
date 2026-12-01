import os

from app.config import carregar_env


def test_le_o_env_sem_sobrescrever_o_sistema(tmp_path, monkeypatch):
    arquivo = tmp_path / ".env"
    arquivo.write_text("# comentário\nTV_CHAVE=do-arquivo\nADMIN_LOGIN='rodrigo'\nVAZIA=\n", encoding="utf-8")
    monkeypatch.setenv("TV_CHAVE", "do-sistema")
    monkeypatch.delenv("ADMIN_LOGIN", raising=False)
    monkeypatch.delenv("VAZIA", raising=False)
    carregar_env(arquivo)
    assert os.environ["TV_CHAVE"] == "do-sistema"
    assert os.environ["ADMIN_LOGIN"] == "rodrigo"
    monkeypatch.delenv("ADMIN_LOGIN"); monkeypatch.delenv("VAZIA")
