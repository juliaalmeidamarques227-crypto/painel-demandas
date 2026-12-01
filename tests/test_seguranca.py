from app.seguranca import conferir_senha, gerar_hash


def test_senha_certa_confere():
    assert conferir_senha("minha senha", gerar_hash("minha senha"))


def test_senha_errada_nao_confere():
    assert not conferir_senha("outra", gerar_hash("minha senha"))


def test_hash_nao_guarda_a_senha_e_muda_a_cada_vez():
    a, b = gerar_hash("segredo123"), gerar_hash("segredo123")
    assert "segredo123" not in a
    assert a != b  # sal aleatório


def test_hash_corrompido_nao_quebra():
    assert not conferir_senha("x", "lixo")
