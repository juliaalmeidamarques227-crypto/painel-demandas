# Painel de Demandas

Sistema de gestão das demandas do escritório da HR Soluções Contábeis. Um sistema só, com
duas telas:

- **Computador:** cada pessoa entra com o seu login, vê o quadro com uma coluna por
  colaborador e cria, edita, passa adiante, começa e dá check nas demandas.
- **TV do escritório:** painel em tela cheia, sem login, com as demandas de cada um,
  as atrasadas em destaque, relógio e resumo do dia. Atualiza sozinho a cada 20 segundos.

![Painel na TV](docs/tv.png)

| Quadro no computador | Editar demanda |
| --- | --- |
| ![Quadro](docs/quadro.png) | ![Editar](docs/editar-demanda.png) |

## O que dá para fazer

| Ação | Colaborador | Administrador |
| --- | :---: | :---: |
| Ver o quadro de toda a equipe | ✓ | ✓ |
| Criar demanda para si ou para um colega | ✓ | ✓ |
| Editar, mudar prazo e prioridade, passar para outra pessoa | ✓ | ✓ |
| Dar check (feito), desmarcar, marcar "fazendo" | ✓ | ✓ |
| Ver histórico com quem alterou e quando | ✓ | ✓ |
| Trocar a própria senha | ✓ | ✓ |
| Excluir demanda | | ✓ |
| Cadastrar pessoas, setores, cores e ordem das colunas na TV | | ✓ |
| Redefinir senha de colaborador, desativar acesso | | ✓ |
| Ver o link da TV | | ✓ |

### Regras do painel

- Cada pessoa marcada como "Aparece na TV" vira uma coluna, na ordem cadastrada.
- Dentro da coluna: primeiro o que está **fazendo**, depois as **atrasadas**, depois por
  prioridade (urgente, alta, normal, baixa) e prazo.
- Demanda feita fica riscada na coluna **só no dia em que foi concluída**. No dia seguinte
  sai do painel, mas continua no histórico.
- Coluna com mais demandas do que cabe na TV rola devagar sozinha.
- "Hoje" segue o fuso de São Paulo (`FUSO_HORARIO`), não o do servidor.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # testes
cp .env.example .env                     # preencha senha do admin e chaves
export $(cat .env | xargs)
uvicorn app.main:app --reload            # abra http://localhost:8000
```

Para ver com dados de exemplo, rode com `DEMO=1` e o banco vazio (apague a pasta `dados/`).
Os logins da demonstração são `rodrigo`, `ana`, `bruno`, `carla` e `diego`, todos com a
senha `demo123`. A TV fica em `http://localhost:8000/tv?chave=<TV_CHAVE>`.

## Como colocar na TV

1. Entre como administrador, abra a aba **Equipe** e copie o **Link da TV**.
2. Abra o link no navegador da TV (Smart TV, TV box, Chromecast com navegador ou um
   computador ligado na TV) e coloque em tela cheia (F11).
3. Pronto: não precisa de login nem de mouse. Se a internet cair, o rodapé avisa e o
   painel volta sozinho.

Para trocar o link (por exemplo, se alguém de fora o recebeu), mude `TV_CHAVE` no servidor.

## Publicação gratuita (Render + Neon)

O disco dos planos gratuitos é apagado a cada reinício, então as demandas ficam num
PostgreSQL gratuito do [Neon](https://neon.tech):

1. No Neon, crie um projeto e copie a *connection string* (`postgresql://...`).
2. No [Render](https://render.com): New > Blueprint, escolha este repositório.
3. Preencha `ADMIN_SENHA` (senha inicial do Rodrigo) e `DATABASE_URL` (a do Neon).
   `SECRET_KEY` e `TV_CHAVE` são geradas pelo próprio Render.
4. Entre com `rodrigo` e a senha, cadastre a equipe na aba Equipe e pegue o link da TV.

No plano gratuito o serviço "dorme" após 15 minutos sem acesso. Como a TV consulta o
servidor a cada 20 segundos, ele fica acordado durante o expediente.

O `Dockerfile` serve para outros serviços que aceitem contêiner (Railway, Fly.io, Cloud
Run) ou para rodar num computador do próprio escritório.

## Como funciona

```
Computador (index.html) ──login──►┐
                                   ├─► FastAPI (app/main.py) ──► banco (SQLite / PostgreSQL)
TV (tv.html) ──── ?chave= ───────►┘          │
                                    app/painel.py monta as colunas e a ordem
```

- `app/main.py`: rotas da API, login por sessão, permissões de admin e acesso da TV.
- `app/painel.py`: regras do painel (o que aparece, ordem, atrasadas, feitas do dia).
- `app/modelos.py`: tabelas `pessoas` e `demandas`.
- `app/esquemas.py`: validação do que entra e sai da API.
- `app/seguranca.py`: hash de senha com scrypt.
- `app/banco.py`: conexão com SQLite (local) ou PostgreSQL (produção).
- `app/demo.py`: equipe e demandas fictícias para demonstração.
- `app/static/`: telas em HTML, CSS e JavaScript puro (`index.html`, `tv.html`).
- `tests/`: testes de acesso, demandas, regras do painel e senhas.

A documentação automática da API fica em `/docs`.

## Decisões técnicas (e por quê)

| Decisão | Por quê | Alternativa descartada |
| --- | --- | --- |
| Mesmo stack do Simulador de DP (Python + FastAPI) | Um padrão só para manter no escritório | Node, Django |
| Um sistema com duas telas | A TV e os computadores leem o mesmo banco; nada para sincronizar | app separado para a TV |
| TV por link com chave, sem login | A TV fica ligada o dia todo sem ninguém digitar senha; a chave pode ser trocada | deixar o painel aberto para qualquer um |
| TV atualiza a cada 20 s por consulta simples | Funciona em qualquer navegador de TV e atravessa proxies | WebSocket (mais frágil em TV e no plano gratuito) |
| Login por sessão (cookie assinado) | Cada um fica logado no próprio computador; o histórico sabe quem mexeu | HTTP Basic (o navegador não "esquece" a senha) |
| Senhas com scrypt + sal | Senha nunca fica salva; padrão da biblioteca do Python | guardar a senha |
| Usuários no banco, admin inicial por variável | O Rodrigo cadastra a equipe pela tela, sem mexer no servidor | lista fixa em variável de ambiente |
| SQLAlchemy com SQLite local e PostgreSQL em produção | Roda sem instalar nada no computador e não perde dados na nuvem | só SQLite (apagado a cada deploy) |
| Feitas somem do painel no dia seguinte | A TV mostra o que importa hoje; o histórico guarda tudo | apagar as feitas |
| JavaScript puro, sem framework | Nada para compilar; abre em qualquer TV | React, Vue |
| Testes com banco em memória | Cada regra vira um teste rápido e isolado | testar só no navegador |

## Próximos passos

- Demandas recorrentes (todo mês: folha, DCTFWeb, Simples) criadas automaticamente.
- Aviso por e-mail ou WhatsApp quando uma demanda vence.
- Relatório mensal de entregas por pessoa e por cliente.
- Arrastar cartões entre colunas.
