#!/usr/bin/env bash
# Script de configuração inicial — Linux/macOS

set -euo pipefail

echo "=== Luminor Quant Lab — Setup (Linux/macOS) ==="

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "Python 3.11+ não encontrado. Instale Python 3.11+." >&2
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "Python encontrado: $PYTHON_VERSION"

# Criar ambiente virtual
if [ ! -d ".venv" ]; then
    echo "Criando ambiente virtual Python..."
    python3 -m venv .venv
fi

# Ativar ambiente virtual e instalar dependências
echo "Instalando dependências Python..."
source .venv/bin/activate
pip install --upgrade pip
pip install -e ".[dev,all]"

# Copiar .env.example se .env não existir
if [ ! -f ".env" ]; then
    echo "Copiando .env.example para .env..."
    cp .env.example .env
    echo "Edite o arquivo .env com suas configurações."
fi

# Criar diretórios necessários
echo "Criando diretórios de armazenamento e logs..."
mkdir -p storage/raw storage/normalized storage/processed storage/historical storage/metadata logs

# Executar testes iniciais
echo "Executando testes iniciais..."
pytest tests/test_p0_foundation.py -v

echo "=== Setup concluído ==="
echo "Para iniciar a API: uvicorn apps.api.main:app --reload"
echo "Para iniciar o frontend: cd apps/dashboard && npm install && npm run dev"