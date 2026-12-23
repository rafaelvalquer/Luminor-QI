from functools import lru_cache

from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Aplicação
    app_name: str = "luminor-quant-lab"
    app_version: str = "0.1.0"
    app_env: str = "development"
    app_debug: bool = True
    app_host: str = "0.0.0.0"
    app_port: int = 8000

    # Banco de dados PostgreSQL
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    postgres_user: str = "luminor"
    postgres_password: str = "luminor_dev"
    postgres_db: str = "luminor_quant_lab"
    database_url: str = "postgresql+asyncpg://luminor:luminor_dev@localhost:5432/luminor_quant_lab"

    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    redis_url: str = "redis://localhost:6379/0"

    # DuckDB / Parquet
    duckdb_path: str = "./storage/historical/luminor.duckdb"
    parquet_path: str = "./storage/processed"

    # Logs
    log_level: str = "INFO"
    log_format: str = "json"
    log_file: str = "./logs/luminor.log"

    # Market Data
    market_data_provider: str = "stub"
    market_data_api_key: str = ""
    market_data_api_secret: str = ""

    # Strategy Discovery
    strategy_discovery_enabled: bool = True
    strategy_discovery_max_iterations: int = 1000

    # Backtesting
    backtesting_initial_capital: float = 100000.0
    backtesting_commission: float = 0.00025
    backtesting_slippage: float = 0.0001

    # Paper Trading
    paper_trading_initial_capital: float = 100000.0

    # Frontend
    frontend_url: str = "http://localhost:5173"

    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Segurança
    secret_key: str = "dev-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    audit_log_path: str = "./logs/audit.jsonl"

    class Config:
        """Configuração do Pydantic Settings."""

        env_file = ".env"
        env_file_encoding = "utf-8"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
