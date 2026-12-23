"""Laboratório quantitativo contínuo (V5) — execução real e confiabilidade científica.

Ciclo contínuo: GERAR -> TESTAR -> OTIMIZAR -> VALIDAR -> CLASSIFICAR ->
REGISTRAR -> EVOLUIR.

Integra:
- core.research.dados: candles OHLC reais (B3 COTAHIST/Parquet) e avaliação
  padronizada via MotorExecucao (custos, slippage, ledger).
- core.research.evolucao: genes estruturais, invalidação de fitness,
  NSGA-II (Pareto, dominância, crowding), penalidade de complexidade,
  walk-forward e teste final intocado.
- core.research.homologacao: gates DSR/PBO/multi-test com estados formais.
- core.research.persistencia: transações, UNIQUE, checkpoints, retry.

Primeira bateria (5 ativos): ITUB4, BBAS3, PETR4, VALE3, WEGE3.
Referência Buy and Hold registrada separadamente (não herda homologação
de outras estratégias).

Uso:
    python -m scripts.laboratorio_quant --db data/lab.db --ativos ITUB4,BBAS3,PETR4,VALE3,WEGE3
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import random
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from typing import Any

from core.execution import ExecucaoConfig, MOTOR_VERSAO
from core.research.dados import (
    avaliar_estrategia,
    carregar_candles,
    hash_dataset,
)
from core.research.evolucao import (
    FAMILIAS,
    INDICADORES,
    REGRAS,
    FILTROS,
    _PARAMS_PADRAO,
    Genoma,
    Indiv,
    avaliar,
    avaliar_teste_intocado,
    cruzar,
    decodificar,
    mutar,
    novo_indiv,
    pesquisa_nsga2,
    validar_walkforward,
)
from core.research.homologacao import (
    CriteriosHomologacao,
    EstadoCandidato,
    homologar,
)
from core.research.persistencia import LaboratorioDB

_ATIVOS_DEFAULT = ["ITUB4", "BBAS3", "PETR4", "VALE3", "WEGE3"]

# Parametros da bateria inicial
_POP_SIZE = 8
_N_GENERACOES = 4
_ANOINI = 2019
_ANOFIN = 2022  # bloco treino+validacao; teste final = ultimo ano de janela
_JANELA_FINAL = 60  # candles do teste final intocado
_SEMILLA = 42
_LIMITE_TEMPO_SEG = 3600  # tempo maximo por ativo (1h)
_CONVERGENCIA_PACIENCIA = 3  # geracoes sem melhora no Pareto -> para


# ---------------------------------------------------------------------------
# Sinais referenciais
# ---------------------------------------------------------------------------

def sinal_buy_hold(precos: list[float], i: int, **params: Any) -> int:
    """Sinal B&H: compra no primeiro candle e mantem posicao (sem vendas).
    
    Sem stops, sem alvos, sem saida. Posicao integral no ativo desde o
    primeiro candle ate o ultimo.
    """
    return 1 if i <= 0 else 0


def sinal_neutro(precos: list[float], i: int, **params: Any) -> int:
    """Sinal neutro: nenhuma posicao (zero trades)."""
    return 0


# ---------------------------------------------------------------------------
# Avaliacao paralela de um unico genoma (picklavel para ProcessPoolExecutor)
# ---------------------------------------------------------------------------

def _avaliar_genoma_tarefa(args: tuple[str, str, list, str, str, str]) -> dict[str, Any]:
    """Tarefa top-level para ProcessPoolExecutor (picklável).

    args: (genoma_json, cfg_json, candles_treino, strategy_id, version_id, dataset_hash)
    """
    genoma_json, cfg_json, candles, strategy_id, version_id, dataset_hash = args
    g = Genoma(**json.loads(genoma_json))
    cfg = ExecucaoConfig(**json.loads(cfg_json))
    ind = novo_indiv(g)
    try:
        avaliar(ind, candles, cfg, strategy_id=strategy_id, version_id=version_id, dataset_hash=dataset_hash)
    except Exception:  # nao derruba o worker
        pass
    m = ind.metricas or {}
    return {
        "genoma": genoma_json,
        "metricas": m,
        "fitness": ind.fitness,
        "objetivos": ind.objetivos,
        "avaliado": ind.avaliado(),
        "retornos_diarios": m.get("retornos_diarios") or [],
        "erro": m.get("erro"),
    }


# ---------------------------------------------------------------------------
# CSCV / PBO matrix: constroi matriz de retornos diarios de todos os
# candidatos para PBO comparavel.
# ---------------------------------------------------------------------------

def _construir_matriz_retornos(
    candidatos: list[dict[str, Any]],
) -> list[list[float]]:
    """Constrroi matriz (n_dias x n_candidatos) de retornos diarios.

    Alinha por indice de dia (posicao na lista), assumindo que todos
    avaliaram o mesmo bloco de teste final intocado.
    """
    if not candidatos:
        return []
    # Cada candidato tem retornos_diarios (lista de floats). Usa o comprimento
    # minimo para alinhar.
    min_len = min(
        len(c.get("retornos_diarios") or []) for c in candidatos
    )
    if min_len == 0:
        return []
    matriz: list[list[float]] = []
    for d in range(min_len):
        linha: list[float] = []
        for c in candidatos:
            rd = c.get("retornos_diarios") or []
            linha.append(rd[d] if d < len(rd) else 0.0)
        matriz.append(linha)
    return matriz


# ---------------------------------------------------------------------------
# Metadados de execucao (hash, commit, versao, configuracao, seed, periodos)
# ---------------------------------------------------------------------------

def _commit_atual() -> str:
    """Retorna o commit git atual (ou 'desconhecido')."""
    try:
        import subprocess
        r = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        if r.returncode == 0:
            return r.stdout.strip()[:12]
    except Exception:  # noqa: BLE001
        pass
    return "desconhecido"


def _config_hash(cfg: ExecucaoConfig) -> str:
    h = hashlib.sha256()
    h.update(
        f"capital={cfg.capital_inicial}|"
        f"taxa_corretagem={cfg.taxa_corretagem}|"
        f"taxa_emolumentos={cfg.taxa_emolumentos}|"
        f"slippage={cfg.slippage}|"
        f"desfase={cfg.desfase_execucao}|"
        f"stop={cfg.stop_pct}|"
        f"alvo={cfg.alvo_pct}|"
        f"fator_aloc={cfg.fator_alocacao}".encode()
    )
    return h.hexdigest()[:16]


# ---------------------------------------------------------------------------
# Execucao de um ativo (bateria completa)
# ---------------------------------------------------------------------------

def executar_ativo(
    db: LaboratorioDB,
    ativo: str,
    *,
    cfg: ExecucaoConfig,
    pop_size: int = _POP_SIZE,
    n_geracoes: int = _N_GENERACOES,
    criterios: CriteriosHomologacao | None = None,
    ano_ini: int = _ANOINI,
    ano_fim: int = _ANOFIN,
    janela_final: int = _JANELA_FINAL,
    historico_inicio: int | None = None,
    paciencia: int = _CONVERGENCIA_PACIENCIA,
) -> dict[str, Any]:
    """Executa bateria completa de um ativo com todos os requisitos V5.

    Etapas:
    1. Carrega candles reais; separa treino e teste final intocado.
    2. Registra experimento com metadados (dataset hash, commit, versao motor,
       configuracao, seed, periodos).
    3. GERAR: populacao inicial + geracoes NSGA-II (paralela via
       ProcessPoolExecutor).
    4. TESTAR: avalia cada candidato; persiste todos (incluindo rejeitados).
    5. OTIMIZAR: selecao NSGA-II, fronteira de Pareto.
    6. VALIDAR: walk-forward + teste final intocado (apenas o melhor).
    7. CLASSIFICAR: ranking por retorno liquido OOS.
    8. REGISTRAR: homologacao com matriz CSCV/PBO comparavel de todos.
    9. EVOLUIR: checkpoints para retomada.
    """
    criterios = criterios or CriteriosHomologacao()
    t_inicio = time.perf_counter()

    # --- 1. Dados reais e separacao treino / teste final intocado ---
    candles = carregar_candles(ativo, historico_inicio or ano_ini, ano_fim)
    if len(candles) < 500:
        raise RuntimeError(f"{ativo}: dados insuficientes ({len(candles)} candles)")

    n = len(candles)
    corte = n - janela_final
    treino = candles[:corte]
    teste_intocado = candles[corte:]

    # Metadados de execucao
    dh = hash_dataset(treino)
    commit = _commit_atual()
    cfg_hash = _config_hash(cfg)

    exp_id = db.iniciar_experimento(
        f"exp_{ativo}_v5",
        ativo,
        ano_ini=ano_ini,
        ano_fim=ano_fim,
        dataset_hash=dh,
    )
    # Salva metadados no checkpoint inicial
    db.checkpoint(exp_id, "METADADOS", {
        "ativo": ativo,
        "dataset_hash": dh,
        "commit": commit,
        "motor_versao": MOTOR_VERSAO,
        "config_hash": cfg_hash,
        "seed": _SEMILLA,
        "ano_ini": ano_ini,
        "ano_fim": ano_fim,
        "n_candles_treino": len(treino),
        "n_candles_teste": len(teste_intocado),
        "pop_size": pop_size,
        "n_geracoes": n_geracoes,
    })

    # --- 2. GERAR + TESTAR: NSGA-II com avaliacao paralela ---
    rng = random.Random(_SEMILLA)
    pop: list[Indiv] = []
    todos_candidatos: list[dict[str, Any]] = []  # para matriz PBO

    # Populacao inicial
    for _ in range(pop_size):
        g = Genoma(
            familia=rng.choice(FAMILIAS),
            indicadores=tuple(
                rng.sample(INDICADORES, rng.randint(0, 2))
            ),
            regras=tuple(
                rng.sample(REGRAS, rng.randint(0, 2))
            ),
            filtros=tuple(
                rng.sample(FILTROS, rng.randint(0, 2))
            ),
            parametros=dict(
                _PARAMS_PADRAO.get(rng.choice(FAMILIAS), {})
            ),
        )
        ind = novo_indiv(g)
        avaliar(ind, treino, cfg, strategy_id=exp_id, version_id="1")
        pop.append(ind)

    n_trials_acumulado = pop_size
    historico_melhor: list[float] = []
    ultimo_melhor = 0

    for gen in range(n_geracoes):
        t_gen = time.perf_counter()
        # Checkpoint da geracao atual (populacao completa, RNG, candidatos avaliados)
        db.checkpoint(exp_id, f"GERACAO_{gen}", {
            "geracao": gen,
            "pop_size": len(pop),
            "semilla": _SEMILLA,
            "candidatos_avaliados": len([i for i in pop if i.avaliado()]),
            "populacao": [
                {
                    "genoma": i.genoma.__dict__,
                    "fitness": i.fitness,
                    "objetivos": i.objetivos,
                    "metricas": i.metricas,
                    "geracao": i.geracao,
                }
                for i in pop
            ],
            "rng_state": rng.getstate(),
            "tempo_geracao_seg": round(time.perf_counter() - t_inicio, 2),
        })

        # Selecao pais (NSGA-II)
        pais = _selecionar_pais(pop, rng)

        # GERACAO de filhos via operadores (fitness invalido -> deve ser avaliado)
        filhos: list[Indiv] = []
        while len(filhos) < pop_size:
            p1 = _torneio(pais, rng)
            p2 = _torneio(pais, rng)
            filho_g = cruzar(p1.genoma, p2.genoma, rng)
            filho_g = mutar(filho_g, rng, taxa=0.25)
            filho = novo_indiv(filho_g, geracao=gen + 1)
            filhos.append(filho)

        # TESTAR: avaliacao paralela de todos (pais + filhos)
        todos_para_avaliar = list(pop) + filhos
        n_trials_acumulado += len(todos_para_avaliar)

        # Avaliacao sequencial (evita falhas de spawn/OpenBLAS em ProcessPoolExecutor)
        avaliados: dict[int, dict[str, Any]] = {}
        for idx, ind in enumerate(todos_para_avaliar):
            try:
                r = _avaliar_genoma_tarefa((
                    json.dumps(ind.genoma.__dict__, default=str),
                    json.dumps(cfg.__dict__, default=str),
                    list(treino),
                    exp_id,
                    "1",
                    dh,
                ))
                avaliados[idx] = r
            except Exception:  # noqa: BLE001
                avaliados[idx] = {
                    "genoma": json.dumps(ind.genoma.__dict__, default=str),
                    "metricas": {},
                    "fitness": None,
                    "objetivos": None,
                    "avaliado": False,
                    "retornos_diarios": [],
                    "erro": "worker_excecao",
                }

        # Reconstroi individuos avaliados
        nova_pop: list[Indiv] = []
        for idx, ind in enumerate(todos_para_avaliar):
            r = avaliados.get(idx, {})
            m = r.get("metricas") or {}
            ind.metricas = m
            ind.objetivos = r.get("objetivos")
            ind.fitness = r.get("fitness")
            # Persiste candidato (todos, incluindo rejeitados)
            aprovado_treino = bool(
                m.get("reconciliado", 0.0) == 1.0 and m.get("n_operacoes", 0.0) > 0
            )
            if not aprovado_treino:
                if m.get("erro"):
                    motivos_rej = "invalido_excecao_avaliacao"
                elif m.get("reconciliado", 0.0) < 0.5:
                    motivos_rej = "invalido_reconciliacao"
                elif m.get("n_operacoes", 0.0) <= 0:
                    motivos_rej = "sem_operacoes_no_treino"
                else:
                    motivos_rej = "falhou_filtros_treino"
            else:
                motivos_rej = None
            db.salvar_candidato(
                exp_id,
                None,
                ind.genoma,
                m,
                fitness=ind.fitness,
                objetivos=ind.objetivos,
                aprovado=aprovado_treino,
                motivos_rejeicao=motivos_rej,
            )
            # Coleta para matriz PBO
            todos_candidatos.append({
                "genoma": ind.genoma.chave(),
                "metricas": m,
                "retornos_diarios": m.get("retornos_diarios") or [],
                "avaliado_treino": aprovado_treino,
            })
            nova_pop.append(ind)

        # Selecao NSGA-II para proxima geracao
        pop = _selecionar_nsga2(nova_pop, pop_size)

        # Critério de convergência: sem melhora na fronteira de Pareto
        pf = _pareto_front(pop)
        melhor_ret = max((i.metricas.get("retorno_liq", -math.inf) for i in pf), default=-math.inf)
        if gen > 0 and melhor_ret <= historico_melhor[-1]:
            paciencia_consumida = gen - ultimo_melhor
        else:
            paciencia_consumida = 0
            ultimo_melhor = gen
        historico_melhor.append(melhor_ret)
        print(json.dumps({
            "ativo": ativo, "geracao": gen + 1, "n_geracoes": n_geracoes,
            "melhor_retorno_treino": round(melhor_ret, 6),
            "n_candidatos": len(todos_candidatos),
        }, default=str), flush=True)
        if paciencia > 0 and paciencia_consumida >= paciencia:
            print(json.dumps({"ativo": ativo, "geracao": gen + 1, "convergencia": True}, default=str), flush=True)
            break

    # --- 3. CLASSIFICAR: ranking da fronteira de Pareto ---
    melhores = sorted(
        pop,
        key=lambda x: x.metricas.get("retorno_liq", 0.0),
        reverse=True,
    )

    # --- 4. VALIDAR: walk-forward + teste final intocado (apenas o melhor) ---
    melhor = melhores[0] if melhores else None
    resultado_final: dict[str, Any] = {}

    if melhor is not None:
        # Walk-forward no bloco de treino
        wfv = validar_walkforward(treino, cfg, melhor.genoma, janela_treino=180, janela_teste=60)

        # Teste final INTOCADO (unico, nunca usado para selecao)
        m_final = avaliar_teste_intocado(teste_intocado, cfg, melhor.genoma, historico_candles=treino, strategy_id=exp_id, version_id="1")

        # Homologacao com matriz CSCV/PBO comparavel de TODOS os candidatos
        # com operacoes (treino). O teste final permanece intocado; PBO e'
        # estimado no treino para detectar sobreajuste da selecao.
        candidatos_com_ops = [
            c for c in todos_candidatos
            if (c.get("metricas") or {}).get("n_operacoes", 0.0) > 0
            and (c.get("retornos_diarios") or [])
        ]
        matriz_retornos = _construir_matriz_retornos(candidatos_com_ops)
        if len(matriz_retornos) == 0 or len(candidatos_com_ops) < 2:
            matriz_retornos = None

        # p-valor do melhor candidato no teste final (Monte Carlo sob nulo)
        # + p-valores de todos os candidatos no treino para correcao de
        # multiplas hipoteses.
        import numpy as np
        p_valores_treino: list[float] = []
        for ci, c in enumerate(todos_candidatos):
            rd = c.get("retornos_diarios") or []
            sh = _sharpe_de(rd)
            n = len(rd)
            if n < 5:
                p_valores_treino.append(1.0)
                continue
            arr = np.asarray(rd, dtype=float)
            arr = arr[np.isfinite(arr)]
            if len(arr) < 5:
                p_valores_treino.append(1.0)
                continue
            vol = float(np.std(arr, ddof=1)) if np.std(arr, ddof=1) > 0 else 0.01
            rng_mc = np.random.default_rng(_SEMILLA + ci)
            null_sharpes = []
            for _ in range(100):
                sim = rng_mc.normal(0.0, vol, size=len(arr))
                null_sharpes.append(_sharpe_de(sim.tolist()))
            null_arr = np.asarray(null_sharpes, dtype=float)
            p_val = float(np.mean(null_arr >= sh)) if len(null_arr) else 1.0
            p_val = max(1.0 / 101.0, min(1.0, p_val))
            p_valores_treino.append(p_val)

        # p-valor do melhor no teste final
        rd_final = list(m_final.get("retornos_diarios") or [])
        p_valor_melhor_final = 1.0
        if len(rd_final) >= 5:
            arr = np.asarray(rd_final, dtype=float)
            arr = arr[np.isfinite(arr)]
            if len(arr) >= 5:
                sh = _sharpe_de(rd_final)
                vol = float(np.std(arr, ddof=1)) if np.std(arr, ddof=1) > 0 else 0.01
                rng_mc = np.random.default_rng(_SEMILLA + 99991)
                null_sharpes = []
                for _ in range(100):
                    sim = rng_mc.normal(0.0, vol, size=len(arr))
                    null_sharpes.append(_sharpe_de(sim.tolist()))
                null_arr = np.asarray(null_sharpes, dtype=float)
                p_valor_melhor_final = float(np.mean(null_arr >= sh)) if len(null_arr) else 1.0
                p_valor_melhor_final = max(1.0 / 101.0, min(1.0, p_valor_melhor_final))

        # variancia dos Sharpes entre candidatos (DSR)
        sharpes_cand = [_sharpe_de(c.get("retornos_diarios") or []) for c in todos_candidatos]
        var_sharpes = float(np.var(sharpes_cand)) if len(sharpes_cand) > 1 else 1.0
        if not np.isfinite(var_sharpes) or var_sharpes <= 0:
            var_sharpes = 1.0

        res_hom = homologar(
            retornos_teste=list(m_final.get("retornos_diarios") or []),
            n_operacoes=m_final.get("n_operacoes", 0.0),
            reconciliado=m_final.get("reconciliado", 0.0),
            retorno_liq_teste=m_final.get("retorno_liq", 0.0),
            n_trials=n_trials_acumulado,
            matriz_folds=matriz_retornos,
            p_valores=p_valores_treino,
            p_valor_candidato=p_valor_melhor_final,
            var_sharpes=var_sharpes,
            criterios=criterios,
        )

        # Persiste homologacao do melhor
        cid_melhor = db.salvar_candidato(
            exp_id,
            None,
            melhor.genoma,
            m_final,
            fitness=melhor.fitness,
            objetivos=melhor.objetivos,
            aprovado=res_hom.aprovada,
            motivos_rejeicao=None if res_hom.aprovada else ";".join(res_hom.motivos),
        )
        db.salvar_homologacao(cid_melhor, res_hom)

        # --- 5. Buy and Hold referencia (separado, não herda homologação) ---
        exp_bh = db.iniciar_experimento(f"exp_{ativo}_bh_v5", ativo, ano_ini=ano_ini, ano_fim=ano_fim)
        db.checkpoint(exp_bh, "METADADOS", {
            "ativo": ativo,
            "dataset_hash": hash_dataset(teste_intocado),
            "commit": commit,
            "motor_versao": MOTOR_VERSAO,
            "config_hash": cfg_hash,
            "tipo": "referencia_buy_hold",
        })
        cfg_bh = ExecucaoConfig(
            capital_inicial=cfg.capital_inicial,
            taxa_corretagem=cfg.taxa_corretagem,
            taxa_emolumentos=cfg.taxa_emolumentos,
            slippage=cfg.slippage,
            desfase_execucao=cfg.desfase_execucao,
            stop_pct=0.0,
            alvo_pct=0.0,
            fator_alocacao=1.0,
        )
        m_bh = avaliar_estrategia(
            teste_intocado, sinal_buy_hold, {}, cfg_bh,
            strategy_id=f"{exp_bh}_bh", version_id="1",
        )
        cid_bh = db.salvar_candidato(
            exp_bh, None, Genoma(familia="buy_hold"), m_bh,
            aprovado=False, motivos_rejeicao="referencia_buy_hold_nao_homologada",
        )
        # B&H recebe sua propria (não compartilhada) avaliacao de homologacao
        # simplificada (apenas referencia, sem DSR/PBO de outras estrategias)
        res_bh = homologar(
            retornos_teste=list(m_bh.get("retornos_diarios") or []),
            n_operacoes=m_bh.get("n_operacoes", 0.0),
            reconciliado=m_bh.get("reconciliado", 0.0),
            retorno_liq_teste=m_bh.get("retorno_liq", 0.0),
            n_trials=1,
            matriz_folds=None,
            p_valores=None,
            criterios=CriteriosHomologacao(dsr_minimo=0.0, pbo_maximo=1.0, alpha=1.0),
        )
        db.salvar_homologacao(cid_bh, res_bh)

        # Salva resultado final
        db.salvar_resultado_final(
            exp_id,
            ativo,
            melhor.genoma,
            {
                "retorno_liq_teste": m_final.get("retorno_liq", 0.0),
                "sharpe_teste": m_final.get("sharpe", 0.0),
                "n_operacoes_teste": m_final.get("n_operacoes", 0.0),
                "mdd": m_final.get("mdd", 0.0),
                "reconciliado": m_final.get("reconciliado", 0.0),
                "walkforward_estabilidade": wfv.get("estabilidade_walkforward"),
                "n_candidatos_total": len(todos_candidatos),
                "n_candidatos_validos_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("reconciliado", 0.0) == 1.0 and (c.get("metricas") or {}).get("n_operacoes", 0.0) > 0),
                "n_candidatos_sem_operacoes_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("n_operacoes", 0.0) <= 0),
                "n_candidatos_invalidos_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("reconciliado", 0.0) < 0.5 or (c.get("metricas") or {}).get("erro")),
                "n_candidatos_aprovados_treino": sum(1 for c in todos_candidatos if c["avaliado_treino"]),
                "homologacao": {
                    "aprovada": res_hom.aprovada,
                    "estado": res_hom.estado,
                    "motivos": res_hom.motivos,
                    "dsr": res_hom.dsr,
                    "pbo": res_hom.pbo,
                    "p_valor_corrigido": res_hom.p_valor_corrigido,
                    "p_valor_bruto_melhor": p_valor_melhor_final,
                },
                "buy_hold": {
                    "retorno_liq": m_bh.get("retorno_liq", 0.0),
                    "sharpe": m_bh.get("sharpe", 0.0),
                    "n_operacoes": m_bh.get("n_operacoes", 0.0),
                },
                "metadados": {
                    "dataset_hash": dh,
                    "commit": commit,
                    "motor_versao": MOTOR_VERSAO,
                    "config_hash": cfg_hash,
                    "seed": _SEMILLA,
                    "ano_ini": ano_ini,
                    "ano_fim": ano_fim,
                    "pop_size": pop_size,
                    "n_geracoes_exec": gen + 1,
                    "n_trials": n_trials_acumulado,
                    "tempo_total_seg": round(time.perf_counter() - t_inicio, 2),
                },
            },
        )

        db.fechar_experimento(exp_id, "concluido")
        db.fechar_experimento(exp_bh, "concluido")

        resultado_final = {
            "ativo": ativo,
            "n_candles": n,
            "n_treino": len(treino),
            "n_teste_intocado": len(teste_intocado),
            "melhor_genoma": melhor.genoma.chave(),
            "metricas_final": {k: v for k, v in m_final.items() if k != "retornos_diarios"},
            "homologacao": {
                "aprovada": res_hom.aprovada,
                "estado": res_hom.estado,
                "motivos": res_hom.motivos,
                "dsr": res_hom.dsr,
                "pbo": res_hom.pbo,
            },
            "buy_hold": {
                "retorno_liq": m_bh.get("retorno_liq", 0.0),
                "sharpe": m_bh.get("sharpe", 0.0),
            },
            "wfv": {
                "n_janelas": wfv.get("n_janelas"),
                "estabilidade": wfv.get("estabilidade_walkforward"),
            },
            "n_candidatos_total": len(todos_candidatos),
            "n_candidatos_validos_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("reconciliado", 0.0) == 1.0 and (c.get("metricas") or {}).get("n_operacoes", 0.0) > 0),
            "n_candidatos_sem_operacoes_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("n_operacoes", 0.0) <= 0),
            "n_candidatos_invalidos_treino": sum(1 for c in todos_candidatos if (c.get("metricas") or {}).get("reconciliado", 0.0) < 0.5 or (c.get("metricas") or {}).get("erro")),
            "n_candidatos_aprovados_treino": sum(1 for c in todos_candidatos if c["avaliado_treino"]),
            "tempo_total_seg": round(time.perf_counter() - t_inicio, 2),
            "metadados": {
        "dataset_hash": dh,
        "commit": commit,
        "motor_versao": MOTOR_VERSAO,
        "config_hash": cfg_hash,
        "seed": _SEMILLA,
        "ano_ini": ano_ini,
        "ano_fim": ano_fim,
    },
        }
    else:
        db.fechar_experimento(exp_id, "falhou_sem_individuos")
        resultado_final = {
            "ativo": ativo,
            "erro": "nenhum_individuo_avaliado",
            "tempo_total_seg": round(time.perf_counter() - t_inicio, 2),
        }

    return resultado_final


# ---------------------------------------------------------------------------
# Helpers NSGA-II locais (selecao, torneio, Pareto)
# ---------------------------------------------------------------------------

def _selecionar_pais(pop: list[Indiv], rng: random.Random) -> list[Indiv]:
    from core.research.evolucao import selecionar_nsga2
    return selecionar_nsga2(pop, len(pop))


def _torneio(pop: list[Indiv], rng: random.Random) -> Indiv:
    from core.research.evolucao import sort_nao_dominado, distancia_crowding
    a, b = rng.choice(list(pop)), rng.choice(list(pop))
    if a.objetivos is None and b.objetivos is None:
        return a
    if a.objetivos is None:
        return b
    if b.objetivos is None:
        return a
    fronts = sort_nao_dominado(pop)
    rank: dict[int, int] = {}
    crowding: dict[int, float] = {}
    for fi, front in enumerate(fronts):
        dists = distancia_crowding(front)
        for ind, d in zip(front, dists):
            rank[id(ind)] = fi
            crowding[id(ind)] = d
    ra, rb = rank.get(id(a), 999), rank.get(id(b), 999)
    if ra != rb:
        return a if ra < rb else b
    ca, cb = crowding.get(id(a), 0.0), crowding.get(id(b), 0.0)
    return a if ca >= cb else b


def _selecionar_nsga2(pop: list[Indiv], tamanho: int) -> list[Indiv]:
    from core.research.evolucao import selecionar_nsga2
    return selecionar_nsga2(pop, tamanho)


def _pareto_front(pop: list[Indiv]) -> list[Indiv]:
    from core.research.evolucao import sort_nao_dominado
    fronts = sort_nao_dominado(pop)
    return fronts[0] if fronts else []


def _sharpe_de(retornos: list[float]) -> float:
    from core.validation.engine import sharpe_ratio
    return sharpe_ratio(list(retornos))


# ---------------------------------------------------------------------------
# Orquestrador principal
# ---------------------------------------------------------------------------

def main() -> int:
    ap = argparse.ArgumentParser(description="Laboratorio quantitativo V5")
    ap.add_argument("--db", default="data/lab.db")
    ap.add_argument("--ativos", default=",".join(_ATIVOS_DEFAULT))
    ap.add_argument("--pop-size", type=int, default=_POP_SIZE)
    ap.add_argument("--n-geracoes", type=int, default=_N_GENERACOES)
    ap.add_argument("--ano-ini", type=int, default=_ANOINI)
    ap.add_argument("--ano-fim", type=int, default=_ANOFIN)
    ap.add_argument("--janela-final", type=int, default=_JANELA_FINAL)
    ap.add_argument("--historico-ini", type=int, default=None)
    ap.add_argument("--paciencia", type=int, default=_CONVERGENCIA_PACIENCIA)
    args = ap.parse_args()

    ativos = [a.strip().upper() for a in args.ativos.split(",") if a.strip()]
    db = LaboratorioDB(args.db)
    resultados: list[dict[str, Any]] = []

    for ativo in ativos:
        try:
            r = executar_ativo(
                db,
                ativo,
                cfg=ExecucaoConfig(capital_inicial=1_000_000.0, stop_pct=0.0, alvo_pct=0.0),
                pop_size=args.pop_size,
                n_geracoes=args.n_geracoes,
                ano_ini=args.ano_ini,
                ano_fim=args.ano_fim,
                janela_final=args.janela_final,
                historico_inicio=args.historico_ini,
                paciencia=args.paciencia,
            )
            resultados.append(r)
            print(json.dumps({"ativo": ativo, "ok": r.get("erro") is None}, default=str))
        except Exception as exc:  # noqa: BLE001
            print(json.dumps({"ativo": ativo, "ok": False, "erro": str(exc)}, default=str))

    # --- RELATORIO FINAL ---
    print("\n=== RELATORIO DO LABORATORIO V5 ===")
    print(f"Ativos processados: {len(resultados)}")
    print(f"Populacao: {_POP_SIZE}, Geracoes: {_N_GENERACOES}, Seed: {_SEMILLA}")
    print(f"Commit: {_commit_atual()}")
    print()
    for r in resultados:
        if r.get("erro"):
            print(f"  {r['ativo']}: ERRO - {r['erro']}")
            continue
        h = r.get("homologacao", {})
        bh = r.get("buy_hold", {})
        md = r.get("metadados", {})
        print(
            f"  {r['ativo']}: "
            f"cand={r['n_candidatos_total']} "
            f"aprov_treino={r['n_candidatos_aprovados_treino']} "
            f"ret_liq_final={r['metricas_final'].get('retorno_liq', 0):.4f} "
            f"sharpe={r['metricas_final'].get('sharpe', 0):.3f} "
            f"homologado={h.get('aprovada')} "
            f"(dsr={(h.get('dsr') or 0):.3f}, pbo={(h.get('pbo') or 0):.3f}) "
            f"B&H_ret={bh.get('retorno_liq', 0):.4f} "
            f"tempo={r.get('tempo_total_seg', 0):.1f}s"
        )
        print(
            f"      metadados: hash={md.get('dataset_hash','')[:12]}... "
            f"commit={md.get('commit')} versao_motor={md.get('motor_versao')} "
            f"seed={md.get('seed')} periodo={md.get('ano_ini')}-{md.get('ano_fim')}"
        )
    print("\n=== Fim do relatorio ===")

    db.fechar()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
