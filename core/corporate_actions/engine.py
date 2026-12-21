"""Corporate Actions Engine.

ResponsÃ¡vel por gerenciar eventos corporativos (dividendos, juros sobre
capital prÃ³prio, bonificaÃ§Ãµes, desdobramentos, grupamentos, subscriÃ§Ãµes,
fusÃµes, incorporacoes, alteracoes de ticker) com controle point-in-time.

A engine fornece mÃ©todos para:
- Registrar e consultar eventos corporativos
- Ajustar preços historÃ³icos de candles (retroativos e forward)
- Verificar se um evento corporativo pode ser acessado em uma data de referÃªcia
- Calcular fatores de ajuste para desdobramentos e grupamentos
- Persistir candles ajustados preservando os originais
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from core.market_data.repository import CandleRepository
from core.point_in_time.manager import (
    PointInTimeManager,
    ResultadoAcesso,
)


class FatorAjuste:
    """Resultado do cálculo de fator de ajuste para um evento corporativo."""

    def __init__(
        self,
        preco_ajustado: Decimal,
        volume_ajustado: int,
        fator_preco: Decimal,
        fator_volume: Decimal,
        descricao: str,
    ):
        """Inicializa o fator de ajuste."""
        self.preco_ajustado = preco_ajustado
        self.volume_ajustado = volume_ajustado
        self.fator_preco = fator_preco
        self.fator_volume = fator_volume
        self.descricao = descricao

    def __repr__(self) -> str:
        """Representação em string do fator de ajuste."""
        return (
            f"<FatorAjuste(preco={self.preco_ajustado}, volume={self.volume_ajustado}, "
            f"fator_preco={self.fator_preco}, fator_volume={self.fator_volume})>"
        )


class CorporateActionsEngine:
    """Engine de eventos corporativos com controle point-in-time."""

    def __init__(
        self,
        pit_manager: PointInTimeManager | None = None,
        candle_repository: CandleRepository | None = None,
    ):
        """Inicializa o engine.

        Args:
            pit_manager: Gerenciador point-in-time. Se None, cria um novo
                em modo tempo real.
            candle_repository: Repositório de candles para persistência
                de candles ajustados. Se None, os candles ajustados nÃ£o
                sÃ£o persistidos.

        """
        self.pit = pit_manager or PointInTimeManager()
        self.candle_repository = candle_repository
        self._eventos: list[dict[str, Any]] = []

    def registrar_evento(
        self,
        ticker: str,
        tipo: str,
        data_evento: date,
        valor: Decimal | None = None,
        fator: Decimal | None = None,
        data_declaracao: date | None = None,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
        origem: str = "stub",
        versao: int = 1,
    ) -> dict[str, Any]:
        """Registra um evento corporativo.

        Args:
            ticker: Código do ativo.
            tipo: Tipo do evento (dividendo, jcp, bonificacao, desdobramento,
                  grupamento, subssecao, fusao, incorporacao, alteracao_ticker).
            data_evento: Data do evento (ex: data_ex para dividendos).
            valor: Valor do evento (ex: valor do dividendo por ação).
            fator: Fator de ajuste (ex: 2.0 para desdobramento 2:1).
            data_declaracao: Data de declaração do evento.
            data_divulgacao: Data de divulgação pública.
            data_disponibilizacao: Data de disponibilização pelo provedor.
            origem: Provedor de origem.
            versao: Versão do dado.

        Returns:
            Dicionário com o evento registrado.

        """
        import uuid

        evento = {
            "id": str(uuid.uuid4()),
            "ticker": ticker,
            "tipo": tipo,
            "data_evento": data_evento,
            "valor": valor,
            "fator": fator,
            "data_declaracao": data_declaracao,
            "data_divulgacao": data_divulgacao,
            "data_disponibilizacao": data_disponibilizacao,
            "origem": origem,
            "versao": versao,
            "data_coleta": datetime.now(),
        }
        self._eventos.append(evento)
        return evento

    def listar_eventos(
        self,
        ticker: str | None = None,
        data_inicio: date | None = None,
        data_fim: date | None = None,
        tipo: str | None = None,
    ) -> list[dict[str, Any]]:
        """Lista eventos corporativos com filtros opcionais."""
        eventos = self._eventos
        if ticker:
            eventos = [e for e in eventos if e["ticker"] == ticker]
        if tipo:
            eventos = [e for e in eventos if e["tipo"] == tipo]
        if data_inicio:
            eventos = [e for e in eventos if e["data_evento"] >= data_inicio]
        if data_fim:
            eventos = [e for e in eventos if e["data_evento"] <= data_fim]
        return sorted(eventos, key=lambda e: e["data_evento"])

    def verificar_acesso_evento(
        self,
        data_simulacao: date,
        data_evento: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um evento corporativo pode ser acessado na data de simulação.

        Regras point-in-time:
        - O evento só pode ser usado se sua data de divulgação for <= data da simulação.
        - Se o evento é do futuro (data_evento > data_simulacao), está bloqueado.
        - Se a data_disponibilizacao estiver posterior à data de referência, bloqueado.
        """
        return self.pit.verificar_evento_corporativo_acesso(data_evento, data_divulgacao, data_disponibilizacao)

    def obter_eventos_disponiveis(self, data_inicio: date | None = None, data_fim: date | None = None, tipo: str | None = None):
        """Retorna eventos corporativos disponíveis para divulgação até data_inicio."""
        eventos = self._eventos
        resultado = []
        for evento in eventos:
            if evento.get("ticker") != (ticker if ticker else None):
                continue
            data_evento = evento.get("data_evento")
            data_divulgacao = evento.get("data_divulgacao")
            data_disponibilizacao = evento.get("data_disponibilizacao")
            if data_inicio is not None and data_evento > data_inicio:
                continue
            if data_fim is not None and data_evento < data_fim:
                continue
            if data_divulgacao is not None and data_divulgacao > data_inicio:
                continue
            if data_disponibilizacao is not None and data_disponibilizacao > data_inicio:
                continue
            resultado.append({
                "id": evento.get("id"),
                "ticker": evento.get("ticker"),
                "tipo": evento.get("tipo"),
                "data_evento": data_evento,
                "valor": evento.get("valor"),
                "fator": evento.get("fator"),
                "data_declaracao": evento.get("data_declaracao"),
                "data_divulgacao": data_divulgacao if data_divulgacao is not None else evento.get("data_divulgacao"),
                "data_disponibilizacao": data_disponibilizacao if data_disponibilizacao is not None else evento.get("data_disponibilizacao"),
                "origem": evento.get("origem"),
                "versao": evento.get("versao"),
                "data_coleta": evento.get("data_coleta"),
            })
        return sorted(resultado, key=lambda r: r["data_evento"])

    def calcular_fator_ajuste_desdobramento(
        self,
        preco_original: Decimal,
        fator_desdobramento: Decimal,
    ) -> FatorAjuste:
        """Calcula fator de ajuste para desdobramento.

        Em um desdobramento, o preço é dividido pelo fator e o volume é multiplicado.
        Ex: desdobramento 2:1 -> fator 2.0, preço pela metade, volume dobrado.
        """
        preco_ajustado = preco_original / fator_desdobramento
        fator_volume = fator_desdobramento
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1") / fator_desdobramento,
            fator_volume=fator_volume,
            descricao=f"Desdobramento fator {fator_desdobramento}",
        )

    def calcular_fator_ajuste_grupamento(
        self,
        preco_original: Decimal,
        fator_grupamento: Decimal,
    ) -> FatorAjuste:
        """Calcula fator de ajuste para grupamento.

        Em um grupamento, o preço é multiplicado pelo fator e o volume é dividido.
        Ex: grupamento 1:1000 -> fator 1000, preço multiplicado por 1000, volume dividido.
        """
        preco_ajustado = preco_original * fator_grupamento
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=fator_grupamento,
            fator_volume=Decimal("1") / fator_grupamento,
            descricao=f"Grupamento fator {fator_grupamento}",
        )
