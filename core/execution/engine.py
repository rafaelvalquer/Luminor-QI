"""Motor de execucao e contabilidade compartilhada (V5).

Unifica execucao e contabilidade para Backtest, Strategy Discovery, Especializacao
e Paper Trading. Principios:

- Execucao POR ATIVO: o sinal de um ativo usa o preco do proprio ativo (nunca
  preco de outro ativo), com defasagem por serie (por evento/indice).
- Custo/slippage aplicados UMA vez por execucao (entrada e saida).
- Stops/alvos com gap: se o preco atravessa o nivel, executa no preco do evento
  (gap realista), nao no nivel ideal.
- Mark-to-market e drawdown sobre a serie de patrimonio (inclui capital inicial).
- Reconciliacao: soma dos custos das ordens == custos_total; sem ordens
  invalidas; patrimonio finito/positivo.
- Nunca cria patrimonio artificial nem usa preco "fantasma".
- Aceita series OHLC completas (abertura/maxima/minima/fechamento) por ativo.
"""
from __future__ import annotations

MOTOR_VERSAO = "5.2.0"

import math
import uuid
from dataclasses import dataclass
from typing import Any, Callable, Optional, Sequence

from core.execution.models import (
    OrdemExecucao,
    PosicaoPaper,
    ResultadoExecucao,
    TradeLedger,
)

try:
    from core.macro.cdi import cdi_diario_decimal
except Exception:
    cdi_diario_decimal = None


@dataclass
class ExecucaoConfig:
    """Parametros compartilhados de execucao/custos."""

    capital_inicial: float = 1_000_000.0
    taxa_corretagem: float = 0.0030  # 0,3%
    taxa_emolumentos: float = 0.0030  # 0,3%
    slippage: float = 0.0010  # 0,1% por lado
    fator_alocacao: float = 0.10  # fracao do caixa por compra
    stop_pct: float = 0.05  # stop a 5% abaixo da entrada (0 = desliga)
    alvo_pct: float = 0.10  # alvo a 10% acima da entrada (0 = desliga)
    limite_liquidez: float | None = None  # max acoes por execucao; None = sem limite
    desfase_execucao: int = 1  # sinal no evento i executa no evento i+desfase
    taxa_cdi_diaria: Optional[dict] = None  # dict data -> taxa CDI diaria decimal (ex: 0.0004 = 0.04%)
    data_inicio: Optional[object] = None  # warmup: sem operacoes antes desta data


class MotorExecucao:
    """Executa series multiativo com contabilidade compartilhada.

    Aceita series completas OHLC: para cada ativo, uma sequencia de tuplos
    (timestamp, abertura, maxima, minima, fechamento). O sinal tem assinatura
    (ticker, ts, preco) -> int onde preco eh o fechamento do evento (para
    compatibilidade); a execucao usa a abertura para entrada, e as maximas/minimas
    para verificacao de stops/alvos (com gap).
    """

    def __init__(self, config: ExecucaoConfig | None = None) -> None:
        """Inicializa o motor com a configuracao de execucao/custos."""
        self.cfg = config or ExecucaoConfig()

    def executar(  # noqa: C901
        self,
        series: dict[str, Sequence[tuple[Any, ...]]],
        sinal: Callable[[str, object, float], int],
        strategy_id: Optional[str] = None,
        version_id: Optional[str] = None,
        gestor: Optional[Callable[[Any, object, dict, dict, dict, dict], None]] = None,
    ) -> ResultadoExecucao:
        cfg = self.cfg
        estado = _Estado(cfg)
        estado._strategy_id = strategy_id
        estado._version_id = version_id

        # Normaliza series: aceita (ts, close) ou (ts, open, high, low, close)
        # Se for 2 elementos, expande para OHLC com todos = close.
        norm_series: dict[str, list[tuple[Any, float, float, float, float]]] = {}
        for ticker, s in series.items():
            if not s:
                norm_series[ticker] = []
                continue
            primeiro = s[0]
            if len(primeiro) == 2:
                norm_series[ticker] = [
                    (ts, close, close, close, close) for ts, close in s
                ]
            elif len(primeiro) == 5:
                norm_series[ticker] = list(s)
            else:
                raise ValueError(f"Formato de serie invalido para {ticker}: {len(primeiro)} elementos")
        hist: dict[str, list[tuple[Any, float, float, float, float]]] = {
            t: sorted(norm_series[t], key=lambda x: x[0])
            for t in norm_series
        }
        todos_ts: list[object] = sorted(
            {ts for t in hist for ts, _, _, _, _ in hist[t]}
        )
        preco_atual: dict[str, float] = {}
        patrimonio_serie: list[float] = [cfg.capital_inicial]
        exposicao_serie: list[float] = [0.0]

        def patrimonio(precos: dict[str, float]) -> float:
            tot = estado.caixa
            for ticker, pos in estado.posicoes.items():
                p = precos.get(ticker, pos.preco_medio)
                tot += pos.quantidade * p
            return tot

        # Index: ticker -> {ts: (idx, (dd, ab, ma, mi, fe))} for O(1) lookup
        _idx_by_ts: dict[str, dict[object, tuple[int, tuple[Any, float, float, float, float]]]] = {}
        for ticker, serie in hist.items():
            d: dict[object, tuple[int, tuple[Any, float, float, float, float]]] = {}
            for i, candle in enumerate(serie):
                d[candle[0]] = (i, candle)
            _idx_by_ts[ticker] = d

        for ts in todos_ts:
            precos_ts: dict[str, float] = {}
            altas_ts: dict[str, float] = {}
            baixas_ts: dict[str, float] = {}
            aberturas_ts: dict[str, float] = {}
            for ticker in hist:
                entry = _idx_by_ts[ticker].get(ts)
                if entry is None:
                    continue
                _, (dd, ab, ma, mi, fe) = entry
                precos_ts[ticker] = fe
                altas_ts[ticker] = ma
                baixas_ts[ticker] = mi
                aberturas_ts[ticker] = ab
                preco_atual[ticker] = fe
            # Stop/alvo com gap: verifica usando maxima/minimas do candle.
            for ticker in hist:
                if ticker not in precos_ts:
                    continue
                st = estado.estado.get(ticker)
                if st is None or st["qtd"] <= 0:
                    continue
                stop = st["stop"]
                alvo = st["alvo"]
                minima = baixas_ts.get(ticker, stop)
                maxima = altas_ts.get(ticker, alvo)
                if stop is not None and minima <= stop:
                    # gap: prejuízo no pior caso (abertura abaixo do stop usa abertura)
                    preco_execucao = min(aberturas_ts.get(ticker, stop), stop)
                    estado.processar(ticker, -1, preco_execucao, ts, motivo="stop")
                elif alvo is not None and maxima >= alvo:
                    # gap a favor: se abertura já acima do alvo, executa na abertura
                    preco_execucao = max(aberturas_ts.get(ticker, alvo), alvo)
                    estado.processar(ticker, -1, preco_execucao, ts, motivo="alvo")
            # Warmup causal: sem operacoes antes de data_inicio. A curva de
            # patrimonio e o caixa continuam sendo marcados diariamente.
            _entrada_valida = cfg.data_inicio is None or ts >= cfg.data_inicio
            # Gestor de posicao (APM opcional): depois de stop/alvo, antes do sinal.
            if _entrada_valida and gestor is not None:
                gestor(estado, ts, precos_ts, altas_ts, baixas_ts, aberturas_ts)
            # Sinal defasado.
            if _entrada_valida:
                for ticker in hist:
                    if ticker not in precos_ts:
                        continue
                    st = estado.estado.setdefault(
                        ticker, {"qtd": 0.0, "entrada": 0.0, "stop": None, "alvo": None}
                    )
                    idx_info = _idx_by_ts[ticker].get(ts)
                    if idx_info is None:
                        continue
                    idx_hoje = idx_info[0]
                    idx_sinal_exec = idx_hoje - cfg.desfase_execucao
                    if idx_sinal_exec < 0:
                        continue
                    d_sig, _, _, _, p_sig = hist[ticker][idx_sinal_exec]
                    try:
                        acao = int(sinal(ticker, d_sig, p_sig))
                    except TypeError:
                        # Sinal no estilo API: (precos_lista, indice) -> int
                        acao = int(sinal([p_sig], idx_sinal_exec))
                    if acao == 0:
                        continue
                    # Compra apenas se nao tem posicao. Venda sempre processa
                    if acao > 0 and st["qtd"] > 0:
                        continue
                    estado.processar(ticker, acao, aberturas_ts.get(ticker, precos_ts[ticker]), ts, motivo="sinal")
            # Remuneracao do caixa pelo CDI (aplica sobre o caixa remanescente apos todas as operacoes do dia).
            if cfg.taxa_cdi_diaria is not None:
                taxa_dia = cfg.taxa_cdi_diaria.get(ts, 0.0)
                if taxa_dia and taxa_dia != 0.0:
                    estado.caixa *= (1.0 + taxa_dia)
            # Marcacao a mercado.
            pat = patrimonio(preco_atual)
            patrimonio_serie.append(pat)
            expo = 0.0
            if pat > 0:
                expo = sum(p.quantidade * preco_atual.get(t, p.preco_medio)
                           for t, p in estado.posicoes.items()) / pat
            exposicao_serie.append(expo)

        # Liquida posicoes finais no ultimo preco de cada ativo.
        if todos_ts:
            ultimo = todos_ts[-1]
            for ticker in list(estado.posicoes.keys()):
                ultimo_candle = hist[ticker][-1]
                preco_liq = ultimo_candle[4]  # fechamento do último pregão
                estado.processar(ticker, -1, preco_liq, ultimo, motivo="liquidacao_final")

        caixa_final = estado.caixa
        patrimonio_final = patrimonio(preco_atual)
        resultado = ResultadoExecucao(
            capital_inicial=cfg.capital_inicial,
            caixa_final=caixa_final,
            posicoes=estado.posicoes,
            ordens=estado.ordens,
            custos_total=estado.custos_total,
            patrimonio_final=patrimonio_final,
            patrimonio_serie=patrimonio_serie,
            datas_serie=list(todos_ts),
            exposicao_serie=exposicao_serie,
            turnover=(sum(o.quantidade * o.preco_execucao for o in estado.ordens) / cfg.capital_inicial)
            if cfg.capital_inicial else 0.0,
            alertas=estado.alertas,
            rejeitadas=estado.rejeitadas,
            trade_ledger=list(estado.trade_ledger),
            strategy_id=strategy_id,
            version_id=version_id,
        )
        # Drawdown sobre a equity curve completa.
        if len(patrimonio_serie) >= 2:
            peak = patrimonio_serie[0]
            max_dd = 0.0
            for p in patrimonio_serie:
                peak = max(peak, p)
                if peak > 0:
                    max_dd = max(max_dd, (peak - p) / peak)
            resultado.max_drawdown = max_dd * 100
        resultado.reconciliado = _reconciliou(
            caixa_final, estado.posicoes, preco_atual, estado.custos_total, estado.ordens
        )
        return resultado


class _Estado:
    """Estado mutavel da execucao (caixa, posicoes, custos, ordens)."""

    def __init__(self, cfg: ExecucaoConfig) -> None:
        self._cfg = cfg
        self.caixa = cfg.capital_inicial
        self.posicoes: dict[str, PosicaoPaper] = {}
        self.ordens: list[OrdemExecucao] = []
        self.custos_total = 0.0
        self.alertas: list[str] = []
        self.rejeitadas: list[OrdemExecucao] = []
        self.estado: dict[str, dict[str, Any]] = {}  # por ticker: qtd, entrada, stop, alvo
        self.trade_ledger: list[TradeLedger] = []  # ledger de trades fechados
        self.trade_aberto: dict[str, TradeLedger] = {}  # por ticker: trade aberto
        self._strategy_id: Optional[str] = None
        self._version_id: Optional[str] = None

    def processar(self, ticker: str, acao: int, preco: float, ts: object,
                  motivo: str = "sinal") -> None:
        cfg = self._cfg
        st = self.estado.setdefault(
            ticker, {"qtd": 0.0, "entrada": 0.0, "stop": None, "alvo": None}
        )
        if acao > 0:
            if st["qtd"] > 0:
                return  # uma posicao por ativo
            # Sem alavancagem: alocação limitada ao caixa (fator <= 1).
            fator = min(cfg.fator_alocacao, 1.0)
            if cfg.fator_alocacao > 1.0:
                self.alertas.append(f"fator_alocacao_limitado:{ticker}:{cfg.fator_alocacao}->1.0")
            preco_e = preco * (1 + cfg.slippage)
            alocado = self.caixa * fator
            qtd = alocado / preco_e
            taxa = cfg.taxa_corretagem + cfg.taxa_emolumentos
            # Caixa insuficiente: nunca negativar o caixa; reduzir quantidade
            # ao máximo que o caixa cobre com custos.
            denom = preco_e * (1.0 + taxa)
            maximo_affordable = self.caixa / denom if denom > 0 else 0.0
            if maximo_affordable <= 0:
                self.alertas.append(f"caixa_insuficiente:{ticker}:{ts}")
                self.rejeitadas.append(
                    OrdemExecucao(ticker, "compra", 0.0, preco, preco_e, 0.0, ts,
                                  observacoes="caixa insuficiente",
                                  strategy_id=getattr(self, "_strategy_id", None),
                                  version_id=getattr(self, "_version_id", None))
                )
                return
            qtd = min(qtd, maximo_affordable)
            if cfg.limite_liquidez is not None:
                qtd = min(qtd, cfg.limite_liquidez)
            if qtd <= 0:
                return
            custo = qtd * preco_e * (cfg.taxa_corretagem + cfg.taxa_emolumentos)
            self.caixa -= qtd * preco_e + custo
            self.custos_total += custo
            st["qtd"] = qtd
            st["entrada"] = preco_e
            st["stop"] = preco_e * (1 - cfg.stop_pct) if cfg.stop_pct > 0 else None
            st["alvo"] = preco_e * (1 + cfg.alvo_pct) if cfg.alvo_pct > 0 else None
            self.posicoes[ticker] = PosicaoPaper(
                ticker=ticker, quantidade=qtd, preco_medio=preco_e
            )
            ordem = OrdemExecucao(
                ticker,
                "compra",
                qtd,
                preco,
                preco_e,
                custo,
                ts,
                strategy_id=getattr(self, "_strategy_id", None),
                version_id=getattr(self, "_version_id", None),
            )
            self.ordens.append(ordem)
            # Registra trade aberto no ledger
            self.trade_aberto[ticker] = TradeLedger(
                trade_id=str(uuid.uuid4()),
                strategy_id=getattr(self, "_strategy_id", None),
                version_id=getattr(self, "_version_id", None),
                ticker=ticker,
                lado_entrada="compra",
                preco_entrada=preco_e,
                quantidade=qtd,
                custo_entrada=custo,
                timestamp_entrada=ts,
                motivo_saida="aberta",
                stop=st["stop"],
                alvo=st["alvo"],
            )
        else:
            if st["qtd"] <= 0:
                self.alertas.append(f"venda_sem_posicao:{ticker}:{ts}")
                self.rejeitadas.append(
                    OrdemExecucao(
                        ticker,
                        "venda",
                        0.0,
                        preco,
                        preco,
                        0.0,
                        ts,
                        observacoes="venda sem posicao",
                        strategy_id=getattr(self, "_strategy_id", None),
                        version_id=getattr(self, "_version_id", None),
                    )
                )
                return
            preco_e = preco * (1 - cfg.slippage)
            qtd = st["qtd"]
            custo = qtd * preco_e * (cfg.taxa_corretagem + cfg.taxa_emolumentos)
            self.caixa += qtd * preco_e - custo
            self.custos_total += custo
            st["qtd"] = 0.0
            st["entrada"] = 0.0
            st["stop"] = None
            st["alvo"] = None
            self.posicoes.pop(ticker, None)
            ordem = OrdemExecucao(
                ticker,
                "venda",
                qtd,
                preco,
                preco_e,
                custo,
                ts,
                strategy_id=getattr(self, "_strategy_id", None),
                version_id=getattr(self, "_version_id", None),
            )
            self.ordens.append(ordem)
            # Fecha o trade aberto no ledger (se houver)
            aberto = self.trade_aberto.pop(ticker, None)
            if aberto is not None:
                pnl = (preco_e - aberto.preco_entrada) * qtd
                trade_fechado = TradeLedger(
                    trade_id=aberto.trade_id,
                    strategy_id=aberto.strategy_id,
                    version_id=aberto.version_id,
                    ticker=ticker,
                    lado_entrada=aberto.lado_entrada,
                    preco_entrada=aberto.preco_entrada,
                    preco_saida=preco_e,
                    quantidade=qtd,
                    custo_entrada=aberto.custo_entrada,
                    custo_saida=custo,
                    pnl_realizado=pnl,
                    timestamp_entrada=aberto.timestamp_entrada,
                    timestamp_saida=ts,
                    motivo_saida=motivo,
                    stop=aberto.stop,
                    alvo=aberto.alvo,
                )
                self.trade_ledger.append(trade_fechado)

    def processar_parcial(self, ticker: str, fracao: float, preco: float, ts: object,
                          motivo: str = "parcial") -> bool:
        """Venda parcial: realiza `fracao` (0..1) da posicao atual, mantendo o resto.

        Preserva reconciliacao (caixa += venda - custo; posicao reduzida), nao cria
        capital, e mantem o trade aberto com a quantidade remanescente. Retorna True
        se executou algo. Nao usa informacao futura (preco e do bar atual).
        """
        if not (0.0 < fracao < 1.0):
            return False  # parcial exige fração estritamente entre 0 e 1
        st = self.estado.setdefault(ticker, {"qtd": 0.0, "entrada": 0.0, "stop": None, "alvo": None})
        if st["qtd"] <= 0:
            self.alertas.append(f"parcial_sem_posicao:{ticker}:{ts}")
            return False
        cfg = self._cfg
        qtd_venda = st["qtd"] * fracao
        # arredonda para fracao continua (motor usa float); nao excede disponivel
        qtd_venda = min(qtd_venda, st["qtd"])
        if qtd_venda <= 0:
            return False
        preco_e = preco * (1 - cfg.slippage)
        taxa = cfg.taxa_corretagem + cfg.taxa_emolumentos
        custo = qtd_venda * preco_e * taxa
        self.caixa += qtd_venda * preco_e - custo
        self.custos_total += custo
        st["qtd"] -= qtd_venda
        if st["qtd"] <= 1e-12:
            # zerou: equivale a saida integral
            st["qtd"] = 0.0
            st["entrada"] = 0.0
            st["stop"] = None
            st["alvo"] = None
            self.posicoes.pop(ticker, None)
            motivo = motivo + "_integral"
        else:
            self.posicoes[ticker] = PosicaoPaper(ticker=ticker, quantidade=st["qtd"],
                                               preco_medio=st["entrada"])
        ordem = OrdemExecucao(ticker, "venda", qtd_venda, preco, preco_e, custo, ts,
                             observacoes=motivo,
                             strategy_id=getattr(self, "_strategy_id", None),
                             version_id=getattr(self, "_version_id", None))
        self.ordens.append(ordem)
        # ledger: registra a realizacao parcial; se zerou, fecha o trade; senao, reduz
        # o trade aberto e registra um registro parcial (PnL da venda parcial).
        aberto = self.trade_aberto.get(ticker)
        if aberto is not None:
            pnl_parcial = (preco_e - aberto.preco_entrada) * qtd_venda
            if st["qtd"] <= 1e-12:
                self.trade_aberto.pop(ticker, None)
                self.trade_ledger.append(TradeLedger(
                    trade_id=aberto.trade_id, strategy_id=aberto.strategy_id,
                    version_id=aberto.version_id, ticker=ticker,
                    lado_entrada=aberto.lado_entrada, preco_entrada=aberto.preco_entrada,
                    preco_saida=preco_e, quantidade=qtd_venda,
                    custo_entrada=aberto.custo_entrada, custo_saida=custo,
                    pnl_realizado=pnl_parcial, timestamp_entrada=aberto.timestamp_entrada,
                    timestamp_saida=ts, motivo_saida=motivo,
                    stop=aberto.stop, alvo=aberto.alvo))
            else:
                # reduz quantidade do trade aberto e registra realizacao parcial
                aberto.quantidade = st["qtd"]
                self.trade_ledger.append(TradeLedger(
                    trade_id=str(uuid.uuid4()) + "_parcial", strategy_id=aberto.strategy_id,
                    version_id=aberto.version_id, ticker=ticker,
                    lado_entrada=aberto.lado_entrada, preco_entrada=aberto.preco_entrada,
                    preco_saida=preco_e, quantidade=qtd_venda,
                    custo_entrada=0.0, custo_saida=custo,
                    pnl_realizado=pnl_parcial, timestamp_entrada=aberto.timestamp_entrada,
                    timestamp_saida=ts, motivo_saida=motivo,
                    stop=aberto.stop, alvo=aberto.alvo))
        return True


def _reconciliou(
    caixa_final: float,
    posicoes: dict[str, PosicaoPaper],
    precos_finais: dict[str, float],
    custos_total: float,
    ordens: list[OrdemExecucao],
) -> bool:
    if any(o.quantidade <= 0 for o in ordens):
        return False
    if any(o.custo < -1e-9 for o in ordens):
        return False
    if abs(sum(o.custo for o in ordens) - custos_total) > 1e-6:
        return False
    pat = caixa_final + sum(
        p.quantidade * precos_finais.get(t, p.preco_medio) for t, p in posicoes.items()
    )
    if not math.isfinite(pat) or pat <= 0:
        return False
    return True


__all__ = ["ExecucaoConfig", "MotorExecucao"]
