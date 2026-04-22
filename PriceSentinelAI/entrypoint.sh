#!/bin/bash
set -e

echo "⏳ Aguardando Banco de dados iniciar..."
sleep 5

echo "🛠️ Rodando Alembic Migrations..."
# Se for a primeira vez e 'alembic/versions' estiver vazia, geramos a revisão.
if [ ! -d "alembic/versions" ]; then
    mkdir -p alembic/versions
fi

alembic revision --autogenerate -m "Initial tables" || echo "No changes detected or manual revision needed."
alembic upgrade head || { echo "Falha nas migrações com Alembic. Tentando auto-criador nativo SQLAlchemy..."; python -c "from src.db.session import init_db; init_db()"; }

echo "🚀 Iniciando Uvicorn API..."
exec uvicorn src.main:app --host 0.0.0.0 --port 8000 --reload
