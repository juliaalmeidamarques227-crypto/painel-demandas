@echo off
REM Liga o Painel de Demandas neste computador (Windows).
REM Os outros computadores e a TV acessam pelo endereco mostrado abaixo.
cd /d "%~dp0"

if not exist .venv (
  echo Primeira vez: instalando o sistema...
  python -m venv .venv || (echo Instale o Python 3.12 em python.org e marque "Add to PATH". & pause & exit /b 1)
  .venv\Scripts\python -m pip install --quiet --upgrade pip
  .venv\Scripts\python -m pip install --quiet .
)

if not exist .env (
  .venv\Scripts\python -c "import secrets;print('ADMIN_LOGIN=rodrigo');print('ADMIN_SENHA='+secrets.token_urlsafe(8));print('SECRET_KEY='+secrets.token_hex(32));print('TV_CHAVE='+secrets.token_urlsafe(12))" > .env
  echo Criei o arquivo .env com a senha inicial do administrador:
  type .env | findstr ADMIN_SENHA
  echo.
)

for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do set IP=%%a
set IP=%IP: =%
echo ============================================================
echo  Painel de Demandas ligado. Deixe esta janela aberta.
echo  Neste computador:     http://localhost:8000
echo  Outros computadores:  http://%IP%:8000
echo ============================================================
.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
pause
