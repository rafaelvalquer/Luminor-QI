from pathlib import Path

import pytest


@pytest.fixture
def tmp_parquet_dir(tmp_path: Path) -> Path:
    """Cria diretório temporário para arquivos Parquet."""
    d = tmp_path / "parquet"
    d.mkdir(parents=True, exist_ok=True)
    return d


@pytest.fixture
def tmp_duckdb_path(tmp_path: Path) -> Path:
    """Cria caminho temporário para banco DuckDB."""
    return tmp_path / "test.duckdb"


@pytest.fixture
def sample_settings():
    """Configurações de exemplo para testes."""
    from core.config import Settings

    return Settings(
        app_env="testing",
        app_debug=True,
        database_url="postgresql+asyncpg://test:test@localhost:5432/test",
        redis_url="redis://localhost:6379/0",
    )
