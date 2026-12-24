"""V7.4 — Deteccao de anomalias / hipoteses de eventos corporativos (P0/P6).

Gerar HIPOTESES, nunca ajustes automaticos. Cada anomalia e classificada como
hipotese com fator estimado, evidencia (retorno, volume, faccot/indopc do COTAHIST)
e status (PENDENTE_CONFIRMACAO / QUARENTENA / POSSIVEL_FALTO_PARSING). Aplicacao
so depois de confirmacao documental (ver reports/data/*).

Metodos: salto absoluto/relativo, MAD robusto, quantis, ratios de fator comuns
(1.1..10 e fracionarios de grupamento), comparacao volume/escala. Nao usa winsor
como substituto de correcao. Nao remove retornos legitimos.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

# fatores comuns para hipotese (nao confirma)
FATORES_COMUNS = [1.0, 1.1, 1.2, 1.25, 1.3, 1.5, 2.0, 2.5, 3.0, 4.0, 5.0, 10.0,
                  0.5, 0.4, 0.3333, 0.25, 0.2, 0.1]


def _mad(x: np.ndarray) -> float:
    x = x[np.isfinite(x)]
    if len(x) == 0:
        return 0.0
    med = np.median(x)
    return float(np.median(np.abs(x - med)))


def _fator_plausivel(ret: float) -> tuple[float | None, bool]:
    """Estima fator e retorna (fator, plausivel) — plausivel se o fator esta
    proximo de um fator comum (desdobramento/grupamento/bonificacao) em log."""
    if ret < 0:
        den = 1.0 + ret
        if den <= 0:
            return None, False
        cand = 1.0 / den
    else:
        cand = 1.0 + ret
    if cand <= 0:
        return None, False
    # distancia em log ao fator comum mais proximo
    fator = min(FATORES_COMUNS, key=lambda f: abs(np.log(f / cand)))
    plausivel = abs(np.log(fator / cand)) <= 0.25  # ~22% em log
    # movimentos muito grandes (>55%) sao sempre investigados (podem ser erro/parsing)
    if abs(ret) >= 0.55:
        plausivel = True
    return float(fator), plausivel


def detectar_anomalias(precos: pd.DataFrame, limiar_z: float = 6.0,
                    limiar_ret: float = 0.40, vol_ratio: float = 4.0,
                    volumes: pd.DataFrame | None = None,
                    faccot_col: str | None = None,
                    ) -> pd.DataFrame:
    """Detecta possiveis eventos/anomalias em precos brutos (por coluna=ativo).

    So sinaliza saltos >= limiar_ret (default 40%) ou outlier MAD, e APENAS se o
    fator implicito for plausivel (proximo de fator comum) ou movimento >=55%.
    Se `volumes` for fornecido, registra volume_ratio (advisory: eventos costumam
    vir com volume anormal; nao e confirmação). Retorna hipoteses (NAO ajusta).
    """
    rets = precos.pct_change(fill_method=None)
    registros = []
    for col in precos.columns:
        r = rets[col]
        med = np.nanmedian(r.values)
        mad = _mad(r.values)
        scale = mad * 1.4826 if mad > 0 else np.nanstd(r.values)
        for data in r.index:
            if pd.isna(r.at[data]):
                continue
            ret = float(r.at[data])
            motivo = None
            if abs(ret) >= limiar_ret:
                motivo = "salto_grande"
            if np.isfinite(scale) and scale > 0:
                z = abs(ret - med) / scale
                if z >= limiar_z and motivo is None:
                    motivo = "outlier_mad"
            if motivo is None:
                continue
            fator_est, plausivel = _fator_plausivel(ret)
            if not plausivel:
                continue  # movimentos fora de fatores comuns -> nao hipotese de evento
            # volume ratio na data (advisory)
            vr = None
            if volumes is not None and col in volumes.columns:
                v = volumes[col].reindex(precos.index)
                vmed = np.nanmedian(v.values)
                if vmed and np.isfinite(vmed) and vmed > 0 and pd.notna(v.at[data]):
                    vr = float(v.at[data] / vmed)
            registros.append({
                "ativo": col, "data": str(data.date()) if hasattr(data, "date") else str(data),
                "retorno": round(ret, 6), "fator_estimado": fator_est,
                "z_mad": round(float(z), 2) if np.isfinite(scale) and scale > 0 else None,
                "volume_ratio": round(vr, 3) if vr is not None and np.isfinite(vr) else None,
                "motivo": motivo, "faccot": None, "indopc": None,
                "hipotese": "desdobramento/grupamento" if ret < 0 else "bonificacao/subscription",
                "status": "PENDENTE_CONFIRMACAO",
                "observacao": "nao ajustar sem confirmacao documental",
            })
    return pd.DataFrame(registros)


def estimar_fator_evento(retorno: float, tipo: str | None = None) -> float | None:
    """Estima fator de conversao a partir do retorno bruto (HIPOTESE).

    Desdobramento (queda): F = 1/(1+r)  (ex: r=-0.5 -> F=2).
    Bonificacao/subscription (subida): F = 1+r (ex: r=+0.3 -> F=1.3).
    Retorna None se inconsistente. NAO confirma; apenas estimativa.
    """
    if tipo == "desdobramento" and retorno < 0:
        den = 1.0 + retorno
        return 1.0 / den if den > 0 else None
    if tipo in ("bonificacao", "subscription", "restituicao") and retorno > 0:
        return 1.0 + retorno
    if tipo is None:
        # heuristic: queda grande -> desdobramento; subida grande -> bonificacao
        if retorno < 0:
            den = 1.0 + retorno
            return 1.0 / den if den > 0 else None
        if retorno > 0:
            return 1.0 + retorno
    return None
