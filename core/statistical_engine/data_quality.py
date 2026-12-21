"""Data Quality Engine.

Responsável por validar a qualidade dos dados de mercado, detectando:
- Gaps na série temporal
- Duplicidades
- Inconsistências OHLC (abertura, máxima, mínima, fechamento)
- Valores nulos ou inválidos
- Outliers de preço e volume
- Problemas de integridade referencial
"""

from dataclasses import dataclass, field
from datetime import date, timedelta
from decimal import Decimal
from enum import Enum as PyEnum
from typing import Any


class SeveridadeQualidade(str, PyEnum):
    """Severidade de um problema de qualidade de dados."""

    INFO = "info"
    AVISO = "aviso"
    ERRO = "erro"
    CRITICO = "critico"


class TipoProblemaQualidade(str, PyEnum):
    """Tipos de problemas de qualidade detectados."""

    GAP_TEMPORAL = "gap_temporal"
    DUPLICIDADE = "duplicidade"
    OHLC_INCONSISTENTE = "ohlc_inconsistente"
    VALOR_NULO = "valor_nulo"
    VALOR_NEGATIVO = "valor_negativo"
    OUTLIER_PRECO = "outlier_preco"
    OUTLIER_VOLUME = "outlier_volume"
    INTEGRIDADE_REFERENCIAL = "integridade_referencial"
    DADO_FUTURO = "dado_futuro"


@dataclass
class ProblemaQualidade:
    """Registro de um problema de qualidade detectado."""

    tipo: TipoProblemaQualidade
    severidade: SeveridadeQualidade
    ticker: str
    data: date | None
    descricao: str
    detalhes: dict[str, Any] = field(default_factory=dict)

    def __repr__(self) -> str:
        """Representação em string do problema de qualidade."""
        return (
            f"<ProblemaQualidade(tipo={self.tipo.value}, severidade={self.severidade.value}, "
            f"ticker={self.ticker}, data={self.data})>"
        )


@dataclass
class RelatorioQualidade:
    """Relatório consolidado de qualidade de dados."""

    ticker: str
    total_problemas: int = 0
    problemas_criticos: int = 0
    problemas_erro: int = 0
    problemas_aviso: int = 0
    problemas_info: int = 0
    problemas_por_tipo: dict[str, int] = field(default_factory=dict)
    problemas: list[ProblemaQualidade] = field(default_factory=list)
    dados_validos: bool = True
    data_analise: str | None = None

    def adicionar_problema(self, problema: ProblemaQualidade) -> None:
        """Adiciona um problema ao relatório."""
        self.problemas.append(problema)
        self.total_problemas += 1

        if problema.severidade == SeveridadeQualidade.CRITICO:
            self.problemas_criticos += 1
            self.dados_validos = False
        elif problema.severidade == SeveridadeQualidade.ERRO:
            self.problemas_erro += 1
            self.dados_validos = False
        elif problema.severidade == SeveridadeQualidade.AVISO:
            self.problemas_aviso += 1
        elif problema.severidade == SeveridadeQualidade.INFO:
            self.problemas_info += 1

        chave = problema.tipo.value
        self.problemas_por_tipo[chave] = self.problemas_por_tipo.get(chave, 0) + 1

    def resumo(self) -> dict[str, Any]:
        """Retorna um resumo do relatório."""
        return {
            "ticker": self.ticker,
            "dados_validos": self.dados_validos,
            "total_problemas": self.total_problemas,
            "criticos": self.problemas_criticos,
            "erros": self.problemas_erro,
            "avisos": self.problemas_aviso,
            "infos": self.problemas_info,
            "por_tipo": self.problemas_por_tipo,
            "data_analise": self.data_analise,
        }


class DataQualityEngine:
    """Engine de validação de qualidade de dados."""

    def __init__(self, limiar_outlier_preco: float = 0.10, limiar_outlier_volume: float = 5.0):
        """Inicializa o engine.

        Args:
            limiar_outlier_preco: Limiar percentual para outlier de preço (padrão 10%).
            limiar_outlier_volume: Múltiplo do volume médio para outlier de volume (padrão 5x).

        """
        self.limiar_outlier_preco = limiar_outlier_preco
        self.limiar_outlier_volume = limiar_outlier_volume

    def validar_candle(
        self,
        ticker: str,
        abertura: Decimal,
        maxima: Decimal,
        minima: Decimal,
        fechamento: Decimal,
        volume: int,
        data: date | None = None,
    ) -> list[ProblemaQualidade]:
        """Valida um único candle para consistência OHLC e valores.

        Args:
            ticker: Código do ativo.
            abertura: Preço de abertura.
            maxima: Preço máximo.
            minima: Preço mínimo.
            fechamento: Preço de fechamento.
            volume: Volume negociado.
            data: Data do candle.

        Returns:
            Lista de problemas encontrados.

        """
        problemas: list[ProblemaQualidade] = []

        problemas.extend(
            self._validar_valores_positivos(
                abertura, maxima, minima, fechamento, volume, ticker, data
            )
        )
        problemas.extend(
            self._validar_consistencia_ohlc(abertura, maxima, minima, fechamento, ticker, data)
        )

        return problemas

    def _validar_valores_positivos(
        self,
        abertura: Decimal,
        maxima: Decimal,
        minima: Decimal,
        fechamento: Decimal,
        volume: int,
        ticker: str,
        data: date | None,
    ) -> list[ProblemaQualidade]:
        problemas: list[ProblemaQualidade] = []
        if abertura <= 0:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.VALOR_NEGATIVO,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Abertura inválida: {abertura}",
                    detalhes={"campo": "abertura", "valor": str(abertura)},
                )
            )
        if maxima <= 0:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.VALOR_NEGATIVO,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Máxima inválida: {maxima}",
                    detalhes={"campo": "maxima", "valor": str(maxima)},
                )
            )
        if minima <= 0:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.VALOR_NEGATIVO,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Mínima inválida: {minima}",
                    detalhes={"campo": "minima", "valor": str(minima)},
                )
            )
        if fechamento <= 0:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.VALOR_NEGATIVO,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Fechamento inválido: {fechamento}",
                    detalhes={"campo": "fechamento", "valor": str(fechamento)},
                )
            )
        if volume < 0:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.VALOR_NEGATIVO,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Volume negativo: {volume}",
                    detalhes={"campo": "volume", "valor": str(volume)},
                )
            )
        return problemas

    def _validar_consistencia_ohlc(
        self,
        abertura: Decimal,
        maxima: Decimal,
        minima: Decimal,
        fechamento: Decimal,
        ticker: str,
        data: date | None,
    ) -> list[ProblemaQualidade]:
        problemas: list[ProblemaQualidade] = []
        if maxima < abertura:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Máxima ({maxima}) menor que abertura ({abertura})",
                    detalhes={"maxima": str(maxima), "abertura": str(abertura)},
                )
            )
        if maxima < fechamento:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Máxima ({maxima}) menor que fechamento ({fechamento})",
                    detalhes={"maxima": str(maxima), "fechamento": str(fechamento)},
                )
            )
        if maxima < minima:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                    severidade=SeveridadeQualidade.CRITICO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Máxima ({maxima}) menor que mínima ({minima})",
                    detalhes={"maxima": str(maxima), "minima": str(minima)},
                )
            )
        if minima > abertura:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Mínima ({minima}) maior que abertura ({abertura})",
                    detalhes={"minima": str(minima), "abertura": str(abertura)},
                )
            )
        if minima > fechamento:
            problemas.append(
                ProblemaQualidade(
                    tipo=TipoProblemaQualidade.OHLC_INCONSISTENTE,
                    severidade=SeveridadeQualidade.ERRO,
                    ticker=ticker,
                    data=data,
                    descricao=f"Mínima ({minima}) maior que fechamento ({fechamento})",
                    detalhes={"minima": str(minima), "fechamento": str(fechamento)},
                )
            )
        return problemas

    def detectar_gaps_temporais(
        self,
        candles: list[dict[str, Any]],
        campo_data: str = "data",
        campo_ticker: str = "ticker",
    ) -> list[ProblemaQualidade]:
        """Detecta gaps na série temporal de candles.

        Identifica dias úteis faltantes entre candles consecutivos.

        Args:
            candles: Lista de dicionários com os dados dos candles.
            campo_data: Nome do campo com a data.
            campo_ticker: Nome do campo com o ticker.

        Returns:
            Lista de problemas de gap detectados.

        """
        problemas: list[ProblemaQualidade] = []
        if len(candles) < 2:
            return problemas

        candles_ordenados = sorted(candles, key=lambda c: c[campo_data])

        for i in range(1, len(candles_ordenados)):
            data_anterior = candles_ordenados[i - 1][campo_data]
            data_atual = candles_ordenados[i][campo_data]
            ticker = candles_ordenados[i].get(campo_ticker, "DESCONHECIDO")

            dias_diff = (data_atual - data_anterior).days

            if dias_diff > 1:
                dias_uteis_faltantes = self._contar_dias_uteis(
                    data_anterior + timedelta(days=1),
                    data_atual - timedelta(days=1),
                )
                if dias_uteis_faltantes > 0:
                    problemas.append(
                        ProblemaQualidade(
                            tipo=TipoProblemaQualidade.GAP_TEMPORAL,
                            severidade=SeveridadeQualidade.AVISO,
                            ticker=ticker,
                            data=data_atual,
                            descricao=(
                                f"Gap de {dias_uteis_faltantes} dia(s) útil(is) entre "
                                f"{data_anterior} e {data_atual}"
                            ),
                            detalhes={
                                "data_anterior": str(data_anterior),
                                "data_atual": str(data_atual),
                                "dias_uteis_faltantes": dias_uteis_faltantes,
                            },
                        )
                    )

        return problemas

    def detectar_duplicidades(
        self,
        candles: list[dict[str, Any]],
        campo_data: str = "data",
        campo_ticker: str = "ticker",
    ) -> list[ProblemaQualidade]:
        """Detecta candles duplicados para o mesmo ativo e data.

        Args:
            candles: Lista de dicionários com os dados dos candles.
            campo_data: Nome do campo com a data.
            campo_ticker: Nome do campo com o ticker.

        Returns:
            Lista de problemas de duplicidade detectados.

        """
        problemas: list[ProblemaQualidade] = []
        vistos: set[tuple[str, date | None]] = set()

        for candle in candles:
            ticker = candle.get(campo_ticker, "DESCONHECIDO")
            data = candle.get(campo_data)
            chave = (ticker, data)

            if chave in vistos:
                problemas.append(
                    ProblemaQualidade(
                        tipo=TipoProblemaQualidade.DUPLICIDADE,
                        severidade=SeveridadeQualidade.ERRO,
                        ticker=ticker,
                        data=data,
                        descricao=f"Candle duplicado para {ticker} em {data}",
                        detalhes={"ticker": ticker, "data": str(data)},
                    )
                )
            else:
                vistos.add(chave)

        return problemas

    def detectar_outliers_preco(
        self,
        candles: list[dict[str, Any]],
        campo_fechamento: str = "fechamento",
        campo_ticker: str = "ticker",
        campo_data: str = "data",
    ) -> list[ProblemaQualidade]:
        """Detecta outliers de preço baseado em variação diária excessiva.

        Usa o retorno diário para identificar variações acima do limiar.

        Args:
            candles: Lista de dicionários com os dados dos candles.
            campo_fechamento: Nome do campo com o preço de fechamento.
            campo_ticker: Nome do campo com o ticker.
            campo_data: Nome do campo com a data.

        Returns:
            Lista de problemas de outlier detectados.

        """
        problemas: list[ProblemaQualidade] = []
        if len(candles) < 2:
            return problemas

        candles_ordenados = sorted(candles, key=lambda c: c[campo_data])

        for i in range(1, len(candles_ordenados)):
            preco_anterior = candles_ordenados[i - 1][campo_fechamento]
            preco_atual = candles_ordenados[i][campo_fechamento]
            ticker = candles_ordenados[i].get(campo_ticker, "DESCONHECIDO")
            data = candles_ordenados[i].get(campo_data)

            if preco_anterior == 0:
                continue

            variacao = abs((preco_atual - preco_anterior) / preco_anterior)
            if variacao > self.limiar_outlier_preco:
                problemas.append(
                    ProblemaQualidade(
                        tipo=TipoProblemaQualidade.OUTLIER_PRECO,
                        severidade=SeveridadeQualidade.AVISO,
                        ticker=ticker,
                        data=data,
                        descricao=(
                            f"Variação de preço fora do padrão: {variacao * 100:.2f}% "
                            f"({preco_anterior} -> {preco_atual})"
                        ),
                        detalhes={
                            "preco_anterior": str(preco_anterior),
                            "preco_atual": str(preco_atual),
                            "variacao_percentual": str(variacao * 100),
                        },
                    )
                )

        return problemas

    def detectar_outliers_volume(
        self,
        candles: list[dict[str, Any]],
        campo_volume: str = "volume",
        campo_ticker: str = "ticker",
        campo_data: str = "data",
    ) -> list[ProblemaQualidade]:
        """Detecta outliers de volume baseado no volume médio móvel.

        Args:
            candles: Lista de dicionários com os dados dos candles.
            campo_volume: Nome do campo com o volume.
            campo_ticker: Nome do campo com o ticker.
            campo_data: Nome do campo com a data.

        Returns:
            Lista de problemas de outlier de volume detectados.

        """
        problemas: list[ProblemaQualidade] = []
        if len(candles) < 3:
            return problemas

        candles_ordenados = sorted(candles, key=lambda c: c[campo_data])
        volumes = [c[campo_volume] for c in candles_ordenados if c[campo_volume] is not None]

        if len(volumes) < 3:
            return problemas

        volume_medio = sum(volumes) / len(volumes)

        for candle in candles_ordenados:
            volume = candle[campo_volume]
            ticker = candle.get(campo_ticker, "DESCONHECIDO")
            data = candle.get(campo_data)

            if volume is None or volume_medio == 0:
                continue

            if volume > volume_medio * self.limiar_outlier_volume:
                problemas.append(
                    ProblemaQualidade(
                        tipo=TipoProblemaQualidade.OUTLIER_VOLUME,
                        severidade=SeveridadeQualidade.INFO,
                        ticker=ticker,
                        data=data,
                        descricao=(f"Volume acima do padrão: {volume} vs média {volume_medio:.0f}"),
                        detalhes={
                            "volume": str(volume),
                            "volume_medio": str(volume_medio),
                            "multiplo": str(volume / volume_medio),
                        },
                    )
                ) if volume > 0 else None

        return problemas

    def validar_integridade_referencial(
        self,
        candles: list[dict[str, Any]],
        ativos_validos: set[str],
        campo_ticker: str = "ticker",
    ) -> list[ProblemaQualidade]:
        """Valida se todos os tickers nos candles existem no cadastro de ativos.

        Args:
            candles: Lista de dicionários com os dados dos candles.
            ativos_validos: Conjunto de tickers válidos.
            campo_ticker: Nome do campo com o ticker.

        Returns:
            Lista de problemas de integridade referencial.

        """
        problemas: list[ProblemaQualidade] = []
        for candle in candles:
            ticker = candle.get(campo_ticker, "DESCONHECIDO")
            if ticker not in ativos_validos:
                problemas.append(
                    ProblemaQualidade(
                        tipo=TipoProblemaQualidade.INTEGRIDADE_REFERENCIAL,
                        severidade=SeveridadeQualidade.ERRO,
                        ticker=ticker,
                        data=candle.get("data"),
                        descricao=f"Ticker {ticker} não cadastrado no universo de ativos",
                        detalhes={"ticker": ticker},
                    )
                )
        return problemas

    def gerar_relatorio(
        self,
        ticker: str,
        problemas: list[ProblemaQualidade],
    ) -> RelatorioQualidade:
        """Gera um relatório consolidado de qualidade para um ticker.

        Args:
            ticker: Código do ativo.
            problemas: Lista de problemas detectados.

        Returns:
            Relatório de qualidade consolidado.

        """
        relatorio = RelatorioQualidade(
            ticker=ticker,
            data_analise=date.today().isoformat(),
        )
        for problema in problemas:
            relatorio.adicionar_problema(problema)
        return relatorio

    def _contar_dias_uteis(self, data_inicio: date, data_fim: date) -> int:
        """Conta dias úteis (segunda a sexta) entre duas datas."""
        if data_inicio > data_fim:
            return 0
        count = 0
        atual = data_inicio
        while atual <= data_fim:
            if atual.weekday() < 5:
                count += 1
            atual += timedelta(days=1)
        return count


__all__ = [
    "DataQualityEngine",
    "ProblemaQualidade",
    "RelatorioQualidade",
    "SeveridadeQualidade",
    "TipoProblemaQualidade",
]
