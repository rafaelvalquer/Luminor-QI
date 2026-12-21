"""Testes iniciais da Fase P0 — Fundação."""

from core.config import settings


def test_settings_loaded():
    """Verifica se as configurações foram carregadas."""
    assert settings is not None
    assert settings.app_name == "luminor-quant-lab"
    assert settings.app_version == "0.1.0"


def test_app_env_default():
    """Verifica o ambiente padrão da aplicação."""
    assert settings.app_env in ("development", "testing", "production")


def test_database_url_configured():
    """Verifica se a URL do banco está configurada."""
    assert settings.database_url is not None
    assert "postgresql" in settings.database_url


def test_redis_url_configured():
    """Verifica se a URL do Redis está configurada."""
    assert settings.redis_url is not None
    assert "redis" in settings.redis_url
