#!/usr/bin/env sh
# Liga o Painel de Demandas neste computador (Linux ou Mac).
cd "$(dirname "$0")"
if [ ! -d .venv ]; then
  python3 -m venv .venv && .venv/bin/pip install --quiet .
fi
if [ ! -f .env ]; then
  .venv/bin/python -c "import secrets;print('ADMIN_LOGIN=rodrigo');print('ADMIN_SENHA='+secrets.token_urlsafe(8));print('SECRET_KEY='+secrets.token_hex(32));print('TV_CHAVE='+secrets.token_urlsafe(12))" > .env
  echo "Criei o .env. Senha inicial do administrador: $(grep ADMIN_SENHA .env | cut -d= -f2)"
fi
echo "Painel ligado: http://localhost:8000 (outros computadores: http://<IP deste computador>:8000)"
exec .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
