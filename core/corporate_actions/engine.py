"""Corporate Actions Engine.

Responsável por gerenciar eventos corporativos (dividendos, juros sobre
capital próprio, bonificações, desdobramentos, grupamentos, subscrições,
fusões, incorporações, alterações de ticker) com controle point-in-time.

A engine fornece métodos para:
- Registrar e consultar eventos corporativos
- Ajustar preços históricos de candles (retroativos e forward)
- Verificar se um evento pode ser acessado em uma data de referência
- Calcular fatores de ajuste para desdobramentos e grupamentos
- Persistir candles ajustados preservando os originais
"""

from datetime import date, datetime
from decimal import Decimal
from typing import Any

from core.market_data.models import Candle
from core.market_data.repository import CandleRepository
from core.point_in_time.manager import (
    AcessoTemporal,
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
                de candles ajustados. Se None, os candles ajustados não
                são persistidos.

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
    ) -> ResultadoAcesso:
        """Verifica se um evento corporativo pode ser acessado na data de simulação.

        Regras point-in-time:
        - O evento só pode ser usado se sua data de divulgação for <= data da simulação.
        - Se o evento é do futuro (data_evento > data_simulacao), está bloqueado.
        """
        return self.pit.verificar_evento_corporativo_acesso(data_evento, data_divulgacao)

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
            volume_ajustado=0,  # Será calculado pelo chamador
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
        fator_volume = Decimal("1") / fator_grupamento
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=fator_grupamento,
            fator_volume=fator_volume,
            descricao=f"Grupamento fator {fator_grupamento}",
        )

    def calcular_fator_ajuste_provento(
        self,
        preco_original: Decimal,
        valor_provento: Decimal,
    ) -> FatorAjuste:
        """Calcula fator de ajuste para proventos (dividendo, JCP).

        Proventos reduzem o preço pelo valor pago por ação. O volume não muda.
        Não se aplica a bonificação (use calcular_fator_ajuste_bonificacao).
        """
        preco_ajustado = preco_original - valor_provento
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1"),
            fator_volume=Decimal("1"),
            descricao=f"Provento valor {valor_provento}",
        )

    def calcular_fator_ajuste_bonificacao(
        self,
        preco_original: Decimal,
        fator_bonificacao: Decimal,
    ) -> FatorAjuste:
        """Calcula fator de ajuste para bonificação de ações.

        Em uma bonificação, novas ações são emitidas gratuitamente aos acionistas.
        O preço é dividido pelo fator (1 + ratio_bonus) e o volume é multiplicado.
        Ex: bonificação 1:0.5 -> fator 1.5, preço dividido por 1.5, volume ×1,5.
        Matematicamente equivalente a um desdobramento com o mesmo fator.
        """
        preco_ajustado = preco_original / fator_bonificacao
        fator_volume = fator_bonificacao
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1") / fator_bonificacao,
            fator_volume=fator_volume,
            descricao=f"Bonificação fator {fator_bonificacao}",
        )

    async def ajustar_candle(
        self,
        candle: Candle,
        evento: dict[str, Any],
        data_simulacao: date,
        salvar: bool = False,
        candle_original_id: str | None = None,
    ) -> tuple[Candle, FatorAjuste | None]:
        """Ajusta um candle com base em um evento corporativo.

        Verifica point-in-time antes de aplicar o ajuste. Se o evento não
        puder ser acessado na data de simulação, retorna o candle inalterado.

        O candle original NÃO é modificado. Um novo candle ajustado é criado
        e, se ``salvar`` for True e houver repositório, é persistido.

        Args:
            candle: Candle a ser ajustado.
            evento: Dicionário com o evento corporativo.
            data_simulacao: Data da simulação.
            salvar: Se True, persiste o candle ajustado no repositório.
            candle_original_id: ID do candle original (para rastreamento de linhagem).

        Returns:
            Tupla com (candle ajustado ou original, fator de ajuste ou None).

        """
        resultado = self.verificar_acesso_evento(
            data_simulacao,
            evento["data_evento"],
            evento.get("data_divulgacao"),
        )
        if resultado.status != AcessoTemporal.PERMITIDO:
            return candle, None

        tipo = evento["tipo"]
        fator = evento.get("fator")
        valor = evento.get("valor")

        if tipo == "desdobramento" and fator:
            ajuste = self.calcular_fator_ajuste_desdobramento(candle.fechamento, fator)
        elif tipo == "grupamento" and fator:
            ajuste = self.calcular_fator_ajuste_grupamento(candle.fechamento, fator)
        elif tipo == "bonificacao" and fator:
            ajuste = self.calcular_fator_ajuste_bonificacao(candle.fechamento, fator)
        elif tipo in ("dividendo", "jcp") and valor is not None:
            ajuste = self.calcular_fator_ajuste_provento(candle.fechamento, valor)
        else:
            # Evento não ajusta preço do candle diretamente
            return candle, None

        # Calcular volume ajustado mantendo integridade do volume financeiro
        volume_ajustado = int(candle.volume * ajuste.fator_volume)
        # volume_financeiro = volume * preço médio. Após ajuste:
        # volume_financeiro_ajustado = volume_ajustado * preco_medio_ajustado
        # Para manter integridade, recalcular com preço ajustado
        preco_medio_original = (
            candle.volume_financeiro / candle.volume if candle.volume > 0 else Decimal("0")
        )
        preco_medio_ajustado = preco_medio_original * ajuste.fator_preco
        volume_financeiro_ajustado = volume_ajustado * preco_medio_ajustado

        novo_candle = Candle(
            ativo_id=candle.ativo_id,
            ticker=candle.ticker,
            data=candle.data,
            frequencia=candle.frequencia,
            abertura=candle.abertura * ajuste.fator_preco,
            maxima=candle.maxima * ajuste.fator_preco,
            minima=candle.minima * ajuste.fator_preco,
            fechamento=candle.fechamento * ajuste.fator_preco,
            volume=volume_ajustado,
            volume_financeiro=volume_financeiro_ajustado,
            qtd_negocios=candle.qtd_negocios,
            data_referencia=candle.data_referencia,
            data_divulgacao=candle.data_divulgacao,
            data_disponibilizacao=candle.data_disponibilizacao,
            data_coleta=datetime.now(),
            versao=(candle.versao or 1) + 1,
            origem=candle.origem,
        )

        if salvar and self.candle_repository is not None:
            novo_candle = await self.candle_repository.criar_ajustado(
                novo_candle,
                candle_original_id=candle_original_id or candle.id,
                evento_corporativo_id=evento.get("id"),
            )

        return novo_candle, ajuste

    def obter_eventos_disponiveis(
        self,
        data_simulacao: date,
        ticker: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retorna eventos corporativos acessíveis na data de simulação.

        Apenas eventos com data de divulgação <= data da simulação são
        retornados, respeitando point-in-time.
        """
        eventos = self.listar_eventos(ticker=ticker)
        disponiveis = []
        for evento in eventos:
            resultado = self.verificar_acesso_evento(
                data_simulacao,
                evento["data_evento"],
                evento.get("data_divulgacao"),
            )
            if resultado.status == AcessoTemporal.PERMITIDO:
                disponiveis.append(evento)
        return disponiveis

    def limpar_eventos(self) -> None:
        """Remove todos os eventos registrados (útil para testes)."""
        self._eventos = []


__all__ = [
    "CorporateActionsEngine",
    "FatorAjuste",
]
