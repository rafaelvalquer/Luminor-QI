"""Historical Market Replay Engine.

Responsável por simular o mercado histórico de forma determinística,
respeitando o point-in-time e bloqueando acesso a dados futuros.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path
from typing import Any, Iterable

from core.point_in_time.manager import AcessoTemporal, PointInTimeManager


@dataclass
class ReplayClock:
    """Relógio histórico da simulação.

    Mantém a data atual e permite avançar por um ou mais pregões.
    """

    data_atual: date
    calendario: Any = None

    def avancar(self, dias: int = 1) -> None:
        """Avança o relógio em dias corridos."""
        self.data_atual = self.data_atual + timedelta(days=dias)

    def avancar_pregao(self, calendario: Any = None) -> None:
        """Avança para o próximo pregão útil."""
        cal = calendario or self.calendario
        dia = self.data_atual
        for _ in range(10):
            dia = dia + timedelta(days=1)
            if cal is None or (hasattr(cal, "eh_dia_util") and cal.eh_dia_util(dia)):
                self.data_atual = dia
                return
        self.data_atual = dia


@dataclass
class Snapshot:
    """Estado consistente do replay em uma data."""

    data: date
    posicao: int
    candles: list[dict[str, Any]] = field(default_factory=list)
    decisoes: list[dict[str, Any]] = field(default_factory=list)
    versao: int = 0


@dataclass
class ReplayResultado:
    """Resultado de uma execução do replay."""

    sucesso: bool
    mensagem: str
    snapshot: Snapshot | None = None
    tentativa_lookahead: bool = False


class ReplayEngine:
    """Motor de replay histórico com controle temporal e snapshots.

    O engine processa candles em ordem cronológica. Antes de usar um dado,
    verifica o point-in-time. Se o dado for do futuro ou não divulgado,
    a execução é interrompida e marcada como tentativa de look-ahead.
    """

    def __init__(
        self,
        clock: ReplayClock | None = None,
        pit: PointInTimeManager | None = None,
    ):
        """Inicializa o motor de replay.

        Args:
            clock: Relógio da simulação.
            pit: Gerenciador point-in-time.

        """
        self.clock = clock or ReplayClock(date.today())
        self.pit = pit or PointInTimeManager()

    def preparar(self, data_referencia: date | None = None) -> None:
        """Define a data de referência do point-in-time."""
        if data_referencia is not None:
            self.pit.definir_data_referencia(data_referencia)
            self.clock.data_atual = data_referencia

    def executar(
        self,
        candles: Iterable[dict[str, Any]],
        decisao: Callable[..., Any] | None = None,
        max_steps: int = 10_000,
    ) -> ReplayResultado:
        """Executa o replay cronológico e interrompe em look-ahead bias."""
        ordenados = sorted(candles, key=lambda c: c.get("data", date.min))
        snapshot = Snapshot(data=self.clock.data_atual, posicao=0)
        try:
            if ordenados:
                primeiro_data = ordenados[0].get("data")
                if primeiro_data is not None and primeiro_data > self.clock.data_atual:
                    return ReplayResultado(
                        sucesso=False,
                        mensagem="Look-ahead bias detectado: primeiro dado posterior à data de referência",
                        snapshot=snapshot,
                        tentativa_lookahead=True,
                    )
            for idx, candle in enumerate(ordenados[:max_steps], start=1):
                data_candle = candle.get("data")
                if data_candle is None:
                    raise ValueError("Candle sem data")
                # No replay sequencial, a data do próprio candle é a referência
                # para acessar seus dados. Bloqueia divulgação/disponibilização posterior.
                self.pit.definir_data_referencia(data_candle)
                self.clock.data_atual = data_candle
                verificacao = self.pit.verificar_acesso_temporal(
                    data_candle,
                    candle.get("data_divulgacao"),
                    candle.get("data_disponibilizacao"),
                )
                if verificacao.status != AcessoTemporal.PERMITIDO:
                    return ReplayResultado(
                        sucesso=False,
                        mensagem=f"Dado não acessível na data de referência: {verificacao.motivo}",
                        snapshot=snapshot,
                        tentativa_lookahead=True,
                    )
                snapshot.candles.append(candle)
                snapshot.data = data_candle
                snapshot.posicao = idx
                if decisao is not None:
                    snapshot.decisoes.append({"data": data_candle, "decisao": decisao(candle)})
            snapshot.versao = len(snapshot.candles)
            return ReplayResultado(
                sucesso=True,
                mensagem="Replay concluído",
                snapshot=snapshot,
                tentativa_lookahead=False,
            )
        except Exception as exc:  # noqa: BLE001
            return ReplayResultado(sucesso=False, mensagem=str(exc), snapshot=snapshot)

    def salvar_checkpoint(self, snapshot: Snapshot, caminho: str | Path) -> None:
        """Persistir um checkpoint JSON do snapshot para retomada."""
        import json
        from datetime import date
        from typing import Any

        def serializar(obj: Any) -> Any:
            if isinstance(obj, date):
                return obj.isoformat()
            if isinstance(obj, list):
                return [serializar(item) for item in obj]
            if isinstance(obj, dict):
                return {k: serializar(v) for k, v in obj.items()}
            return obj

        destino = Path(caminho)
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(
            json.dumps(
                serializar(
                    {
                        "data": snapshot.data,
                        "posicao": snapshot.posicao,
                        "versao": snapshot.versao,
                        "candles": snapshot.candles,
                        "decisoes": snapshot.decisoes,
                    }
                ),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    @staticmethod
    def retomar(caminho: str | Path) -> Snapshot | None:
        """Carrega um checkpoint salvo."""
        caminho = Path(caminho)
        if not caminho.exists():
            return None
        data = json.loads(caminho.read_text(encoding="utf-8"))
        return Snapshot(
            data=date.fromisoformat(data["data"]),
            posicao=int(data["posicao"]),
            candles=data["candles"],
            decisoes=data["decisoes"],
            versao=int(data["versao"]),
        )


__all__ = ["ReplayClock", "Snapshot", "ReplayResultado", "ReplayEngine"]
