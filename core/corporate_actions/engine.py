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
        return self.pit.verificar_evento_corporativo_acesso(
            data_evento, data_divulgacao, data_disponibilizacao
        )

    def obter_eventos_disponiveis(
        self,
        data_inicio: date | None = None,
        data_fim: date | str | None = None,
        tipo: str | None = None,
        ticker: str | None = None,
    ) -> list[dict[str, Any]]:
        """Retorna eventos corporativos disponíveis para divulgação até data_inicio.

        Parâmetros posicionais legados: data_fim pode ser passado como ticker.
        """
        if isinstance(data_fim, str):
            ticker = data_fim
            data_fim = None
        eventos = self._eventos
        resultado = []
        for evento in eventos:
            if ticker is not None and evento.get("ticker") != ticker:
                continue
            data_evento = evento.get("data_evento")
            if data_evento is None:
                continue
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
            resultado.append(
                {
                    "id": evento.get("id"),
                    "ticker": evento.get("ticker"),
                    "tipo": evento.get("tipo"),
                    "data_evento": data_evento,
                    "valor": evento.get("valor"),
                    "fator": evento.get("fator"),
                    "data_declaracao": evento.get("data_declaracao"),
                    "data_divulgacao": data_divulgacao
                    if data_divulgacao is not None
                    else evento.get("data_divulgacao"),
                    "data_disponibilizacao": data_disponibilizacao
                    if data_disponibilizacao is not None
                    else evento.get("data_disponibilizacao"),
                    "origem": evento.get("origem"),
                    "versao": evento.get("versao"),
                    "data_coleta": evento.get("data_coleta"),
                }
            )
        return sorted(resultado, key=lambda r: r["data_evento"])

    def calcular_fator_ajuste_provento(
        self, preco_original: Decimal, fator: Decimal
    ) -> FatorAjuste:
        """Reduz o preço pelo valor pago (dividendo, JCP, provento).

        Preço é reduzido pelo fator: preco_ajustado = preco_original - fator.
        Volume permanece inalterado.
        """
        preco_ajustado = preco_original - fator
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1"),
            fator_volume=Decimal("1"),
            descricao="Dividendo/JCP/Provento fator",
        )

    def calcular_fator_ajuste_jcp(self, preco_original: Decimal, fator: Decimal) -> FatorAjuste:
        """Reduz o preço pelo fator JCP.

        Preço é reduzido pelo fator JCP: preco_ajustado = preco_original - fator.
        Volume permanece inalterado.
        """
        preco_ajustado = preco_original - fator
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1"),
            fator_volume=Decimal("1"),
            descricao="JCP fator",
        )

    def calcular_fator_ajuste_bonificacao(
        self, preco_original: Decimal, fator: Decimal
    ) -> FatorAjuste:
        """Aumenta o volume e reduz o preço proporcionalmente para bonificação.

        Preço = preco_original / fator, volume = volume * fator.
        """
        preco_ajustado = preco_original / fator
        return FatorAjuste(
            preco_ajustado=preco_ajustado,
            volume_ajustado=0,
            fator_preco=Decimal("1") / fator,
            fator_volume=fator,
            descricao="Bonificação fator",
        )

    def calcular_serie_retorno_total(
        self,
        precos: list[Decimal],
        proventos_por_periodo: list[Decimal] | None = None,
    ) -> list[Decimal]:
        """Calcula a série de RETORNO TOTAL a partir de preços e proventos.

        Separação explícita (auditoria):
        - Série de PREÇOS ajustados (ajustar_candle): exclui proventos (preço
          é reduzido pelo dividendo/JCP).
        - Série de RETORNO TOTAL: inclui os proventos no retorno.

        Retorno total em cada período t: (P_t + D_t - P_{t-1}) / P_{t-1},
        onde D_t é o provento distribuído no período t. A série acumulada de
        retorno total é construída a partir destes retornos.

        Args:
            precos: Preços de fechamento por período (ordem cronológica).
            proventos_por_periodo: Proventos por período (mesmo comprimento),
                em unidades monetárias por ação. None/[] = sem proventos.

        Returns:
            Lista de retornos percentuais por período (o primeiro é 0.0,
            sem período anterior).

        """
        if not precos:
            return []
        if proventos_por_periodo is None:
            proventos_por_periodo = [Decimal("0")] * len(precos)
        if len(proventos_por_periodo) != len(precos):
            # Alinhamento: se menor, preenche com zero no final; se maior, trunca
            if len(proventos_por_periodo) < len(precos):
                proventos_por_periodo = list(proventos_por_periodo) + [Decimal("0")] * (
                    len(precos) - len(proventos_por_periodo)
                )
            else:
                proventos_por_periodo = proventos_por_periodo[: len(precos)]
        retornos: list[Decimal] = [Decimal("0")]
        for i in range(1, len(precos)):
            p_anterior = precos[i - 1]
            if p_anterior <= 0:
                retornos.append(Decimal("0"))
                continue
            retorno = (precos[i] + proventos_por_periodo[i] - p_anterior) / p_anterior
            retornos.append(retorno)
        return retornos

    def _validar_integridade_ohlc(
        self,
        abertura: Decimal,
        maxima: Decimal,
        minima: Decimal,
        fechamento: Decimal,
    ) -> list[str]:
        """Valida integridade OHLC de um candle ajustado.

        Regras: max >= max(abertura, fechamento), min <= min(abertura, fechamento),
        max >= min, e valores finitos/positivos onde aplicável.
        Retorna lista de problemas (vazia = OK).
        """
        problemas: list[str] = []
        if maxima < minima:
            problemas.append("maxima < minima")
        if maxima < max(abertura, fechamento):
            problemas.append("maxima < max(abertura, fechamento)")
        if minima > min(abertura, fechamento):
            problemas.append("minima > min(abertura, fechamento)")
        if minima <= 0 or maxima <= 0 or fechamento <= 0 or abertura <= 0:
            problemas.append("preços não positivos")
        # Ajuste multiplicativo não deve criar OHLC inconsistente
        return problemas

    def _calculadora_ajuste(
        self,
        tipo: str,
        factor: Decimal,
        candle: Candle,
    ) -> tuple[Decimal, Decimal, Decimal, Decimal, int | Decimal, Decimal]:
        """Calcula OHLC ajustado, volume e volume financeiro após aplicação do evento.

        Regra fundamental: todos os preços (abertura, máxima, mínima, fechamento)
        utilizam o MESMO fator de ajuste coerente. volume_financeiro = preco * volume.
        Em eventos que alteram preço e quantidade, o volume financeiro é recalculado.
        """
        volume_new: int | Decimal
        if tipo == "desdobramento":
            # Desdobramento: preço divide, volume multiplica
            # Ex: split 2:1 -> preço / 2, volume * 2
            abertura_new = candle.abertura / factor
            maxima_new = candle.maxima / factor
            minima_new = candle.minima / factor
            fechamento_new = candle.fechamento / factor
            volume_new = candle.volume * factor
            volume_financeiro_new = fechamento_new * volume_new
        elif tipo == "grupamento":
            # Grupamento: preço multiplica, volume divide
            # Ex: grupamento 10:1 -> preço * 10, volume / 10
            abertura_new = candle.abertura * factor
            maxima_new = candle.maxima * factor
            minima_new = candle.minima * factor
            fechamento_new = candle.fechamento * factor
            volume_new = candle.volume / factor if factor != 0 else candle.volume
            volume_financeiro_new = fechamento_new * volume_new
        elif tipo == "bonificacao":
            # Bonificação: similar a desdobramento (ação gratuita)
            # Ex: bonificação 10% -> fator 1.1, preço / 1.1, volume * 1.1
            abertura_new = candle.abertura / factor
            maxima_new = candle.maxima / factor
            minima_new = candle.minima / factor
            fechamento_new = candle.fechamento / factor
            volume_new = candle.volume * factor
            volume_financeiro_new = fechamento_new * volume_new
        elif tipo in ("dividendo", "jcp", "provento"):
            # Proventos em dinheiro: apenas redução de preço, volume inalterado
            abertura_new = candle.abertura - factor
            maxima_new = candle.maxima - factor
            minima_new = candle.minima - factor
            fechamento_new = candle.fechamento - factor
            volume_new = candle.volume
            volume_financeiro_new = fechamento_new * volume_new
        else:
            abertura_new = candle.abertura
            maxima_new = candle.maxima
            minima_new = candle.minima
            fechamento_new = candle.fechamento
            volume_new = candle.volume
            volume_financeiro_new = candle.volume_financeiro
        return (
            abertura_new,
            maxima_new,
            minima_new,
            fechamento_new,
            volume_new,
            volume_financeiro_new,
        )

    def _obter_factor(self, event: dict[str, Any], tipo: str) -> tuple[Decimal, bool]:
        """Extrai e valida o fator do evento. Retorna (factor, ok)."""
        factor = event.get("fator")
        if factor is None and "valor" in event and tipo in ("dividendo", "jcp", "provento"):
            factor = event.get("valor")
        if factor is None:
            return Decimal("0"), False
        if not isinstance(factor, Decimal):
            try:
                factor = Decimal(str(factor))
            except Exception:
                return Decimal("0"), False
        if factor <= 0:
            return Decimal("0"), False
        return factor, True

    def _verificar_pit(
        self, event: dict[str, Any], data_simulacao: date | None = None
    ) -> ResultadoAcesso:
        """Verifica point-in-time do evento e retorna ResultadoAcesso."""
        data_evento = event.get("data_evento")
        if data_evento is None:
            return ResultadoAcesso(
                status=AcessoTemporal.QUARANTENA,
                motivo="Evento sem data de evento (data_evento ausente)",
                em_quarentena=True,
            )
        if data_simulacao is not None:
            self.pit.definir_data_referencia(data_simulacao)
        return self.pit.verificar_evento_corporativo_acesso(
            data_evento,
            event.get("data_divulgacao"),
            event.get("data_disponibilizacao"),
        )

    async def ajustar_candle(
        self, candle: Candle, event: dict[str, Any], data_simulacao: date | None = None
    ) -> tuple[Candle, Decimal | None]:
        """Ajusta um candle de mercado segundo um evento corporativo.

        Parâmetros
        ----------
        candle : Candle
            Candle original OHLCV.
        event : dict
            Dicionário com chaves: id, ticker, tipo, data_evento, valor, fator, ...
        data_simulacao : date | None
            Data de referência da simulação (pode ser usada como data_referencia do evento).

        Retorna
            Tupla (candle_ajustado, fator).
            O candle_ajustado tem os campos OHLCV atualizados, versao incrementada,
            metadados temporais atualizados e marcação ajustado=True.
            Se o evento não puder ser acessado no momento da simulação (PIT),
            retorna o candle original e fator None.

        """
        import copy

        if candle is None or event is None:
            return candle, None

        try:
            Decimal(str(candle.fechamento))
        except Exception:
            return candle, None

        tipo = str(event.get("tipo", "")).strip().lower()

        factor, ok = self._obter_factor(event, tipo)
        if not ok:
            return candle, None
        assert factor is not None

        abertura_new, maxima_new, minima_new, fechamento_new, volume_new, volume_financeiro_new = (
            self._calculadora_ajuste(tipo, factor, candle)
        )

        # Valida integridade OHLC do ajuste (evita criar candle inconsistente)
        problemas_ohlc = self._validar_integridade_ohlc(
            abertura_new, maxima_new, minima_new, fechamento_new
        )
        if problemas_ohlc:
            # Quarentena: não promove candle inconsistente
            return candle, None

        result = self._verificar_pit(event, data_simulacao)

        if result.status != AcessoTemporal.PERMITIDO:
            return candle, None

        # Verifica se o evento já foi aplicado a este candle (idempotência)
        eventos_aplicados = getattr(candle, "eventos_aplicados_ids", None)
        if eventos_aplicados and event.get("id") in eventos_aplicados:
            return candle, None

        # Verifica se o ticker do evento corresponde ao ticker do candle
        if candle.ticker and event.get("ticker") and candle.ticker != event.get("ticker"):
            return candle, None

        # Copia o candle original para não alterá-lo
        ajuste = copy.copy(candle)
        ajuste.abertura = abertura_new
        ajuste.maxima = maxima_new
        ajuste.minima = minima_new
        ajuste.fechamento = fechamento_new
        ajuste.volume = int(volume_new)
        ajuste.volume_financeiro = volume_financeiro_new
        ajuste.versao = (candle.versao or 1) + 1
        ajuste.data_referencia = data_simulacao if data_simulacao is not None else candle.data
        ajuste.data_divulgacao = event.get("data_divulgacao")
        ajuste.data_disponibilizacao = event.get("data_disponibilizacao")
        ajuste.data_coleta = datetime.now()
        ajuste.origem = "ajustado"
        ajuste.ajustado = True
        ajuste.evento_corporativo_id = event.get("id")
        # Atualiza lista de eventos aplicados para idempotência
        eventos_aplicados = list(getattr(ajuste, "eventos_aplicados_ids", []) or [])
        if event.get("id") not in eventos_aplicados:
            eventos_aplicados.append(event.get("id"))
        ajuste.eventos_aplicados_ids = eventos_aplicados

        return ajuste, factor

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
