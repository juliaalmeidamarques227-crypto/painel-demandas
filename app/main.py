"""Servidor web do painel de demandas.

Rodar localmente:  uvicorn app.main:app --reload
Variáveis de ambiente (veja .env.example):
- ADMIN_LOGIN / ADMIN_SENHA: primeiro administrador, criado quando o banco está vazio.
- SECRET_KEY: assina o cookie de login. Sem ela, todos saem do sistema a cada reinício.
- TV_CHAVE: chave do link da TV (/tv?chave=...). A TV vê o painel sem fazer login.
- DATABASE_URL: PostgreSQL em produção. Sem ela, usa SQLite em dados/demandas.db.
- DEMO=1: preenche o banco vazio com uma equipe e demandas de exemplo.
"""

from __future__ import annotations

import logging
import os
import secrets
import socket
from datetime import datetime, timedelta
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request, status
from fastapi.responses import FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import delete, func, select, update
from sqlalchemy.orm import Session, selectinload
from starlette.middleware.sessions import SessionMiddleware

from . import banco
from .config import carregar_env
from .banco import obter_sessao
from .esquemas import (
    MES, DemandaAlteracao, DemandaEntrada, DemandaSaida, Login, MensagemEntrada,
    MensagemSaida, NovoClienteAlteracao, ReacaoEntrada, NovoClienteEntrada, NovoClienteSaida,
    NovosClientesDoMes, OrdemDemandas, Painel,
    PessoaAlteracao, PessoaEntrada, PessoaSaida, ReuniaoEntrada, ReuniaoSaida, TrocaSenha,
)
from .modelos import EMOJIS_REACAO, Demanda, Mensagem, NovoCliente, Pessoa, Reacao, Reuniao, Status, agora
from .painel import fuso, hoje_local, montar_painel, para_saida
from .seguranca import conferir_senha, gerar_hash

carregar_env()  # antes de ler qualquer variável
log = logging.getLogger("painel")
ESTATICOS = Path(__file__).parent / "static"


def criar_admin_inicial(sessao: Session) -> None:
    """Na primeira vez (banco sem ninguém), cria o administrador pelas variáveis de ambiente."""
    if sessao.scalar(select(func.count(Pessoa.id))):
        return
    login = os.environ.get("ADMIN_LOGIN", "rodrigo").strip().lower()
    senha = os.environ.get("ADMIN_SENHA", "")
    if not senha:
        senha = secrets.token_urlsafe(9)
        log.warning("ADMIN_SENHA não definida. Senha provisória de '%s': %s", login, senha)
    sessao.add(Pessoa(nome=os.environ.get("ADMIN_NOME", login.title()), setor="Diretoria",
                      login=login, senha_hash=gerar_hash(senha), admin=True,
                      cor="#0B3A4A", ordem=0))
    sessao.commit()


@asynccontextmanager
async def ciclo_de_vida(_: FastAPI):
    if banco.motor is None:  # os testes já iniciam o banco em memória
        banco.iniciar()
    with banco.FabricaSessao() as sessao:
        if os.environ.get("DEMO") == "1":
            from .demo import popular
            popular(sessao)
        criar_admin_inicial(sessao)
    yield


app = FastAPI(title="Painel de Demandas", lifespan=ciclo_de_vida)
app.add_middleware(
    SessionMiddleware,
    secret_key=os.environ.get("SECRET_KEY") or secrets.token_hex(32),
    session_cookie="painel_sessao",
    max_age=60 * 60 * 24 * 30,  # 30 dias logado no mesmo computador
    same_site="lax",
    https_only=os.environ.get("COOKIE_SEGURO") == "1",
)
app.mount("/static", StaticFiles(directory=ESTATICOS), name="static")


# ---------- quem está usando ----------

def usuario_logado(request: Request, sessao: Session = Depends(obter_sessao)) -> Pessoa:
    pessoa_id = request.session.get("pessoa_id")
    pessoa = sessao.get(Pessoa, pessoa_id) if pessoa_id else None
    if pessoa is None or not pessoa.ativo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Faça login para continuar.")
    return pessoa


def somente_admin(pessoa: Pessoa = Depends(usuario_logado)) -> Pessoa:
    if not pessoa.admin:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Só o administrador pode fazer isso.")
    return pessoa


def chave_tv_valida(chave: str | None) -> bool:
    esperada = os.environ.get("TV_CHAVE", "")
    return bool(esperada and chave and secrets.compare_digest(esperada, chave))


# ---------- páginas ----------

# As páginas sempre conferem com o servidor se há versão nova (senão o navegador e a TV
# continuam mostrando a versão antiga guardada na memória depois de uma atualização)
SEM_CACHE = {"Cache-Control": "no-cache"}


@app.get("/", include_in_schema=False)
def tela_gestao():
    return FileResponse(ESTATICOS / "index.html", headers=SEM_CACHE)


@app.get("/tv", include_in_schema=False)
def tela_tv(request: Request, chave: str | None = None):
    if not chave_tv_valida(chave) and not request.session.get("pessoa_id"):
        return RedirectResponse("/")
    return FileResponse(ESTATICOS / "tv.html", headers=SEM_CACHE)


@app.get("/saude", include_in_schema=False)
def saude():
    return {"ok": True}


# ---------- login ----------

@app.post("/api/login")
def entrar(dados: Login, request: Request, sessao: Session = Depends(obter_sessao)):
    pessoa = sessao.scalar(select(Pessoa).where(Pessoa.login == dados.login.strip().lower()))
    if pessoa is None or not pessoa.ativo or not conferir_senha(dados.senha, pessoa.senha_hash):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Login ou senha incorretos.")
    request.session["pessoa_id"] = pessoa.id
    return PessoaSaida.model_validate(pessoa)


@app.post("/api/logout")
def sair(request: Request):
    request.session.clear()
    return {"ok": True}


@app.get("/api/eu", response_model=PessoaSaida)
def eu(pessoa: Pessoa = Depends(usuario_logado)):
    return pessoa


def ip_na_rede() -> str | None:
    """IP deste computador na rede do escritório (ex.: 192.168.0.15). Não envia nada."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            ip = s.getsockname()[0]
        return None if ip.startswith("127.") else ip
    except OSError:
        return None


def endereco_do_sistema(request: Request) -> str:
    """Endereço que funciona nos outros computadores e na TV.

    Se ENDERECO_PUBLICO estiver definido (ex.: um link fixo de acesso de fora), usa ele.
    Se o administrador abriu o sistema por "localhost", troca pelo IP na rede, porque
    "localhost" na TV aponta para a própria TV.
    """
    fixo = os.environ.get("ENDERECO_PUBLICO", "").strip().rstrip("/")
    if fixo:
        return fixo + "/"
    base = str(request.base_url)
    host = request.url.hostname or ""
    if host in ("localhost", "127.0.0.1", "::1") and (ip := ip_na_rede()):
        base = base.replace(host, ip, 1)
    return base


@app.get("/api/tv/link")
def link_tv(request: Request, _: Pessoa = Depends(somente_admin)):
    base = endereco_do_sistema(request)
    chave = os.environ.get("TV_CHAVE", "")
    if not chave:
        return {"link": None, "sistema": base,
                "aviso": "Defina TV_CHAVE no servidor para a TV abrir sem login."}
    return {"link": base + "tv?chave=" + chave, "sistema": base}


# ---------- painel ----------

@app.get("/api/painel", response_model=Painel)
def ver_painel(request: Request, chave: str | None = None,
               sessao: Session = Depends(obter_sessao)):
    """Usado pela TV (com a chave) e pela tela de gestão (com login)."""
    if not chave_tv_valida(chave):
        usuario_logado(request, sessao)
    return montar_painel(sessao)


# ---------- demandas ----------

def _pessoa_valida(sessao: Session, pessoa_id: int) -> Pessoa:
    pessoa = sessao.get(Pessoa, pessoa_id)
    if pessoa is None or not pessoa.ativo:
        raise HTTPException(422, "Responsável não encontrado.")
    return pessoa


def _aplicar_status(d: Demanda, novo: Status) -> None:
    if novo == Status.FEITO and d.status != Status.FEITO:
        d.concluido_em = agora()
    elif novo != Status.FEITO:
        d.concluido_em = None
    d.status = novo


@app.post("/api/demandas", response_model=DemandaSaida, status_code=201)
def criar_demanda(dados: DemandaEntrada, pessoa: Pessoa = Depends(usuario_logado),
                  sessao: Session = Depends(obter_sessao)):
    _pessoa_valida(sessao, dados.responsavel_id)
    d = Demanda(**dados.model_dump(exclude={"status"}), status=Status.A_FAZER,
                criado_por=pessoa.nome, atualizado_por=pessoa.nome)
    _aplicar_status(d, dados.status)
    sessao.add(d)
    sessao.commit()
    return para_saida(d, hoje_local())


@app.get("/api/demandas", response_model=list[DemandaSaida])
def listar_demandas(responsavel_id: int | None = None, status_: Status | None = None,
                    limite: int = 200, _: Pessoa = Depends(usuario_logado),
                    sessao: Session = Depends(obter_sessao)):
    """Histórico completo, inclusive feitas de outros dias."""
    consulta = select(Demanda).order_by(Demanda.atualizado_em.desc()).limit(min(limite, 1000))
    if responsavel_id:
        consulta = consulta.where(Demanda.responsavel_id == responsavel_id)
    if status_:
        consulta = consulta.where(Demanda.status == status_)
    hoje = hoje_local()
    return [para_saida(d, hoje) for d in sessao.scalars(consulta)]


def _buscar(sessao: Session, demanda_id: int) -> Demanda:
    d = sessao.get(Demanda, demanda_id)
    if d is None:
        raise HTTPException(404, "Demanda não encontrada.")
    return d


@app.patch("/api/demandas/{demanda_id}", response_model=DemandaSaida)
def alterar_demanda(demanda_id: int, dados: DemandaAlteracao,
                    pessoa: Pessoa = Depends(usuario_logado),
                    sessao: Session = Depends(obter_sessao)):
    d = _buscar(sessao, demanda_id)
    mudancas = dados.model_dump(exclude_unset=True)
    if "responsavel_id" in mudancas:
        _pessoa_valida(sessao, mudancas["responsavel_id"])
    if "status" in mudancas:
        _aplicar_status(d, mudancas.pop("status"))
    for campo, valor in mudancas.items():
        setattr(d, campo, valor)
    d.atualizado_por = pessoa.nome
    d.atualizado_em = agora()
    sessao.commit()
    return para_saida(d, hoje_local())


@app.delete("/api/demandas/{demanda_id}", status_code=204)
def apagar_demanda(demanda_id: int, pessoa: Pessoa = Depends(usuario_logado),
                   sessao: Session = Depends(obter_sessao)):
    """Cada pessoa exclui as demandas do próprio quadro; o administrador, de todos."""
    d = _buscar(sessao, demanda_id)
    if not pessoa.admin and d.responsavel_id != pessoa.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Só quem é responsável pela demanda (ou o administrador) pode excluir.")
    sessao.delete(d)
    sessao.commit()


@app.put("/api/demandas/ordem", status_code=204)
def ordenar_demandas(dados: OrdemDemandas, _: Pessoa = Depends(usuario_logado), sessao: Session = Depends(obter_sessao)):
    """Guarda a ordem dos cartões que a pessoa arrastou na coluna."""
    for posicao, demanda_id in enumerate(dados.ids):
        # atualizado_em fica igual: arrumar a ordem não conta como editar a demanda
        sessao.execute(update(Demanda).where(Demanda.id == demanda_id).values(posicao=posicao, atualizado_em=Demanda.atualizado_em))
    sessao.commit()


# ---------- equipe ----------

@app.get("/api/pessoas", response_model=list[PessoaSaida])
def listar_pessoas(_: Pessoa = Depends(usuario_logado), sessao: Session = Depends(obter_sessao)):
    return sessao.scalars(select(Pessoa).order_by(Pessoa.ordem, Pessoa.nome)).all()


@app.post("/api/pessoas", response_model=PessoaSaida, status_code=201)
def criar_pessoa(dados: PessoaEntrada, _: Pessoa = Depends(somente_admin),
                 sessao: Session = Depends(obter_sessao)):
    if not dados.senha:
        raise HTTPException(422, "Informe uma senha inicial (mínimo 6 caracteres).")
    if sessao.scalar(select(Pessoa).where(Pessoa.login == dados.login)):
        raise HTTPException(409, "Já existe alguém com esse login.")
    p = Pessoa(**dados.model_dump(exclude={"senha"}), senha_hash=gerar_hash(dados.senha))
    sessao.add(p)
    sessao.commit()
    return p


@app.patch("/api/pessoas/{pessoa_id}", response_model=PessoaSaida)
def alterar_pessoa(pessoa_id: int, dados: PessoaAlteracao, admin: Pessoa = Depends(somente_admin),
                   sessao: Session = Depends(obter_sessao)):
    p = sessao.get(Pessoa, pessoa_id)
    if p is None:
        raise HTTPException(404, "Pessoa não encontrada.")
    mudancas = dados.model_dump(exclude_unset=True)
    if p.id == admin.id and (mudancas.get("admin") is False or mudancas.get("ativo") is False):
        raise HTTPException(422, "Você não pode tirar o seu próprio acesso de administrador.")
    if senha := mudancas.pop("senha", None):
        p.senha_hash = gerar_hash(senha)
    for campo, valor in mudancas.items():
        setattr(p, campo, valor)
    sessao.commit()
    return p


@app.post("/api/minha-senha")
def trocar_minha_senha(dados: TrocaSenha, pessoa: Pessoa = Depends(usuario_logado),
                       sessao: Session = Depends(obter_sessao)):
    if not conferir_senha(dados.senha_atual, pessoa.senha_hash):
        raise HTTPException(422, "Senha atual incorreta.")
    pessoa.senha_hash = gerar_hash(dados.senha_nova)
    sessao.commit()
    return {"ok": True}


# ---------- novos clientes do mês ----------

@app.get("/api/novos-clientes", response_model=NovosClientesDoMes)
def listar_novos_clientes(request: Request, mes: str | None = Query(None, pattern=MES),
                          chave: str | None = None, sessao: Session = Depends(obter_sessao)):
    """Clientes que entraram no mês (padrão: o mês atual). A TV usa com a chave."""
    if not chave_tv_valida(chave):
        usuario_logado(request, sessao)
    mes = mes or hoje_local().strftime("%Y-%m")
    clientes = sessao.scalars(
        select(NovoCliente).where(NovoCliente.mes == mes).order_by(NovoCliente.criado_em, NovoCliente.id)
    ).all()
    return NovosClientesDoMes(mes=mes, clientes=clientes)


def _buscar_novo_cliente(sessao: Session, cliente_id: int) -> NovoCliente:
    c = sessao.get(NovoCliente, cliente_id)
    if c is None:
        raise HTTPException(404, "Cliente não encontrado.")
    return c


@app.post("/api/novos-clientes", response_model=NovoClienteSaida, status_code=201)
def criar_novo_cliente(dados: NovoClienteEntrada, pessoa: Pessoa = Depends(usuario_logado),
                       sessao: Session = Depends(obter_sessao)):
    c = NovoCliente(nome=dados.nome.strip(), mes=dados.mes, detalhe=dados.detalhe.strip(),
                    pendente=dados.pendente, criado_por=pessoa.nome)
    sessao.add(c)
    sessao.commit()
    return c


@app.patch("/api/novos-clientes/{cliente_id}", response_model=NovoClienteSaida)
def alterar_novo_cliente(cliente_id: int, dados: NovoClienteAlteracao,
                         _: Pessoa = Depends(usuario_logado),
                         sessao: Session = Depends(obter_sessao)):
    c = _buscar_novo_cliente(sessao, cliente_id)
    for campo, valor in dados.model_dump(exclude_unset=True).items():
        if valor is not None:
            setattr(c, campo, valor.strip() if isinstance(valor, str) else valor)
    sessao.commit()
    return c


@app.delete("/api/novos-clientes/{cliente_id}", status_code=204)
def apagar_novo_cliente(cliente_id: int, _: Pessoa = Depends(usuario_logado),
                        sessao: Session = Depends(obter_sessao)):
    sessao.delete(_buscar_novo_cliente(sessao, cliente_id))
    sessao.commit()


# ---------- chat da equipe ----------

DIAS_DO_CHAT = 90  # mensagens mais velhas que isso são apagadas sozinhas


def apagar_mensagens_antigas(sessao: Session) -> None:
    """Apaga as mensagens com mais de 90 dias, para o banco gratuito não encher."""
    limite = agora() - timedelta(days=DIAS_DO_CHAT)
    antigas = select(Mensagem.id).where(Mensagem.criado_em < limite)
    sessao.execute(delete(Reacao).where(Reacao.mensagem_id.in_(antigas)))  # as reações saem junto
    sessao.execute(delete(Mensagem).where(Mensagem.criado_em < limite))

def para_mensagem_saida(m: Mensagem) -> MensagemSaida:
    """Junta a mensagem com o nome e a cor de quem escreveu."""
    reacoes: dict[str, list[int]] = {}
    for r in m.reacoes:
        reacoes.setdefault(r.emoji, []).append(r.pessoa_id)
    return MensagemSaida(id=m.id, autor_id=m.autor_id, autor_nome=m.autor.nome,
                         autor_cor=m.autor.cor, texto=m.texto, criado_em=m.criado_em,
                         reacoes=reacoes)


@app.get("/api/chat", response_model=list[MensagemSaida])
def ver_chat(request: Request, depois: int = 0, limite: int = Query(50, ge=1, le=500),
             chave: str | None = None, sessao: Session = Depends(obter_sessao)):
    """Mensagens do chat. A TV lê com a chave; o computador, com login.

    `depois` = número da última mensagem que a tela já tem; volta só as mais novas.
    """
    if not chave_tv_valida(chave):
        usuario_logado(request, sessao)
    # selectinload busca autores e reações de todas as mensagens de uma vez (2 consultas),
    # em vez de uma consulta por mensagem: o banco fica em outro país, e cada ida e volta demora
    consulta = select(Mensagem).where(Mensagem.id > depois).options(
        selectinload(Mensagem.autor), selectinload(Mensagem.reacoes))
    consulta = consulta.order_by(Mensagem.id.desc()).limit(limite)
    mensagens = sessao.scalars(consulta).all()
    return [para_mensagem_saida(m) for m in reversed(mensagens)]


@app.post("/api/chat", response_model=MensagemSaida, status_code=201)
def enviar_mensagem(dados: MensagemEntrada, pessoa: Pessoa = Depends(usuario_logado),
                    sessao: Session = Depends(obter_sessao)):
    texto = dados.texto.strip()
    if not texto:
        raise HTTPException(422, "Escreva alguma coisa antes de enviar.")

    apagar_mensagens_antigas(sessao)
    m = Mensagem(autor_id=pessoa.id, texto=texto)
    sessao.add(m)
    sessao.commit()
    return para_mensagem_saida(m)


@app.delete("/api/chat/{mensagem_id}", status_code=204)
def apagar_mensagem(mensagem_id: int, pessoa: Pessoa = Depends(usuario_logado),
                    sessao: Session = Depends(obter_sessao)):
    """Só quem escreveu (ou o administrador) apaga a mensagem."""
    m = sessao.get(Mensagem, mensagem_id)
    if m is None:
        raise HTTPException(404, "Mensagem não encontrada.")
    if not pessoa.admin and m.autor_id != pessoa.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN,
                            "Só quem escreveu (ou o administrador) pode apagar a mensagem.")
    sessao.delete(m)
    sessao.commit()


@app.post("/api/chat/{mensagem_id}/reacoes", response_model=MensagemSaida)
def reagir(mensagem_id: int, dados: ReacaoEntrada, pessoa: Pessoa = Depends(usuario_logado),
           sessao: Session = Depends(obter_sessao)):
    """Liga ou desliga a reação da pessoa logada naquela mensagem."""
    if dados.emoji not in EMOJIS_REACAO:
        raise HTTPException(422, "Reação não permitida.")
    m = sessao.get(Mensagem, mensagem_id)
    if m is None:
        raise HTTPException(404, "Mensagem não encontrada.")
    ja_tinha = next((r for r in m.reacoes if r.pessoa_id == pessoa.id and r.emoji == dados.emoji), None)
    if ja_tinha:
        m.reacoes.remove(ja_tinha)
    else:
        m.reacoes.append(Reacao(pessoa_id=pessoa.id, emoji=dados.emoji))
    sessao.commit()
    sessao.refresh(m)
    return para_mensagem_saida(m)

# ---------- calendário de reuniões ----------

def agora_local() -> datetime:
    """Hora de agora em Brasília, sem fuso (as reuniões são guardadas assim)."""
    return datetime.now(fuso()).replace(tzinfo=None)


@app.get("/api/reunioes", response_model=list[ReuniaoSaida])
def listar_reunioes(mes: str = Query(pattern=MES), _: Pessoa = Depends(usuario_logado),
                    sessao: Session = Depends(obter_sessao)):
    """Reuniões de um mês (ex.: 2026-12), para desenhar o calendário."""
    ano, numero = int(mes[:4]), int(mes[5:])
    comeco = datetime(ano, numero, 1)
    fim = datetime(ano + 1, 1, 1) if numero == 12 else datetime(ano, numero + 1, 1)
    return sessao.scalars(
        select(Reuniao).where(Reuniao.inicio >= comeco, Reuniao.inicio < fim).order_by(Reuniao.inicio)
    ).all()


@app.get("/api/reunioes/proximas", response_model=list[ReuniaoSaida])
def proximas_reunioes(_: Pessoa = Depends(usuario_logado), sessao: Session = Depends(obter_sessao)):
    """As próximas reuniões: a lista ao lado do calendário e os lembretes usam esta."""
    return sessao.scalars(
        select(Reuniao).where(Reuniao.inicio >= agora_local()).order_by(Reuniao.inicio).limit(10)
    ).all()


def _buscar_reuniao(sessao: Session, reuniao_id: int) -> Reuniao:
    r = sessao.get(Reuniao, reuniao_id)
    if r is None:
        raise HTTPException(404, "Reunião não encontrada.")
    return r


def _preencher_reuniao(r: Reuniao, dados: ReuniaoEntrada) -> None:
    r.titulo = dados.titulo.strip()
    r.inicio = dados.inicio.replace(tzinfo=None)
    r.formato = dados.formato
    r.local = dados.local.strip()
    r.observacao = dados.observacao.strip()


@app.post("/api/reunioes", response_model=ReuniaoSaida, status_code=201)
def criar_reuniao(dados: ReuniaoEntrada, admin: Pessoa = Depends(somente_admin),
                  sessao: Session = Depends(obter_sessao)):
    r = Reuniao(criado_por=admin.nome)
    _preencher_reuniao(r, dados)
    sessao.add(r)
    sessao.commit()
    return r


@app.put("/api/reunioes/{reuniao_id}", response_model=ReuniaoSaida)
def alterar_reuniao(reuniao_id: int, dados: ReuniaoEntrada, _: Pessoa = Depends(somente_admin),
                    sessao: Session = Depends(obter_sessao)):
    r = _buscar_reuniao(sessao, reuniao_id)
    _preencher_reuniao(r, dados)
    sessao.commit()
    return r


@app.delete("/api/reunioes/{reuniao_id}", status_code=204)
def apagar_reuniao(reuniao_id: int, _: Pessoa = Depends(somente_admin),
                   sessao: Session = Depends(obter_sessao)):
    sessao.delete(_buscar_reuniao(sessao, reuniao_id))
    sessao.commit()