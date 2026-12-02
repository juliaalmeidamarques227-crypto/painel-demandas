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
| Adicionar, corrigir e tirar novos clientes do mês | ✓ | ✓ |
| Excluir demanda do próprio quadro | ✓ | ✓ |
| Excluir demanda de qualquer pessoa | | ✓ |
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
- **Novos clientes do mês:** a última coluna do quadro (laranja) lista as empresas que viraram
  clientes no mês. Qualquer pessoa clica no **+** para adicionar, ou no nome para corrigir ou
  excluir. Na TV ela fica sempre visível, com "Sejam bem-vindos!", e no mês seguinte começa vazia sozinha.
- "Hoje" segue o fuso de São Paulo (`FUSO_HORARIO`), não o do servidor.

## Como rodar

```bash
python -m venv .venv && source .venv/bin/activate
pip install -e ".[dev]"
pytest                                   # testes
cp .env.example .env                     # preencha senha do admin e chaves (lido sozinho)
uvicorn app.main:app --reload            # abra http://localhost:8000
```

Para ver com dados de exemplo, rode com `DEMO=1` e o banco vazio (apague a pasta `dados/`).
Os logins da demonstração são `rodrigo`, `ana`, `bruno`, `carla` e `diego`, todos com a
senha `demo123`. A TV fica em `http://localhost:8000/tv?chave=<TV_CHAVE>`.

## Instalação no escritório (sem nuvem)

O jeito principal de usar é deixar o sistema ligado num computador do escritório que fica
ligado o expediente todo. Os outros computadores e a TV acessam pela rede interna (Wi-Fi ou
cabo). Não precisa de Render, de servidor pago nem de internet: os dados ficam no próprio
escritório, no arquivo `dados/demandas.db`.

1. Instale o [Python 3.12](https://www.python.org/downloads/) nesse computador e marque
   **"Add python.exe to PATH"** na instalação.
2. Baixe este projeto (botão **Code > Download ZIP** no GitHub) e descompacte, por exemplo
   em `C:\PainelDemandas`.
3. Dê dois cliques em **`iniciar.bat`**. Na primeira vez ele instala tudo, cria o arquivo
   `.env` com a senha inicial do administrador e mostra o endereço, por exemplo
   `http://192.168.0.15:8000`. Deixe a janela aberta.
4. Nos outros computadores, abra esse endereço no navegador e entre com o login.
5. Na primeira vez que rodar, o Windows pode perguntar sobre o Firewall: clique em
   **Permitir acesso** (rede privada), senão os outros computadores não conseguem entrar.

Para ligar sozinho quando o computador for ligado: aperte `Win + R`, digite
`shell:startup` e coloque ali um atalho para o `iniciar.bat`.

**Cópia de segurança:** copie o arquivo `dados/demandas.db` de vez em quando (pendrive,
Google Drive). Para restaurar, é só colocar o arquivo de volta com o sistema desligado.

**Dica:** peça ao responsável pela internet para fixar o IP desse computador no roteador
(reserva de DHCP). Assim o endereço não muda e o link da TV continua funcionando.

## Como colocar na TV

1. Entre como administrador, abra a aba **Equipe** e copie o **Link da TV**.
2. Abra o link no navegador da TV (Smart TV, TV box, Chromecast com navegador ou um
   computador ligado na TV) e coloque em tela cheia (F11).
3. Pronto: não precisa de login nem de mouse. Se a conexão cair, o rodapé avisa e o
   painel volta sozinho.

Para trocar o link (por exemplo, se alguém de fora o recebeu), mude `TV_CHAVE` no `.env`
e reinicie o sistema.

## Opcional: publicar na internet

Só é preciso se quiserem acessar de fora do escritório (home office, celular na rua).
O `render.yaml` publica no plano gratuito do [Render](https://render.com) com o banco
gratuito do [Neon](https://neon.tech) (no Render o disco é apagado a cada reinício, por
isso o banco fica fora):

1. No Neon, crie um projeto e copie a *connection string* (`postgresql://...`).
2. No Render: New > Blueprint, escolha este repositório e preencha `ADMIN_SENHA` e
   `DATABASE_URL`. `SECRET_KEY` e `TV_CHAVE` são geradas pelo próprio Render.

Para levar o que já está cadastrado no escritório (equipe, demandas e novos clientes) para
o Neon, feche o sistema no computador do escritório e rode, uma vez só:

```
.venv\Scripts\python -m app.copiar_para_nuvem "postgresql://...connection string do Neon..."
```

Faça isso **antes** de abrir o sistema no Render pela primeira vez (o script só copia para
um banco vazio, para não duplicar nada).

O `Dockerfile` serve para outros serviços que aceitem contêiner (Railway, Fly.io, Cloud Run).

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
- `app/banco.py`: conexão com SQLite (local) ou PostgreSQL (nuvem).
- `app/config.py`: lê o arquivo `.env`.
- `iniciar.bat` / `iniciar.sh`: instalam e ligam o sistema num computador do escritório.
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
| Roda num computador do escritório, na rede interna | Sem custo, sem depender de internet, dados ficam no escritório (LGPD) | nuvem obrigatória |
| SQLAlchemy com SQLite local e PostgreSQL opcional | Um arquivo só para fazer backup; e, se um dia for para a nuvem, não perde dados | só PostgreSQL (exige servidor de banco) |
| `iniciar.bat` com dois cliques | Qualquer pessoa do escritório liga o sistema, sem terminal | instruções de linha de comando |
| Feitas somem do painel no dia seguinte | A TV mostra o que importa hoje; o histórico guarda tudo | apagar as feitas |
| JavaScript puro, sem framework | Nada para compilar; abre em qualquer TV | React, Vue |
| Testes com banco em memória | Cada regra vira um teste rápido e isolado | testar só no navegador |

## Próximos passos

- Demandas recorrentes (todo mês: folha, DCTFWeb, Simples) criadas automaticamente.
- Aviso por e-mail ou WhatsApp quando uma demanda vence.
- Relatório mensal de entregas por pessoa e por cliente.
- Arrastar cartões entre colunas.
