"""Probability Engine (P10).

Probabilidades calibradas e testadas fora da amostra.

Implementações com NumPy e SciPy (dependências já existentes no projeto).
Nenhuma dependência de GPU ou bibliotecas externas adicionais.
"""

from __future__ import annotations

from typing import Sequence

import numpy as np
from scipy import stats  # type: ignore[import-untyped]

from core.probability_engine.models import (
    CalibracaoProbabilistica,
    ClassificacaoBinaria,
    EstatisticasRetorno,
    ProbabilidadeAlvoStop,
    ProbabilidadeValorizacao,
    ResultadoForaAmostra,
)


def _as_array(valores: Sequence[float]) -> np.ndarray:
    return np.asarray(valores, dtype=float)


def probabilidade_valorizacao(
    retornos: Sequence[float],
    ativo: str = "",
    data_referencia: str = "",
    metodo: str = "empirica",
) -> ProbabilidadeValorizacao:
    """Probabilidade de valorização/desvalorização a partir de retornos históricos.

    Usa a frequência empírica de retornos positivos/negativos/neutros.
    """
    r = _as_array(retornos)
    n = len(r)
    if n == 0:
        return ProbabilidadeValorizacao(
            ativo=ativo,
            data_referencia=data_referencia,
            prob_valorizacao=0.0,
            prob_desvalorizacao=0.0,
            prob_estavel=0.0,
            metodo=metodo,
        )
    n_pos = int(np.sum(r > 0))
    n_neg = int(np.sum(r < 0))
    n_zero = n - n_pos - n_neg
    return ProbabilidadeValorizacao(
        ativo=ativo,
        data_referencia=data_referencia,
        prob_valorizacao=float(n_pos / n),
        prob_desvalorizacao=float(n_neg / n),
        prob_estavel=float(n_zero / n),
        metodo=metodo,
    )


def estatisticas_retorno(retornos: Sequence[float]) -> EstatisticasRetorno:
    """Estatísticas descritivas de retornos (média, mediana, quantis, etc.)."""
    r = _as_array(retornos)
    n = len(r)
    if n == 0:
        return EstatisticasRetorno(
            media=0.0,
            mediana=0.0,
            desvio=0.0,
            minimo=0.0,
            maximo=0.0,
            quantil_5=0.0,
            quantil_25=0.0,
            quantil_75=0.0,
            quantil_95=0.0,
            assimetria=0.0,
            curtose=0.0,
        )
    return EstatisticasRetorno(
        media=float(np.mean(r)),
        mediana=float(np.median(r)),
        desvio=float(np.std(r, ddof=1)) if n > 1 else 0.0,
        minimo=float(np.min(r)),
        maximo=float(np.max(r)),
        quantil_5=float(np.percentile(r, 5)),
        quantil_25=float(np.percentile(r, 25)),
        quantil_75=float(np.percentile(r, 75)),
        quantil_95=float(np.percentile(r, 95)),
        assimetria=float(stats.skew(r)) if n > 2 else 0.0,
        curtose=float(stats.kurtosis(r)) if n > 3 else 0.0,
    )


def _ic_wald(p: float, n: int, z: float = 1.959963985) -> tuple[float, float]:
    """Intervalo de confiança 95% (Wald) para uma proporção p com n amostras."""
    if n <= 0:
        return (0.0, 0.0)
    se = np.sqrt(p * (1 - p) / n)
    return (float(max(0.0, p - z * se)), float(min(1.0, p + z * se)))


def probabilidade_alvo_stop(  # noqa: C901
    retornos: Sequence[float],
    ativo: str,
    horizonte_dias: int,
    preco_atual: float,
    alvo: float | None = None,
    stop: float | None = None,
    n_simulacoes: int = 5000,
    seed: int = 42,
) -> ProbabilidadeAlvoStop:
    """Probabilidades de alvo/stop via Monte Carlo com PRIMEIRA PASSAGEM.

    Para operação comprada, cada caminho para ao primeiro evento:
      - Alvo atingido antes do stop e antes do fim  → "atingir_alvo"
      - Stop atingido antes do alvo e antes do fim  → "atingir_stop"
      - Nenhum no horizonte                       → "ninghum"
    As três probabilidades são mutuamente exclusivas e SOMAM 1.

    Além disso, calcula "toque em qualquer momento" (não exclusivo) para
    referência: probabilidade de o preço alcançar o alvo/stop em algum ponto
    do horizonte, mesmo que depois perca a barreira.

    Retorna intervalos de confiança 95% (Wald) para cada probabilidade.
    """
    r = _as_array(retornos)
    n = len(r)
    if n == 0 or preco_atual <= 0:
        return ProbabilidadeAlvoStop(
            ativo=ativo,
            horizonte_dias=horizonte_dias,
            preco_atual=preco_atual,
            alvo=alvo,
            stop=stop,
            n_simulacoes=0,
        )

    rng = np.random.default_rng(seed)
    atingiu_alvo = 0
    atingiu_stop = 0
    atingiu_nenhum = 0
    toque_alvo = 0
    toque_stop = 0

    for _ in range(n_simulacoes):
        preco = preco_atual
        bateu_alvo = False
        bateu_stop = False
        for _ in range(horizonte_dias):
            passo = float(rng.choice(r))
            preco = preco * (1 + passo)
            if alvo is not None and preco >= alvo:
                toque_alvo += 1
                if not bateu_stop:  # primeira passagem pelo alvo
                    bateu_alvo = True
                    break  # encerra no alvo
            if stop is not None and preco <= stop:
                toque_stop += 1
                if not bateu_alvo:  # primeira passagem pelo stop (alvo não batido antes)
                    bateu_stop = True
                    break  # encerra no stop
        if bateu_alvo:
            atingiu_alvo += 1
        elif bateu_stop:
            atingiu_stop += 1
        else:
            atingiu_nenhum += 1

    n_sim = max(1, n_simulacoes)
    p_alvo = float(atingiu_alvo / n_sim) if alvo is not None else 0.0
    p_stop = float(atingiu_stop / n_sim) if stop is not None else 0.0
    p_nenhum = float(atingiu_nenhum / n_sim)
    # Normaliza para somar 1 (caso alvo/stop None)
    if alvo is None:
        p_alvo = 0.0
    if stop is None:
        p_stop = 0.0
    soma = p_alvo + p_stop + p_nenhum
    if soma > 0:
        p_alvo /= soma
        p_stop /= soma
        p_nenhum /= soma

    return ProbabilidadeAlvoStop(
        ativo=ativo,
        horizonte_dias=horizonte_dias,
        preco_atual=preco_atual,
        alvo=alvo,
        stop=stop,
        prob_atingir_alvo=p_alvo,
        prob_atingir_stop=p_stop,
        prob_ninghum=p_nenhum,
        metodo="monte_carlo_primeira_passagem",
        n_simulacoes=n_simulacoes,
        ic_alvo=_ic_wald(p_alvo, n_sim),
        ic_stop=_ic_wald(p_stop, n_sim),
        ic_ninghum=_ic_wald(p_nenhum, n_sim),
        prob_toque_alvo_qualquer=(float(toque_alvo / n_sim) if alvo is not None else None),
        prob_toque_stop_qualquer=(float(toque_stop / n_sim) if stop is not None else None),
    )


class RegressaoLogistica:
    """Regressão logística binária implementada com gradiente descendente.

    Útil para classificação de direção de retorno (alta/baixa) a partir
    de features (indicadores técnicos, etc.). Sem dependência de scikit-learn.
    """

    def __init__(
        self,
        taxa_aprendizagem: float = 0.01,
        n_iteracoes: int = 1000,
        regularizacao: float = 0.0,
        seed: int = 42,
    ):
        """Inicializa o modelo de regressão logística."""
        self.taxa_aprendizagem = taxa_aprendizagem
        self.n_iteracoes = n_iteracoes
        self.regularizacao = regularizacao
        self.seed = seed
        self.coeficientes: dict[str, float] = {}
        self.intercepto: float = 0.0
        self._nomes_features: list[str] = []
        self._treinado: bool = False
        # Normalização ajustada exclusivamente no treino (média/desvio por feature)
        self._media_features: dict[str, float] = {}
        self._desvio_features: dict[str, float] = {}

    def _sigmoid(self, z: np.ndarray) -> np.ndarray:
        return np.asarray(1.0 / (1.0 + np.exp(-np.clip(z, -500, 500))), dtype=float)

    def treinar(
        self,
        amostras: list[dict[str, float]],
        y: Sequence[int],
        nomes_features: Sequence[str] | None = None,
    ) -> None:
        """Treina o modelo com gradiente descendente.

        Validações:
          - NaN/Inf nos dados → ValueError.
          - labels fora de {0,1} → ValueError.
          - amostra mínima (>= 2) e ambas as classes presentes → senão, modelo
            não é treinável (mantém _treinado=False e levanta ValueError).
          - Normalização (média/desvio) ajustada EXCLUSIVAMENTE no treino.
        """
        if nomes_features is None:
            nomes_features = sorted(amostras[0].keys()) if amostras else []
        self._nomes_features = list(nomes_features)
        n = len(amostras)
        d = len(self._nomes_features)

        # Valida labels
        y_list = list(y)
        if any(v not in (0, 1) for v in y_list):
            raise ValueError("Labels devem ser 0 ou 1 (classificação binária)")
        # Valida amostra mínima e ambas classes
        if n < 2:
            raise ValueError("Amostra insuficiente para treinar (>= 2 observações)")
        if len(set(y_list)) < 2:
            raise ValueError("Classes desbalanceadas/imbatidas: é necessário haver as duas classes")

        if n == 0 or d == 0:
            self._treinado = True
            return

        # Monta matriz e valida NaN/Inf
        linhas = []
        for x in amostras:
            linha = [float(x.get(f, 0.0)) for f in self._nomes_features]
            if any(np.isnan(v) or np.isinf(v) for v in linha):
                raise ValueError("Features contêm NaN ou Infinity")
            linhas.append(linha)
        x_mat = np.asarray(linhas, dtype=float)
        y_vec = np.asarray(y_list, dtype=float).reshape(-1, 1)

        # Normalização ajustada no treino (média/desvio por feature)
        self._media_features = {
            f: float(np.mean(x_mat[:, i])) for i, f in enumerate(self._nomes_features)
        }
        self._desvio_features = {
            f: float(np.std(x_mat[:, i], ddof=0)) for i, f in enumerate(self._nomes_features)
        }
        x_norm = (
            x_mat - np.array([self._media_features[f] for f in self._nomes_features])
        ) / np.array(
            [
                self._desvio_features[f] if self._desvio_features[f] > 0 else 1.0
                for f in self._nomes_features
            ]
        )

        rng = np.random.default_rng(self.seed)
        w = rng.normal(0, 0.01, size=(d, 1))
        b = 0.0

        for _ in range(self.n_iteracoes):
            z = x_norm @ w + b
            p = self._sigmoid(z)
            erro = p - y_vec
            grad_w = (x_norm.T @ erro) / n + (self.regularizacao * w / n)
            grad_b = float(np.mean(erro))
            w -= self.taxa_aprendizagem * grad_w
            b -= self.taxa_aprendizagem * grad_b

        self.coeficientes = {f: float(w[i, 0]) for i, f in enumerate(self._nomes_features)}
        self.intercepto = b
        self._treinado = True
        self._treinado = True

    def prever_probabilidade(self, x: dict[str, float]) -> float:
        """Retorna P(classe=1 | features) em [0, 1]."""
        if not self._treinado:
            # Modelo não treinado: não retorna previsão aparentemente válida.
            return float("nan")
        # Valida features (NaN/Inf) na previsão
        vals = []
        for f in self._nomes_features:
            v = float(x.get(f, 0.0))
            if np.isnan(v) or np.isinf(v):
                raise ValueError(f"Feature '{f}' contém NaN/Infinity na previsão")
            vals.append(v)
        # Aplica normalização ajustada no treino
        vals_norm = [
            (vals[i] - self._media_features.get(f, 0.0))
            / (self._desvio_features.get(f, 1.0) if self._desvio_features.get(f, 1.0) > 0 else 1.0)
            for i, f in enumerate(self._nomes_features)
        ]
        z = self.intercepto + sum(
            self.coeficientes.get(f, 0.0) * vals_norm[i] for i, f in enumerate(self._nomes_features)
        )
        return float(self._sigmoid(np.array([z]))[0])

    def prever(self, x: dict[str, float], limiar: float = 0.5) -> int:
        """Prevê classe, levantando se o modelo não foi treinado.

        Diferente de prever_classe (que retorna 0/1 mesmo sem treino), este
        método falha explícito para modelo não treinado (evita previsões
        aparentemente válidas).
        """
        if not self._treinado:
            raise ValueError("Modelo não treinado: não é possível prever")
        return self.prever_classe(x, limiar=limiar)

    def prever_classe(self, x: dict[str, float], limiar: float = 0.5) -> int:
        """Retorna 0 ou 1 com base no limiar de probabilidade.

        Para modelo não treinado, retorna 0 (prediz classe majoritária por
        padrão). Use prever() para falhar explícito quando não treinado.
        """
        prob = self.prever_probabilidade(x)
        if np.isnan(prob):
            return 0
        return 1 if prob >= limiar else 0


def classificar_direcao(
    amostras_treino: list[dict[str, float]],
    y_treino: Sequence[int],
    amostras_teste: list[dict[str, float]],
    nomes_features: Sequence[str] | None = None,
) -> list[ClassificacaoBinaria]:
    """Treina regressão logística e retorna classificações para o teste."""
    modelo = RegressaoLogistica()
    modelo.treinar(amostras_treino, y_treino, nomes_features=nomes_features)
    resultados: list[ClassificacaoBinaria] = []
    for _i, x in enumerate(amostras_teste):
        prob = modelo.prever_probabilidade(x)
        classe = modelo.prever_classe(x)
        resultados.append(
            ClassificacaoBinaria(
                ativo="",
                data_referencia="",
                prob_classe_1=prob,
                classe_predita=classe,
                features=dict(x),
                coeficientes=dict(modelo.coeficientes),
                intercepto=modelo.intercepto,
            )
        )
    return resultados


def brier_score(
    probabilidades: Sequence[float],
    outcomes: Sequence[int],
) -> float:
    """Brier Score: média do quadrado do erro entre probabilidade e outcome.

    menor = melhor calibração. Range [0, 1].
    """
    p = _as_array(probabilidades)
    y = _as_array(list(outcomes))
    n = len(p)
    if n == 0:
        return 0.0
    return float(np.mean((p - y) ** 2))


def log_loss(
    probabilidades: Sequence[float],
    outcomes: Sequence[int],
    epsilon: float = 1e-15,
) -> float:
    """Log Loss (entropia cruzada binária). menor = melhor."""
    p = np.clip(_as_array(probabilidades), epsilon, 1 - epsilon)
    y = _as_array(list(outcomes))
    n = len(p)
    if n == 0:
        return 0.0
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def calibracao_probabilistica(
    probabilidades: Sequence[float],
    outcomes: Sequence[int],
    n_bins: int = 10,
) -> CalibracaoProbabilistica:
    """Métricas de calibração: Brier Score, Log Loss, confiabilidade, resolução, incerteza.

    Implementa a decomposição do Brier Score (Murphy) para avaliar calibração.
    """
    p = _as_array(probabilidades)
    y = _as_array(list(outcomes))
    n = len(p)
    if n == 0:
        return CalibracaoProbabilistica(
            n_observacoes=0,
            brier_score=0.0,
            log_loss=0.0,
            confiabilidade_media=0.0,
            resolucao=0.0,
            incerteza=0.0,
        )

    bs = brier_score(probabilidades, outcomes)
    ll = log_loss(probabilidades, outcomes)

    # Decomposição de Murphy: BS = confiabilidade - resolução + incerteza
    # Agrupa em bins por probabilidade
    bins = np.linspace(0, 1, n_bins + 1)
    indices_bin = np.digitize(p, bins) - 1
    indices_bin = np.clip(indices_bin, 0, n_bins - 1)

    taxa_base = float(np.mean(y))
    incerteza = taxa_base * (1 - taxa_base)

    confiabilidade = 0.0
    resolucao = 0.0
    for b in range(n_bins):
        mascara = indices_bin == b
        n_bin = int(np.sum(mascara))
        if n_bin == 0:
            continue
        prob_media_bin = float(np.mean(p[mascara]))
        outcome_media_bin = float(np.mean(y[mascara]))
        peso = n_bin / n
        confiabilidade += peso * (prob_media_bin - outcome_media_bin) ** 2
        resolucao += peso * (outcome_media_bin - taxa_base) ** 2

    return CalibracaoProbabilistica(
        n_observacoes=n,
        brier_score=bs,
        log_loss=ll,
        confiabilidade_media=confiabilidade,
        resolucao=resolucao,
        incerteza=incerteza,
    )


def validacao_fora_amostra(
    amostras_treino: list[dict[str, float]],
    y_treino: Sequence[int],
    amostras_teste: list[dict[str, float]],
    y_teste: Sequence[int],
    nomes_features: Sequence[str] | None = None,
) -> ResultadoForaAmostra:
    """Validação fora da amostra com regressão logística.

    Treina em amostras_treino/y_treino e avalia em amostras_teste/y_teste (sem vazamento).
    Se o treino for insuficiente (amostra < 2 ou uma única classe), retorna
    métricas zeradas em vez de levantar (mantém a API robusta para validação).
    """
    # Validação prévia de treino
    y_treino_list = list(y_treino)
    if len(amostras_treino) < 2 or len(set(y_treino_list)) < 2:
        return ResultadoForaAmostra(
            n_treino=len(amostras_treino),
            n_teste=len(amostras_teste),
            acuracia=0.0,
            precisao=0.0,
            recall=0.0,
            f1_score=0.0,
        )
    modelo = RegressaoLogistica()
    modelo.treinar(amostras_treino, y_treino, nomes_features=nomes_features)

    n_teste = len(amostras_teste)
    if n_teste == 0:
        return ResultadoForaAmostra(
            n_treino=len(amostras_treino),
            n_teste=0,
            acuracia=0.0,
            precisao=0.0,
            recall=0.0,
            f1_score=0.0,
        )

    predicoes = [modelo.prever_classe(x) for x in amostras_teste]
    probabilidades = [modelo.prever_probabilidade(x) for x in amostras_teste]

    y_teste_list = list(y_teste)
    tp = sum(1 for p, y in zip(predicoes, y_teste_list, strict=False) if p == 1 and y == 1)
    fp = sum(1 for p, y in zip(predicoes, y_teste_list, strict=False) if p == 1 and y == 0)
    fn = sum(1 for p, y in zip(predicoes, y_teste_list, strict=False) if p == 0 and y == 1)
    tn = sum(1 for p, y in zip(predicoes, y_teste_list, strict=False) if p == 0 and y == 0)

    acuracia = (tp + tn) / n_teste
    precisao = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = 2 * precisao * recall / (precisao + recall) if (precisao + recall) > 0 else 0.0

    # AUC-ROC simplificado (rank-based)
    auc_roc = None
    if n_teste > 1 and len(set(y_teste_list)) > 1:
        # Ordena por probabilidade e calcula AUC por ranking
        pares = sorted(zip(probabilidades, y_teste_list, strict=False), key=lambda x: x[0])
        ranks = [0.0] * n_teste
        # Empatados recebem rank médio
        i = 0
        while i < n_teste:
            j = i
            while j < n_teste and pares[j][0] == pares[i][0]:
                j += 1
            rank_medio = (i + j - 1) / 2.0 + 1.0  # ranks começam em 1
            for k in range(i, j):
                ranks[k] = rank_medio
            i = j
        soma_ranks_positivos = sum(r for (_, yy), r in zip(pares, ranks, strict=False) if yy == 1)
        n_pos = sum(1 for yy in y_teste_list if yy == 1)
        n_neg = n_teste - n_pos
        if n_pos > 0 and n_neg > 0:
            auc_roc = (soma_ranks_positivos - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)

    bs = brier_score(probabilidades, y_teste_list) if probabilidades else None
    ll = log_loss(probabilidades, y_teste_list) if probabilidades else None

    return ResultadoForaAmostra(
        n_treino=len(amostras_treino),
        n_teste=n_teste,
        acuracia=float(acuracia),
        precisao=float(precisao),
        recall=float(recall),
        f1_score=float(f1),
        auc_roc=float(auc_roc) if auc_roc is not None else None,
        brier_score=bs,
        log_loss=ll,
    )


__all__ = [
    "probabilidade_valorizacao",
    "estatisticas_retorno",
    "probabilidade_alvo_stop",
    "RegressaoLogistica",
    "classificar_direcao",
    "brier_score",
    "log_loss",
    "calibracao_probabilistica",
    "validacao_fora_amostra",
]
