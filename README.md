# Painel de Demandas

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0-D71F00)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-Neon-4169E1?logo=postgresql&logoColor=white)
![Testes](https://github.com/juliaalmeidamarques227-crypto/painel-demandas/actions/workflows/testes.yml/badge.svg)

Sistema web de gestão de demandas feito para um escritório de contabilidade real
(HR Soluções Contábeis). Está **publicado e pronto para uso** pela equipe: cada pessoa acompanha
as próprias tarefas no computador, e uma TV na parede mostra o quadro de todos, em tempo real.

![Painel na TV do escritório](docs/tv.png)
<sub>Modo TV com dados de demonstração (pessoas e empresas fictícias).</sub>

## O problema

Num escritório contábil, as tarefas têm prazo legal (folha, eSocial, guias de impostos,
EFD-Reinf) e passam de mão em mão entre os setores. Antes do painel, as demandas ficavam
espalhadas em conversas de WhatsApp, e-mail e papel. Ninguém tinha uma visão rápida de:

- o que cada pessoa está fazendo agora;
- o que está **atrasado** ou vence hoje;
- o que foi entregue no dia.

## A solução

Um sistema só, com duas telas que leem o mesmo banco de dados:

| Tela | Para quem | O que faz |
| --- | --- | --- |
| **Quadro** (computador) | Cada colaborador, com login próprio | Criar, editar, priorizar, passar adiante, começar e dar check nas demandas |
| **Modo TV** | A TV do escritório, sem login | Mostra o quadro de toda a equipe em tela cheia e se atualiza sozinho a cada 20 segundos |

| Quadro no computador | Editar demanda |
| --- | --- |
| ![Quadro](docs/quadro.png) | ![Editar](docs/editar-demanda.png) |

### Funcionalidades

- **Uma coluna por colaborador**, com a cor de cada pessoa, na ordem definida pelo administrador.
- **Ordem automática:** primeiro o que está "fazendo", depois as atrasadas, depois por
  prioridade (urgente, alta, normal, baixa) e prazo.
- **Prazos legíveis:** "Hoje", "Amanhã", "Atrasada 2 dias".
- **Feitas do dia:** a demanda concluída aparece riscada só no dia em que foi feita. No dia
  seguinte sai do painel, mas continua no **histórico**, com quem criou, quem alterou e quando.
- **Novos clientes do mês:** uma coluna de boas-vindas com as empresas que viraram clientes.
  A equipe marca **Pendente** quando falta algo para concluir a entrada da empresa, e a
  coluna zera sozinha quando o mês vira.
- **Chat da equipe:** mensagens rápidas com reações (✅ ❌ 👀). As últimas aparecem num
  cantinho do quadro e da TV, e as mensagens com mais de 90 dias são apagadas sozinhas.
- **Permissões:** cada pessoa exclui as demandas do próprio quadro; o administrador gerencia
  a equipe, redefine senhas, desativa acessos e vê o link da TV.
- **Fuso horário correto:** "hoje" segue o horário de São Paulo, não o do servidor.
- **Rolagem automática na TV** quando uma coluna tem mais demandas do que cabe na tela.

| Ação | Colaborador | Administrador |
| --- | :---: | :---: |
| Ver o quadro da equipe e o histórico | ✓ | ✓ |
| Criar, editar e dar check em demandas (de qualquer pessoa) | ✓ | ✓ |
| Adicionar e corrigir novos clientes do mês, marcar pendente | ✓ | ✓ |
| Enviar mensagens e reagir no chat da equipe | ✓ | ✓ |
| Trocar a própria senha | ✓ | ✓ |
| Excluir demanda do próprio quadro | ✓ | ✓ |
| Excluir demanda de qualquer pessoa | | ✓ |
| Cadastrar pessoas, setores, cores e ordem das colunas | | ✓ |
| Redefinir senha e desativar acesso | | ✓ |
| Ver o link da TV | | ✓ |

## Tecnologias

| Camada | Tecnologia |
| --- | --- |
| Back-end | Python 3.12, FastAPI, Pydantic (validação) |
| Banco de dados | SQLAlchemy 2.0 (ORM), PostgreSQL no Neon em produção, SQLite no desenvolvimento |
| Front-end | HTML, CSS e JavaScript puro (sem framework, sem build) |
| Segurança | Sessão em cookie assinado, senhas com scrypt + sal, chave secreta para a TV |
| Testes | pytest + TestClient do FastAPI, banco em memória, CI no GitHub Actions |
| Hospedagem | Render (aplicação) + Neon (PostgreSQL), configurados por `render.yaml` |

## Arquitetura

```
 Computadores (index.html) ──login (cookie)──┐
                                             ├──►  FastAPI (app/main.py)  ──►  SQLAlchemy  ──►  PostgreSQL (Neon)
 TV (tv.html) ────────── ?chave=TV_CHAVE ────┘            │                                    ou SQLite (local)
                                                          └─ app/painel.py monta colunas, ordem e atrasadas
```

O navegador nunca acessa o banco direto: as telas chamam a API (`/api/...`) com `fetch`, e a
API valida o usuário, aplica as regras e devolve JSON. A TV usa a mesma API, autenticada por
uma chave no link em vez de login.

```
app/
├── main.py              rotas da API, login, permissões e acesso da TV
├── painel.py            regras do painel: o que aparece, ordem, atrasadas, feitas do dia
├── modelos.py           tabelas: pessoas, demandas, novos_clientes, mensagens, reacoes
├── esquemas.py          formato e validação do que entra e sai da API (Pydantic)
├── seguranca.py         hash e conferência de senha (scrypt)
├── banco.py             conexão com SQLite ou PostgreSQL
├── config.py            lê o arquivo .env
├── demo.py              equipe e demandas fictícias para demonstração
├── copiar_para_nuvem.py migração única dos dados do SQLite para o PostgreSQL
└── static/              index.html (quadro), tv.html (TV), comum.js, estilo.css
tests/                   49 testes: acesso, demandas, regras do painel, chat, senhas, migração
```

A documentação interativa da API (Swagger) fica em `/docs` quando o sistema está rodando.

## Como rodar localmente

Pré-requisito: Python 3.11 ou mais novo.

```bash
git clone https://github.com/juliaalmeidamarques227-crypto/painel-demandas.git
cd painel-demandas
python -m venv .venv
source .venv/bin/activate          # no Windows: .venv\Scripts\activate
pip install -e ".[dev]"
pytest                             # roda os testes
cp .env.example .env               # no Windows: copy .env.example .env
```

Para abrir com dados de demonstração, coloque `DEMO=1` no `.env` e rode:

```bash
uvicorn app.main:app --reload
```

Abra `http://localhost:8000` e entre com `ana` / `demo123` (ou `rodrigo`, `bruno`, `carla`,
`diego`, todos com a mesma senha). A TV fica em `http://localhost:8000/tv?chave=<TV_CHAVE do .env>`.

## Como está publicado

O sistema roda no plano gratuito do [Render](https://render.com), com o banco PostgreSQL
gratuito do [Neon](https://neon.tech). O banco fica fora do Render porque o disco do plano
gratuito é apagado a cada reinício.

1. No Neon, crie um projeto e copie a *connection string*.
2. No Render: **New > Blueprint**, escolha este repositório e preencha `ADMIN_SENHA` e
   `DATABASE_URL`. `SECRET_KEY` e `TV_CHAVE` são geradas pelo próprio Render.
3. Para levar dados de uma instalação local para o Neon, uma vez só e com o banco da nuvem
   vazio: `python -m app.copiar_para_nuvem "<connection string>"`.

Nenhuma senha ou chave fica no código: tudo vem de variáveis de ambiente (veja `.env.example`).
O sistema também roda num computador da rede interna com `iniciar.bat` (Windows) ou
`iniciar.sh`, usando SQLite, e o `Dockerfile` serve para outros serviços de contêiner.

## Decisões técnicas (e por quê)

| Decisão | Por quê | Alternativa descartada |
| --- | --- | --- |
| Um sistema com duas telas | TV e computadores leem o mesmo banco; nada para sincronizar | um app separado para a TV |
| TV por link com chave, sem login | A TV fica ligada o dia todo sem ninguém digitar senha; a chave pode ser trocada | painel aberto para qualquer um |
| TV atualiza a cada 20 s por consulta simples (polling) | Funciona em qualquer navegador de TV e no plano gratuito | WebSocket (mais frágil em TV e em hospedagem gratuita) |
| Login por sessão (cookie assinado) | Cada um fica logado no próprio computador e o histórico sabe quem mexeu | HTTP Basic (o navegador não "esquece" a senha) |
| Senhas com scrypt + sal aleatório | A senha nunca é guardada; scrypt é lento de propósito contra tentativa e erro | guardar a senha ou usar um hash rápido |
| Usuários no banco, admin inicial por variável | O administrador cadastra a equipe pela tela, sem mexer no servidor | lista fixa em variável de ambiente |
| SQLAlchemy com SQLite local e PostgreSQL em produção | O mesmo código roda nos dois; desenvolvimento sem instalar banco | escrever SQL na mão para cada banco |
| Feitas somem do painel no dia seguinte | A TV mostra o que importa hoje; o histórico guarda tudo | apagar as feitas |
| JavaScript puro, sem framework | Nada para compilar; abre em qualquer TV | React, Vue |
| Testes com banco em memória | Cada regra vira um teste rápido e isolado | testar só clicando no navegador |

## Como este projeto foi feito

Este é meu primeiro sistema feito para uso real. Eu defini o que o sistema precisava fazer e
como as telas deviam funcionar, testei cada versão, publiquei no Render e no Neon e migrei os
dados.

Usei o **Claude (IA da Anthropic) como ferramenta de apoio** para escrever boa parte do código,
trabalhando por pull requests: eu descrevia o que precisava, revisava o resultado, testava e
decidia o que entrava. O histórico de commits mostra isso com transparência.

Depois da primeira versão, passei a escrever o código eu mesma, com a IA como orientadora
(explicando conceitos e revisando o que eu fazia). Os 21 commits com o meu nome foram feitos assim:

| O que eu fiz | Onde |
| --- | --- |
| **Chat da equipe completo:** tabelas de mensagens e reações, rotas da API, limpeza automática das mensagens com mais de 90 dias, aba no computador, cantinho ao vivo no quadro e na TV, reações e testes | PRs 8 a 14 |
| **Chat mais rápido:** busca autores e reações numa consulta só, em vez de uma por mensagem | PR 16 |
| **Correção do deploy:** achei a causa (bug numa versão do FastAPI) e fixei a versão corrigida | PR 15 |
| **Contador de pendências** na coluna de novos clientes, no quadro e na TV | PRs 17 e 18 |

Além do código, eu revisei e aprovei todos os pull requests, configurei a publicação no Render
e no Neon e migrei os dados.

## Próximos passos

- Demandas recorrentes (todo mês: folha, DCTFWeb, Simples) criadas automaticamente.
- Aviso por e-mail ou WhatsApp quando uma demanda vence.
- Relatório mensal de entregas por pessoa e por cliente.
- Arrastar cartões entre colunas.

## Autora

**Julia Marques**, formada em Análise e Desenvolvimento de Sistemas.
[LinkedIn](https://www.linkedin.com/in/SEU-PERFIL) · [GitHub](https://github.com/juliaalmeidamarques227-crypto)
