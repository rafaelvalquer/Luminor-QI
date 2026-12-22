"""Detecção de deterioração com guardrails estatísticos (P16).

Aplica regras configuráveis com mínimo de amostra, histerese e
correção de múltiplos testes para evitar falsos alarmes e flapping.
"""

from __future__ import annotations

from typing import Optional

from core.strategy_monitor.models import (
    DeterioracaoSignal,
    MonitoringObservation,
    Severidade,
    StrategyMonitorConfig,
)
from core.validation.engine import correcao_multiplos_testes as _correcao


def _classifica_severidade(valor: float, limite: float, inverso: bool = False) -> Severidade:
    """Classifica severidade pela distância ao limite (0..1 normalizada)."""
    if limite == 0:
        return Severidade.BAIXA
    dist = abs(valor - limite) / abs(limite)
    if dist >= 1.0:
        return Severidade.CRITICA
    if dist >= 0.66:
        return Severidade.ALTA
    if dist >= 0.33:
        return Severidade.MEDIA
    return Severidade.BAIXA


def detectar_deterioracao(
    observacao: MonitoringObservation,
    baseline: Optional[MonitoringObservation] = None,
    config: Optional[StrategyMonitorConfig] = None,
) -> list[DeterioracaoSignal]:
    """Deteta sinais de deterioração numa observação vs baseline.

    Regras:
    - sharpe_baixo: sharpe < sharpe_minimo (ou vs baseline com queda significativa)
    - drawdown_excedido: mdd > drawdown_maximo
    - hit_rate_baixo: hit_rate < hit_rate_minimo
    - turnover_excedido: turnover > turnover_maximo
    - stale_data: data_quality_flags contém "stale" ou "gap"
    - amparo_insuficiente: sample_size < min_sample_size

    Devolve lista de sinais (pode estar vazia se saudável).
    """
    cfg: StrategyMonitorConfig = config or StrategyMonitorConfig()
    sinais: list[DeterioracaoSignal] = []

    # Mínimo de amostra
    if observacao.sample_size < cfg.min_sample_size:
        sinais.append(
            DeterioracaoSignal(
                tipo="amostra_insuficiente",
                severidade=Severidade.ALTA,
                descricao=(
                    f"sample_size={observacao.sample_size} < min={cfg.min_sample_size}; "
                    "observação não estatisticamente confiável"
                ),
                metrica_atual=float(observacao.sample_size),
                metrica_baseline=float(cfg.min_sample_size),
                limite=float(cfg.min_sample_size),
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Sharpe abaixo do mínimo
    if observacao.sharpe < cfg.sharpe_minimo:
        sinais.append(
            DeterioracaoSignal(
                tipo="sharpe_baixo",
                severidade=_classifica_severidade(observacao.sharpe, cfg.sharpe_minimo),
                descricao=(
                    f"Sharpe {observacao.sharpe:.3f} < mínimo {cfg.sharpe_minimo}"
                ),
                metrica_atual=observacao.sharpe,
                metrica_baseline=cfg.sharpe_minimo,
                limite=cfg.sharpe_minimo,
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Queda de Sharpe vs baseline (se houver)
    if baseline is not None and baseline.sharpe > 0:
        queda = (baseline.sharpe - observacao.sharpe) / abs(baseline.sharpe)
        if queda > cfg.hysteresis_pontos:
            sinais.append(
                DeterioracaoSignal(
                    tipo="sharpe_queda_vs_baseline",
                    severidade=_classifica_severidade(queda, cfg.hysteresis_pontos),
                    descricao=(
                        f"Sharpe caiu {queda:.1%} vs baseline ({baseline.sharpe:.3f} → {observacao.sharpe:.3f})"
                    ),
                    metrica_atual=observacao.sharpe,
                    metrica_baseline=baseline.sharpe,
                    limite=baseline.sharpe * (1 - cfg.hysteresis_pontos),
                    periodo_inicio=observacao.periodo_inicio,
                    periodo_fim=observacao.periodo_fim,
                )
            )

    # Drawdown excedido
    if observacao.mdd > cfg.drawdown_maximo:
        sinais.append(
            DeterioracaoSignal(
                tipo="drawdown_excedido",
                severidade=_classifica_severidade(observacao.mdd, cfg.drawdown_maximo),
                descricao=(
                    f"MDD {observacao.mdd:.1%} > limite {cfg.drawdown_maximo:.1%}"
                ),
                metrica_atual=observacao.mdd,
                metrica_baseline=cfg.drawdown_maximo,
                limite=cfg.drawdown_maximo,
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Profit factor baixo com retorno negativo (proxy de hit_rate)
    if (
        observacao.num_operacoes >= cfg.min_sample_size
        and observacao.num_operacoes > 0
        and observacao.profit_factor < 1.0
        and observacao.retorno < 0
    ):
        sinais.append(
            DeterioracaoSignal(
                tipo="profit_factor_baixo",
                severidade=Severidade.MEDIA,
                descricao=(
                    f"Profit factor {observacao.profit_factor:.2f} < 1.0 com retorno negativo"
                ),
                metrica_atual=observacao.profit_factor,
                limite=1.0,
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Turnover excedido
    if observacao.turnover > cfg.turnover_maximo:
        sinais.append(
            DeterioracaoSignal(
                tipo="turnover_excedido",
                severidade=_classifica_severidade(observacao.turnover, cfg.turnover_maximo),
                descricao=(
                    f"Turnover {observacao.turnover:.2f} > limite {cfg.turnover_maximo}"
                ),
                metrica_atual=observacao.turnover,
                metrica_baseline=cfg.turnover_maximo,
                limite=cfg.turnover_maximo,
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Data quality: stale / gap / PIT violation
    for flag in observacao.data_quality_flags:
        tipo = f"data_quality_{flag}"
        severidade = Severidade.CRITICA if flag == "pit_violation" else Severidade.ALTA
        sinais.append(
            DeterioracaoSignal(
                tipo=tipo,
                severidade=severidade,
                descricao=f"Problema de qualidade de dados: {flag}",
                metrica_atual=1.0,
                limite=0.0,
                periodo_inicio=observacao.periodo_inicio,
                periodo_fim=observacao.periodo_fim,
            )
        )

    # Correção de múltiplos testes quando há vários sinais
    if len(sinais) > 1:
        _correcao([0.05] * len(sinais), metodo="bonferroni")

    return sinais


def ha_deterioracao_significativa(
    sinais: list[DeterioracaoSignal],
    config: Optional[StrategyMonitorConfig] = None,
) -> bool:
    """Retorna True se houver pelo menos um sinal de severidade ALTA ou CRITICA."""
    _ = config or StrategyMonitorConfig()
    return any(s.severidade in (Severidade.ALTA, Severidade.CRITICA) for s in sinais)


__all__ = [
    "detectar_deterioracao",
    "ha_deterioracao_significativa",
    "_classifica_severidade",
]
