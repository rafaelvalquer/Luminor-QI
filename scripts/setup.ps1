#!/usr/bin/env pwsh
# Script de configuração inicial — Windows PowerShell

$ErrorActionPreference = "Stop"

Write-Host "=== Luminor Quant Lab — Setup (Windows) ===" -ForegroundColor Cyan

# Verificar Python
$pythonVersion = python --version 2>$null
if (-not $pythonVersion) {
    Write-Host "Python não encontrado. Instale Python 3.11+." -ForegroundColor Red
    exit 1
}
Write-Host "Python encontrado: $pythonVersion" -ForegroundColor Green

# Criar ambiente virtual
if (-not (Test-Path ".venv")) {
    Write-Host "Criando ambiente virtual Python..." -ForegroundColor Yellow
    python -m venv .venv
}

# Ativar ambiente virtual e instalar dependências
Write-Host "Instalando dependências Python..." -ForegroundColor Yellow
.\.venv\Scripts\Activate.ps1
pip install --upgrade pip
pip install -e ".[dev,all]"

# Copiar .env.example se .env não existir
if (-not (Test-Path ".env")) {
    Write-Host "Copiando .env.example para .env..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "Edite o arquivo .env com suas configurações." -ForegroundColor Cyan
}

# Criar diretórios necessários
Write-Host "Criando diretórios de armazenamento e logs..." -ForegroundColor Yellow
New-Item -ItemType Directory -Path "storage/raw" -Force | Out-Null
New-Item -ItemType Directory -Path "storage/normalized" -Force | Out-Null
New-Item -ItemType Directory -Path "storage/processed" -Force | Out-Null
New-Item -ItemType Directory -Path "storage/historical" -Force | Out-Null
New-Item -ItemType Directory -Path "storage/metadata" -Force | Out-Null
New-Item -ItemType Directory -Path "logs" -Force | Out-Null

# Executar testes iniciais
Write-Host "Executando testes iniciais..." -ForegroundColor Yellow
pytest tests/test_p0_foundation.py -v

Write-Host "=== Setup concluído ===" -ForegroundColor Green
Write-Host "Para iniciar a API: uvicorn apps.api.main:app --reload" -ForegroundColor Cyan
Write-Host "Para iniciar o frontend: cd apps/dashboard && npm install && npm run dev" -ForegroundColor Cyan