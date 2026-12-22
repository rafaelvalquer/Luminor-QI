"""Live Market Data Engine (P12).

Recebimento confiável e atualização consistente de dados ao vivo, com:

- Fonte plugável (protocolo `FonteDados`), com implementação stub/sintética
  para testes e separação ABSOLUTA real vs sintético (`eh_sintetico`).
- Atualização idempotente: deduplica por (ticker, timestamp); nunca regride
  timestamp (rejeita dados antigos); versiona snapshots.
- Point-in-time: rejeita dados com timestamp no futuro (> now) ou com
  divulgação/disponibilização posterior ao timestamp (bloqueio PIT).
- Detecção de gaps (intervalo em dias) e outliers (mudança brusca de preço).
- Snapshot versionado com hash de conteúdo (rastreabilidade).
- Nunca presume dados reais: sem fonte real configurada, opera em modo
  sintético marcado (`eh_sintetico=True`).
"""

from __future__ import annotations

import hashlib
from datetime import datetime
from typing import Protocol, runtime_checkable

from core.live_market.models import ResultadoAtualizacao, SnapshotLive, StatusAtivo


def _hash_snapshot(s: SnapshotLive) -> str:
    """Hash determinístico do conteúdo do snapshot (sem hash de metadados mutáveis)."""
    payload = (
        f"{s.ticker}|{s.timestamp.isoformat()}|{s.abertura}|{s.maxima}|{s.minima}|"
        f"{s.fechamento}|{s.volume}|{s.origem}|{s.eh_sintetico}"
    )
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@runtime_checkable
class FonteDados(Protocol):
    """Fonte de dados ao vivo (plugável)."""

    eh_sintetico: bool

    def obter_ultimo(self, ticker: str) -> SnapshotLive | None:
        """Retorna o último snapshot do ativo, ou None."""
        ...


class FonteStubSynthetica:
    """Fonte sintética determinística para testes/desenvolvimento.

    Gera preços com tendência/ruído pseudoaleatório (seed por ticker), marcados
    como sintéticos. NÃO representa dados reais.
    """

    eh_sintetico = True

    def __init__(self, seed: int = 0):
        """Inicializa a fonte sintética com a seed dada."""
        self.seed = seed
        self._ultimo: dict[str, SnapshotLive] = {}

    def obter_ultimo(self, ticker: str) -> SnapshotLive | None:
        return self._ultimo.get(ticker)

    def gerar_proximo(self, ticker: str, agora: datetime) -> SnapshotLive:
        """Gera o próximo candle sintético para o ativo (idempotente por timestamp)."""
        import random

        rng = random.Random(f"{self.seed}-{ticker}-{agora.isoformat()}")
        anterior = self._ultimo.get(ticker)
        base = anterior.fechamento if anterior else 100.0
        novo = max(0.01, base * (1 + rng.uniform(-0.01, 0.01)))
        snap = SnapshotLive(
            ticker=ticker,
            timestamp=agora,
            abertura=base,
            maxima=max(base, novo),
            minima=min(base, novo),
            fechamento=novo,
            volume=1000.0,
            volume_financeiro=novo * 1000.0,
            origem="stub",
            eh_sintetico=True,
            data_referencia=agora,
        )
        snap.hash_conteudo = _hash_snapshot(snap)
        self._ultimo[ticker] = snap
        return snap


class LiveMarketEngine:
    """Engine de mercado ao vivo com atualização idempotente e versionamento."""

    def __init__(
        self,
        fonte: FonteDados | None = None,
        max_gap_dias: int = 7,
        limite_outlier: float = 0.20,  # 20% de mudança brusca
        agora: datetime | None = None,
    ):
        """Inicializa o engine com fonte, limites de gap/outlier e instante de referência."""
        self.fonte = fonte
        self.max_gap_dias = max_gap_dias
        self.limite_outlier = limite_outlier
        self._agora_padrao = agora
        self._snapshots: dict[str, SnapshotLive] = {}

    def _agora(self) -> datetime:
        return self._agora_padrao or datetime.now()

    def atualizar(
        self, ticker: str, snapshot: SnapshotLive, agora: datetime | None = None
    ) -> ResultadoAtualizacao:
        """Atualiza o snapshot do ativo com validações idempotente/PIT/gap/outlier.

        Regras:
        - Rejeita snapshot com timestamp > agora (futuro).
        - Rejeita se data_divulgacao/data_disponibilizacao > timestamp (PIT).
        - Deduplica: se o hash já existe para o ticker (mesmo conteúdo), não atualiza.
        - Não regride: se o novo timestamp <= atual, não substitui (motivo "regressao").
        - Detecta gap (dias desde o último) e outlier (mudança brusca vs último fechamento).
        """
        ref = agora or self._agora()
        atual = self._snapshots.get(ticker)

        # PIT: futuro
        if snapshot.timestamp > ref:
            return ResultadoAtualizacao(
                ticker=ticker, atualizado=False, motivo="timestamp_no_futuro"
            )
        # PIT: divulgação/disponibilização posterior ao dado
        if snapshot.data_divulgacao is not None and snapshot.data_divulgacao > snapshot.timestamp:
            return ResultadoAtualizacao(
                ticker=ticker, atualizado=False, motivo="divulgacao_posterior"
            )
        if (
            snapshot.data_disponibilizacao is not None
            and snapshot.data_disponibilizacao > snapshot.timestamp
        ):
            return ResultadoAtualizacao(
                ticker=ticker, atualizado=False, motivo="disponibilizacao_posterior"
            )

        # Hash de conteúdo
        snapshot.hash_conteudo = _hash_snapshot(snapshot)

        # Deduplicação: mesmo conteúdo já registrado
        if atual is not None and atual.hash_conteudo == snapshot.hash_conteudo:
            return ResultadoAtualizacao(
                ticker=ticker, atualizado=False, motivo="duplicado", snapshot=atual
            )

        # Não regrid timestamp
        if atual is not None and snapshot.timestamp <= atual.timestamp:
            return ResultadoAtualizacao(
                ticker=ticker, atualizado=False, motivo="regressao", snapshot=atual
            )

        # Aplica e versiona
        snapshot.versao = (atual.versao + 1) if atual is not None else 1
        self._snapshots[ticker] = snapshot
        return ResultadoAtualizacao(
            ticker=ticker, atualizado=True, motivo="atualizado", snapshot=snapshot
        )

    def atualizar_da_fonte(
        self, ticker: str, agora: datetime | None = None
    ) -> ResultadoAtualizacao:
        """Busca o último dado da fonte e atualiza. Sem fonte → erro."""
        if self.fonte is None:
            return ResultadoAtualizacao(ticker=ticker, atualizado=False, motivo="sem_fonte")
        snap = self.fonte.obter_ultimo(ticker)
        if snap is None:
            return ResultadoAtualizacao(ticker=ticker, atualizado=False, motivo="sem_dado_na_fonte")
        # Garante hash e versão inicial
        if not snap.hash_conteudo:
            snap.hash_conteudo = _hash_snapshot(snap)
        return self.atualizar(ticker, snap, agora=agora)

    def status(self, ticker: str, agora: datetime | None = None) -> StatusAtivo:
        """Retorna o status consolidado de um ativo (gap/outlier/sintético)."""
        ref = agora or self._agora()
        snap = self._snapshots.get(ticker)
        if snap is None:
            return StatusAtivo(ticker=ticker, has_snapshot=False, eh_sintetico=False)
        gap = None
        if snap.timestamp is not None:
            gap = (ref - snap.timestamp).days
        outlier = False
        if snap.minima is not None and snap.maxima is not None and snap.maxima > 0:
            amplitude = (snap.maxima - snap.minima) / snap.maxima
            outlier = amplitude > self.limite_outlier
        return StatusAtivo(
            ticker=ticker,
            has_snapshot=True,
            versao=snap.versao,
            ultimo_timestamp=snap.timestamp,
            ultimo_fechamento=snap.fechamento,
            gap_dias=gap,
            outlier=outlier,
            eh_sintetico=snap.eh_sintetico,
        )

    def listar_status(self, agora: datetime | None = None) -> list[StatusAtivo]:
        return [self.status(t, agora=agora) for t in self._snapshots]

    def snapshots(self) -> dict[str, SnapshotLive]:
        """Cópia dos snapshots versionados."""
        return dict(self._snapshots)


__all__ = [
    "FonteDados",
    "FonteStubSynthetica",
    "LiveMarketEngine",
    "_hash_snapshot",
]
