"""Provedores de dados de mercado.

Exporta a interface base e implementações disponíveis.
"""

from integrations.market_data_providers.base import (
    Asset,
    AssetType,
    Candle,
    CorporateAction,
    DataFrequency,
    EconomicIndicator,
    FundamentalData,
    MarketDataProvider,
    ProviderInfo,
    ProviderType,
    TemporalMetadata,
)
from integrations.market_data_providers.stub import StubMarketDataProvider

__all__ = [
    "Asset",
    "AssetType",
    "Candle",
    "CorporateAction",
    "DataFrequency",
    "EconomicIndicator",
    "FundamentalData",
    "MarketDataProvider",
    "ProviderInfo",
    "ProviderType",
    "StubMarketDataProvider",
    "TemporalMetadata",
]
