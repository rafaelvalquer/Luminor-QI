"""Historical Market Replay Engine.

Responsável por simular o mercado histórico de forma determinística,
respeitando o point-in-time e bloqueando acesso a dados futuros.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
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
    # Estado completo para retomada
    clock_data_atual: date | None = None
    pit_data_referencia: date | None = None
    posicao_estrategia: dict[str, Any] = field(default_factory=dict)
    estado_original_dados: dict[str, Any] = field(default_factory=dict)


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

    def executar(  # noqa: C901
        self,
        candles: Iterable[dict[str, Any]],
        decisao: Callable[..., Any] | None = None,
        max_steps: int = 10_000,
        snapshot_inicial: Snapshot | None = None,
        estado_estrategia: dict[str, Any] | None = None,
    ) -> ReplayResultado:
        """Executa o replay cronológico e interrompe em look-ahead bias.

        Args:
            candles: Velas a processar em ordem cronológica.
            decisao: Função de decisão opcional (candle, idx[, estado]) -> decisao.
            max_steps: Máximo de passos a processar.
            snapshot_inicial: Snapshot para retomar execução interrompida.
            estado_estrategia: Estado mutável da estratégia (carteira, caixa,
                indicadores, etc.). A `decisao` pode modificá-lo; ele é
                serializado em snapshot.posicao_estrategia e restaurado na
                retomada, permitindo estratégias de estado com operações
                financeiras e indicadores incrementais.

        """
        ordenados = sorted(candles, key=lambda c: c.get("data", date.min))

        if snapshot_inicial is not None:
            # Retomada: restaura estado completo e pula candles já processados
            snapshot = snapshot_inicial
            self.clock.data_atual = snapshot.clock_data_atual or self.clock.data_atual
            if snapshot.pit_data_referencia is not None:
                self.pit.definir_data_referencia(snapshot.pit_data_referencia)
            # Pula candles já processados (posição salva no snapshot)
            start_idx = snapshot.posicao
            # Restaura estado da estratégia (carteira/caixa/indicadores)
            if estado_estrategia is None:
                estado_estrategia = dict(snapshot.posicao_estrategia or {})
        else:
            snapshot = Snapshot(data=self.clock.data_atual, posicao=0)
            start_idx = 0
        # Estado mutável da estratégia (padrão: vazio)
        if estado_estrategia is None:
            estado_estrategia = {}

        try:
            # Pula candles já processados
            candles_para_processar = ordenados[start_idx:]

            # Look-ahead inicial apenas em execução nova (sem checkpoint): o primeiro
            # dado não pode ser posterior à data de referência. Em retomada, o próximo
            # candle é o sequencial esperado e a validação PIT é feita por candle.
            if start_idx == 0 and candles_para_processar:
                primeiro_data = candles_para_processar[0].get("data")
                if primeiro_data is not None and primeiro_data > self.clock.data_atual:
                    return ReplayResultado(
                        sucesso=False,
                        mensagem="Look-ahead bias detectado: primeiro dado posterior à data de referência",
                        snapshot=snapshot,
                        tentativa_lookahead=True,
                    )
            for idx_rel, candle in enumerate(candles_para_processar[:max_steps], start=1):
                idx = start_idx + idx_rel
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
                # Decisão com estado (carteira/caixa/indicadores)
                if decisao is not None:
                    # Aceita decisao(candle, idx) ou decisao(candle, idx, estado)
                    try:
                        dec = decisao(candle, idx, estado_estrategia)
                    except TypeError:
                        dec = decisao(candle, idx)
                    snapshot.decisoes.append({"data": data_candle, "decisao": dec})
                # Persiste o estado da estratégia para retomada
                snapshot.posicao_estrategia = dict(estado_estrategia)
                # Salva estado completo para retomada
                snapshot.clock_data_atual = self.clock.data_atual
                snapshot.pit_data_referencia = self.pit.data_referencia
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
        """Persistir um checkpoint JSON do snapshot para retomada completa."""
        import json
        from datetime import date
        from typing import Any

        def serializar(obj: Any) -> Any:
            if isinstance(obj, (date, datetime)):
                return obj.isoformat()
            if isinstance(obj, Decimal):
                return str(obj)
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
                        "clock_data_atual": snapshot.clock_data_atual,
                        "pit_data_referencia": snapshot.pit_data_referencia,
                        "posicao_estrategia": snapshot.posicao_estrategia,
                        "estado_original_dados": snapshot.estado_original_dados,
                    }
                ),
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )

    @staticmethod
    def retomar(caminho: str | Path) -> Snapshot | None:
        """Carrega um checkpoint salvo, restaurando tipos de dados (date/datetime)."""
        caminho = Path(caminho)
        if not caminho.exists():
            return None
        data = json.loads(caminho.read_text(encoding="utf-8"))
        return ReplayEngine._deserializar_snapshot(data)

    @staticmethod
    def _deserializar_snapshot(data: dict[str, Any]) -> Snapshot:  # noqa: C901
        """Load checkpoint JSON (dicts) em Snapshot tipado."""
        from datetime import date, datetime

        def desserializar_data(valor: Any) -> Any:
            if isinstance(valor, str) and len(valor) == 10 and valor[4] == "-" and valor[7] == "-":
                try:
                    return date.fromisoformat(valor)
                except ValueError:
                    return valor
            if isinstance(valor, str) and "T" in valor:
                try:
                    return datetime.fromisoformat(valor)
                except ValueError:
                    return valor
            return valor

        def desserializar_candle(candle: Any) -> Any:
            if isinstance(candle, dict):
                resultado = {}
                for k, v in candle.items():
                    if k in ("data", "data_divulgacao", "data_disponibilizacao"):
                        resultado[k] = desserializar_data(v)
                    else:
                        resultado[k] = v
                return resultado
            return candle

        def desserializar_candles(candles: Any) -> Any:
            if isinstance(candles, list):
                return [desserializar_candle(c) for c in candles]
            if isinstance(candles, dict):
                return {k: desserializar_data(v) for k, v in candles.items()}
            return candles

        return Snapshot(
            data=date.fromisoformat(data["data"]),
            posicao=int(data["posicao"]),
            candles=desserializar_candles(data["candles"]),
            decisoes=data["decisoes"],
            versao=int(data["versao"]),
            clock_data_atual=date.fromisoformat(data["clock_data_atual"])
            if data.get("clock_data_atual")
            else None,
            pit_data_referencia=date.fromisoformat(data["pit_data_referencia"])
            if data.get("pit_data_referencia")
            else None,
            posicao_estrategia=data.get("posicao_estrategia", {}),
            estado_original_dados=data.get("estado_original_dados", {}),
        )


__all__ = ["ReplayClock", "Snapshot", "ReplayResultado", "ReplayEngine"]
