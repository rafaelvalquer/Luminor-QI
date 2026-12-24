"""Motor de geração automática de hipóteses (ETAPA 3 - item 5).

Gera hipóteses falsificáveis a partir de combinações de variáveis de mercado
e retorna futuros. Cada hipótese é testada com validação temporal estrita
(sem look-ahead) e filtros de seletividade rigorosa (expectativa líquida +
margem de segurança).

Não assume que nenhuma hipótese é verdadeira. Registra resultados positivos
e negativos.
"""
from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from typing import Any, Callable

import numpy as np


@dataclass
class Hipotese:
    id: str
    descricao: str
    variaveis: list[str]
    funcao_sinal: Callable[..., int]
    params: dict[str, Any]
    resultado_treino: dict[str, Any] = field(default_factory=dict)
    resultado_teste: dict[str, Any] = field(default_factory=dict)
    classificacao: str = "INCONCLUSIVA"  # INVALIDA/DESCARTADA/INCONCLUSIVA/EXPLORATORIA/PROMISSORA/HOMOLOGADA
    motivo_rejeicao: str = ""
    edge_reproduzivel: bool = False


class GeradorHipotese:
    """Gera hipóteses a partir de combinações de variáveis e thresholds."""

    def __init__(self, variaveis_base: list[str] | None = None):
        self.variaveis_base = variaveis_base or ["ret", "vol", "z", "mom", "regime"]
        self.contador = 0

    def _novo_id(self) -> str:
        self.contador += 1
        return f"H-{self.contador:04d}"

    def gerar_combinacoes(self, n_max: int = 50) -> list[Hipotese]:
        """Gera hipóteses a partir de combinações de variáveis e operadores."""
        hipoteses: list[Hipotese] = []

        # H1: Desvio extremo (z-score) + volatilidade decrescente -> reversão
        hipoteses.append(Hipotese(
            id=self._novo_id(),
            descricao="Queda extrema (z < -z_entrada) com vol decrescente prediz reversão de alta",
            variaveis=["z", "vol"],
            funcao_sinal=self._sinal_reversao_vol_decrescente,
            params={"z_entrada": 2.0, "vol_decrescente": True, "z_saida": 0.5},
        ))
        hipoteses.append(Hipotese(
            id=self._novo_id(),
            descricao="Alta extrema (z > z_entrada) com vol decrescente prediz reversão de baixa",
            variaveis=["z", "vol"],
            funcao_sinal=self._sinal_reversao_vol_decrescente,
            params={"z_entrada": 2.0, "vol_decrescente": False, "z_saida": 0.5},
        ))

        # H2: Momento em múltiplos horizontes alinhados + vol controlada -> continuação
        for h_curto, h_longo in [(5, 20), (10, 50), (3, 10)]:
            hipoteses.append(Hipotese(
                id=self._novo_id(),
                descricao=f"Momento {h_curto} e {h_longo} alinhados (mesma direção) com vol < limiar -> continuação",
                variaveis=["ret", "vol", "mom"],
                funcao_sinal=self._sinal_momento_alinhado,
                params={"h_curto": h_curto, "h_longo": h_longo, "vol_limiar": 0.025, "min_sharpe": 0.15},
            ))

        # H3: Divergência setorial (ativo vs referência) -> recuperação parcial
        hipoteses.append(Hipotese(
            id=self._novo_id(),
            descricao="Ativo diverge negativamente do setor (ret_rel < -limiar) -> reversão para o setor",
            variaveis=["ret", "ret_setor"],
            funcao_sinal=self._sinal_divergencia_setorial,
            params={"limiar_divergencia": 0.03, "z_entrada": 1.5},
        ))

        # H4: Redução de entropia (volatilidade decrescente) -> movimento direcional
        hipoteses.append(Hipotese(
            id=self._novo_id(),
            descricao="Redução de volatilidade (vol_t < vol_{t-k}) seguida de desvio -> breakout na direção do desvio",
            variaveis=["vol", "ret"],
            funcao_sinal=self._sinal_breakout_vol_decrescente,
            params={"k": 10, "z_entrada": 1.5, "vol_decrescente_limiar": 0.8},
        ))

        # H5: Combinação vol + momentum -> expectativa condicional
        for z_e in [1.5, 2.0, 2.5]:
            hipoteses.append(Hipotese(
                id=self._novo_id(),
                descricao=f"z-score extremo ({z_e}) + vol controlada -> entrada na direção oposta ao desvio (reversão)",
                variaveis=["z", "vol", "ret"],
                funcao_sinal=self._sinal_reversao_condicional,
                params={"z_entrada": z_e, "vol_max": 0.03, "margem_seguranca": 0.05},
            ))

        # H6: Half-life curto (OU) + preço desviado -> reversão com probabilidade
        hipoteses.append(Hipotese(
            id=self._novo_id(),
            descricao="OU half-life curto (< 30) + |z| > 2 -> reversão na direção da média",
            variaveis=["ret", "vol"],
            funcao_sinal=self._sinal_ou_half_life,
            params={"janela": 60, "half_life_max": 30, "z_entrada": 2.0, "prob_min": 0.6},
        ))

        # Limitar a n_max
        return hipoteses[:n_max]

    # --- Sinais causais (usam apenas dados até o índice i) ---

    def _features(self, precos, i, janela=60):
        w = np.asarray(precos[max(0, i - janela): i + 1], dtype=float)
        if len(w) < 2:
            return {"ret": 0.0, "vol": 1e-6, "z": 0.0, "mom": 0.0, "ret_setor": 0.0}
        rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
        ret = float(rets[-1]) if len(rets) else 0.0
        vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
        med = float(np.median(rets)) if len(rets) else 0.0
        mad = float(np.median(np.abs(rets - med))) if len(rets) else 1e-6
        z = (rets[-1] - med) / max(mad, 1e-9) if len(rets) else 0.0
        mom = (w[-1] - w[-21]) / max(w[-21], 1e-12) if len(w) > 21 else 0.0
        return {"ret": ret, "vol": vol, "z": z, "mom": mom, "ret_setor": ret}

    def _sinal_reversao_vol_decrescente(self, precos, i, z_entrada=2.0, vol_decrescente=True,
                                        z_saida=0.5, **kwargs):
        f = self._features(precos, i)
        if abs(f["z"]) < z_entrada:
            return 0
        # vol decrescente: vol atual < vol média recente
        w = np.asarray(precos[max(0, i - 40): i + 1], dtype=float)
        rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
        vol_recente = float(np.std(rets[-10:], ddof=1)) if len(rets) >= 10 else f["vol"]
        vol_media = float(np.std(rets[:-10], ddof=1)) if len(rets) > 10 else f["vol"]
        vol_dec = vol_recente < vol_media * 0.95
        if vol_decrescente and not vol_dec:
            return 0
        if not vol_decrescente and vol_dec:
            return 0
        direcao = -1 if f["z"] > z_entrada else 1
        return direcao

    def _sinal_momento_alinhado(self, precos, i, h_curto=5, h_longo=20, vol_limiar=0.025,
                                min_sharpe=0.15, **kwargs):
        if i < h_longo + 2:
            return 0
        w = np.asarray(precos[max(0, i - h_longo - 1): i + 1], dtype=float)
        rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
        vol = float(np.std(rets[-20:], ddof=1)) if len(rets) >= 2 else 1e-6
        if vol > vol_limiar:
            return 0
        ret_curto = (w[-1] - w[-h_curto - 1]) / max(w[-h_curto - 1], 1e-12) if len(w) > h_curto else 0.0
        ret_longo = (w[-1] - w[0]) / max(w[0], 1e-12)
        if ret_curto > 0 and ret_longo > 0:
            sharpe = ret_longo / max(vol, 1e-6)
            return 1 if sharpe > min_sharpe else 0
        if ret_curto < 0 and ret_longo < 0:
            sharpe = ret_longo / max(vol, 1e-6)
            return -1 if abs(sharpe) > min_sharpe else 0
        return 0

    def _sinal_divergencia_setorial(self, precos, i, limiar_divergencia=0.03, z_entrada=1.5,
                                    **kwargs):
        f = self._features(precos, i)
        # ret_setor é proxy (mesmo retorno sem referência externa -> usa tendência própria)
        ret_rel = f["ret"] - f["ret_setor"]
        if abs(ret_rel) < limiar_divergencia:
            return 0
        if abs(f["z"]) < z_entrada:
            return 0
        # diverge negativo -> compra (reversão para setor)
        return 1 if ret_rel < -limiar_divergencia else -1

    def _sinal_breakout_vol_decrescente(self, precos, i, k=10, z_entrada=1.5,
                                        vol_decrescente_limiar=0.8, **kwargs):
        if i < k + 2:
            return 0
        w = np.asarray(precos[max(0, i - k - 1): i + 1], dtype=float)
        rets = np.diff(w) / np.maximum(w[:-1], 1e-12)
        vol_atual = float(np.std(rets[-5:], ddof=1)) if len(rets) >= 5 else 1e-6
        vol_passado = float(np.std(rets[:-5], ddof=1)) if len(rets) > 5 else 1e-6
        if vol_passado > 0 and vol_atual / vol_passado > vol_decrescente_limiar:
            return 0  # vol não decresceu o suficiente
        z = f_z = _zscore_robusto(rets[-1], rets[:-1])
        if abs(z) < z_entrada:
            return 0
        return 1 if z > 0 else -1

    def _sinal_reversao_condicional(self, precos, i, z_entrada=2.0, vol_max=0.03,
                                    margem_seguranca=0.05, **kwargs):
        f = self._features(precos, i)
        if f["vol"] > vol_max:
            return 0
        if abs(f["z"]) < z_entrada:
            return 0
        # expectativa simplificada: reversão com margem
        expectativa = abs(f["z"]) * (1 - f["vol"] / vol_max) - margem_seguranca
        if expectativa <= 0:
            return 0
        return -1 if f["z"] > 0 else 1

    def _sinal_ou_half_life(self, precos, i, janela=60, half_life_max=30,
                            z_entrada=2.0, prob_min=0.6, **kwargs):
        if i < janela:
            return 0
        w = np.asarray(precos[max(0, i - janela): i + 1], dtype=float)
        # OU half-life via regressão
        x = w[:-1]
        dx = np.diff(w)
        if len(x) < 10:
            return 0
        A = np.vstack([np.ones_like(x), x]).T
        try:
            coef, *_ = np.linalg.lstsq(A, dx, rcond=None)
        except np.linalg.LinAlgError:
            return 0
        theta = -coef[1]
        if theta <= 0:
            return 0
        hl = math.log(2) / theta
        if hl > half_life_max:
            return 0
        mu = coef[0] / theta if theta != 0 else float(np.mean(w))
        sigma = float(np.std(w, ddof=1)) + 1e-9
        z = (w[-1] - mu) / sigma
        if abs(z) < z_entrada:
            return 0
        prob = 0.5 * (1.0 + math.erf(-math.copysign(1.0, z) * abs(z) / math.sqrt(2.0)))
        if prob < prob_min:
            return 0
        return -1 if z > 0 else 1


def _zscore_robusto(valor, serie):
    if len(serie) == 0:
        return 0.0
    med = float(np.median(serie))
    m = float(np.median(np.abs(serie - med)))
    if m <= 0:
        return 0.0
    return (valor - med) / m


class FiltroSeletividade:
    """Filtros de seletividade rigorosa (ETAPA 3 - item 6 / ETAPA 6).

    Aplica margem de segurança na expectativa líquida e exige robustez
    entre períodos antes de classificar uma hipótese como promissora.
    """

    def __init__(self, expectativa_min=0.0, margem_seguranca=0.05,
                 sharpe_min=0.5, min_ops=5, consistencia_periodos=2):
        self.expectativa_min = expectativa_min
        self.margem_seguranca = margem_seguranca
        self.sharpe_min = sharpe_min
        self.min_ops = min_ops
        self.consistencia_periodos = consistencia_periodos

    def passa(self, metrica_teste: dict[str, float], n_periodos_positivos: int = 0) -> tuple[bool, str]:
        """Retorna (passa, motivo)."""
        ret = metrica_teste.get("retorno_liq", 0.0)
        sharpe = metrica_teste.get("sharpe", 0.0)
        ops = int(metrica_teste.get("n_operacoes", 0))

        if ops < self.min_ops:
            return False, f"ops insuficientes ({ops} < {self.min_ops})"
        if sharpe < self.sharpe_min:
            return False, f"Sharpe abaixo do mínimo ({sharpe:.2f} < {self.sharpe_min})"
        if ret <= self.expectativa_min + self.margem_seguranca:
            return False, f"retorno {ret:.4f} não supera expectativa+margem ({self.expectativa_min + self.margem_seguranca:.4f})"
        if n_periodos_positivos < self.consistencia_periodos:
            return False, f"consistência insuficiente ({n_periodos_positivos} < {self.consistencia_periodos})"
        return True, "aprovada no filtro de seletividade"
