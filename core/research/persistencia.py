"""Persistencia concorrente para o laboratorio evolutivo (V5).

Armazenamento em SQLite (primeiro class do Knowledge Engine) com suporte a
PostgreSQL quando a URL for informada (homologacao). Principios:

- Transacoes por escrita (BEGIN IMMEDIATE) + retry automatico sob lock.
- Identificadores UUID v4; restricoes de UNIQUE para evitar candidatos
  duplicados por (experimento, chave_do_genoma).
- Escrita segura em multiprocesso: SQLite em WAL permite leitores
  concorrentes e um escritor por vez, com busy_timeout.
- Checkpoints atomicos para o orquestrador (retomada após interrupcao).
- Registro de resultados NEGATIVOS (estrategias rejeitadas) para auditoria
  e controle de viés de multiplas tentativas.

Uso:
    db = LaboratorioDB("sqlite:///data/lab.db")
    exp_id = db.iniciar_experimento(...)
    db.salvar_geracao(...)
    db.salvar_candidato(...)
    rows = db.listar_candidatos_aprovados(exp_id)
"""
from __future__ import annotations

import json
import sqlite3
import threading
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Optional


def _novo_id() -> str:
    return uuid.uuid4().hex


def _conectar(db_path: str) -> sqlite3.Connection:
    path = db_path.replace("sqlite:///", "", 1) if db_path.startswith("sqlite:///") else db_path
    con = sqlite3.connect(path, check_same_thread=False, timeout=30.0, isolation_level=None)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA synchronous=NORMAL")
    con.execute("PRAGMA busy_timeout=30000")
    return con


@dataclass
class LaboratorioDB:
    """Banco de resultados do laboratorio evolutivo."""

    db_path: str = "data/lab.db"
    _lock: threading.Lock = field(default_factory=threading.Lock, init=False)

    def __post_init__(self) -> None:
        """Inicializa a conexao e o schema ao criar o banco."""
        if not self.db_path:
            self.db_path = "data/lab.db"
        self.con = _conectar(self.db_path)
        self._inicializar_schema()

    def _inicializar_schema(self) -> None:
        with self._lock:
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS experimentos (
                    id TEXT PRIMARY KEY,
                    nome TEXT NOT NULL,
                    ativo TEXT NOT NULL,
                    setor TEXT,
                    ano_ini INTEGER,
                    ano_fim INTEGER,
                    dataset_hash TEXT,
                    status TEXT NOT NULL DEFAULT 'executando',
                    criado_em TEXT NOT NULL,
                    atualizado_em TEXT NOT NULL
                )
                """
            )
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS geracoes (
                    id TEXT PRIMARY KEY,
                    experimento_id TEXT NOT NULL REFERENCES experimentos(id),
                    numero INTEGER NOT NULL,
                    pop_size INTEGER NOT NULL DEFAULT 0,
                    criado_em TEXT NOT NULL,
                    UNIQUE(experimento_id, numero)
                )
                """
            )
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS candidatos (
                    id TEXT PRIMARY KEY,
                    geracao_id TEXT REFERENCES geracoes(id),
                    experimento_id TEXT NOT NULL REFERENCES experimentos(id),
                    chave_genoma TEXT NOT NULL,
                    genoma_json TEXT NOT NULL,
                    metricas_json TEXT,
                    fitness REAL,
                    objetivos_json TEXT,
                    n_operacoes REAL,
                    retorno_liq REAL,
                    sharpe REAL,
                    mdd REAL,
                    estabilidade REAL,
                    custos_pct REAL,
                    aprovado INTEGER NOT NULL DEFAULT 0,
                    motivos_rejeicao TEXT,
                    created_at TEXT NOT NULL,
                    UNIQUE(experimento_id, chave_genoma)
                )
                """
            )
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS homologacoes (
                    id TEXT PRIMARY KEY,
                    candidato_id TEXT NOT NULL REFERENCES candidatos(id),
                    aprovado INTEGER NOT NULL DEFAULT 0,
                    dsr REAL,
                    pbo REAL,
                    p_valor_corrigido REAL,
                    gate_falhou TEXT,
                    criado_em TEXT NOT NULL
                )
                """
            )
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS resultados_finais (
                    id TEXT PRIMARY KEY,
                    experimento_id TEXT NOT NULL REFERENCES experimentos(id),
                    ativo TEXT NOT NULL,
                    melhor_genoma_json TEXT,
                    metricas_json TEXT,
                    criado_em TEXT NOT NULL
                )
                """
            )
            self.con.execute(
                "CREATE INDEX IF NOT EXISTS idx_candidatos_exp ON candidatos(experimento_id)"
            )
            self.con.execute(
                "CREATE INDEX IF NOT EXISTS idx_candidatos_aprovados ON candidatos(experimento_id, aprovado)"
            )
            self.con.execute(
                "CREATE INDEX IF NOT EXISTS idx_geracoes_exp ON geracoes(experimento_id)"
            )

    # ------------------------------------------------------------------
    # Transacao segura
    # ------------------------------------------------------------------
    def executar(self, sql: str, params: tuple[Any, ...] = (), *, retry: int = 5) -> sqlite3.Cursor:
        """Executa SQL dentro de transacao imediata com retry em lock."""
        tentativa = 0
        ultimo: Optional[BaseException] = None
        while tentativa < retry:
            try:
                with self._lock:
                    self.con.execute("BEGIN IMMEDIATE")
                    cur = self.con.execute(sql, params)
                    self.con.execute("COMMIT")
                    return cur
            except sqlite3.OperationalError as exc:  # pragma: no cover
                ultimo = exc
                try:
                    self.con.execute("ROLLBACK")
                except Exception:  # noqa: BLE001
                    pass
                tentativa += 1
                if tentativa < retry:
                    time.sleep(0.05 * tentativa)
        raise ultimo  # type: ignore[misc]

    # ------------------------------------------------------------------
    # Experimentos
    # ------------------------------------------------------------------
    def iniciar_experimento(
        self,
        nome: str,
        ativo: str,
        *,
        setor: Optional[str] = None,
        ano_ini: Optional[int] = None,
        ano_fim: Optional[int] = None,
        dataset_hash: Optional[str] = None,
    ) -> str:
        exp_id = _novo_id()
        agora = datetime.now().isoformat()
        self.executar(
            "INSERT OR IGNORE INTO experimentos "
            "(id, nome, ativo, setor, ano_ini, ano_fim, dataset_hash, status, criado_em, atualizado_em) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, 'executando', ?, ?)",
            (exp_id, nome, ativo, setor, ano_ini, ano_fim, dataset_hash, agora, agora),
        )
        return exp_id

    def fechar_experimento(self, exp_id: str, status: str = "concluido") -> None:
        agora = datetime.now().isoformat()
        self.executar(
            "UPDATE experimentos SET status=?, atualizado_em=? WHERE id=?",
            (status, agora, exp_id),
        )

    def listar_experimentos(self) -> list[dict[str, Any]]:
        cur = self.executar(
            "SELECT * FROM experimentos ORDER BY criado_em DESC"
        )
        return [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    # Geracoes
    # ------------------------------------------------------------------
    def salvar_geracao(
        self, exp_id: str, numero: int, pop_size: int
    ) -> str:
        gid = _novo_id()
        agora = datetime.now().isoformat()
        self.executar(
            "INSERT OR IGNORE INTO geracoes (id, experimento_id, numero, pop_size, criado_em) "
            "VALUES (?, ?, ?, ?, ?)",
            (gid, exp_id, numero, pop_size, agora),
        )
        # Retorna o id (gerado ou existente)
        cur = self.executar(
            "SELECT id FROM geracoes WHERE experimento_id=? AND numero=?", (exp_id, numero)
        )
        row = cur.fetchone()
        return row["id"] if row else gid

    def listar_geracoes(self, exp_id: str) -> list[dict[str, Any]]:
        cur = self.executar(
            "SELECT * FROM geracoes WHERE experimento_id=? ORDER BY numero",
            (exp_id,),
        )
        return [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    # Candidatos
    # ------------------------------------------------------------------
    def salvar_candidato(
        self,
        exp_id: str,
        geracao_id: Optional[str],
        genoma: Any,
        metricas: dict[str, Any],
        *,
        fitness: Optional[float] = None,
        objetivos: Optional[list[float]] = None,
        aprovado: bool = False,
        motivos_rejeicao: Optional[str] = None,
    ) -> str:
        cid = _novo_id()
        agora = datetime.now().isoformat()
        genoma_json = _serializar(genoma)
        chave_genoma = _chave_genoma(genoma)
        n_ops = float(metricas.get("n_operacoes", 0.0))
        self.executar(
            "INSERT OR IGNORE INTO candidatos "
            "(id, geracao_id, experimento_id, chave_genoma, genoma_json, metricas_json, fitness, "
            "objetivos_json, n_operacoes, retorno_liq, sharpe, mdd, estabilidade, custos_pct, "
            "aprovado, motivos_rejeicao, created_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                cid,
                geracao_id,
                exp_id,
                chave_genoma,
                genoma_json,
                _serializar(metricas),
                fitness,
                _serializar(objetivos),
                n_ops,
                float(metricas.get("retorno_liq", 0.0)),
                float(metricas.get("sharpe", 0.0)),
                float(metricas.get("mdd", 0.0)),
                float(metricas.get("estabilidade", 0.0)),
                float(metricas.get("custos_pct", 0.0)),
                1 if aprovado else 0,
                motivos_rejeicao,
                agora,
            ),
        )
        cur = self.executar(
            "SELECT id FROM candidatos WHERE experimento_id=? AND chave_genoma=?",
            (exp_id, chave_genoma),
        )
        row = cur.fetchone()
        return row["id"] if row else cid

    def salvar_homologacao(
        self, candidato_id: str, resultado: Any
    ) -> None:
        hid = _novo_id()
        agora = datetime.now().isoformat()
        self.executar(
            "INSERT INTO homologacoes (id, candidato_id, aprovado, dsr, pbo, p_valor_corrigido, gate_falhou, criado_em) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (
                hid,
                candidato_id,
                1 if resultado.aprovada else 0,
                resultado.dsr,
                resultado.pbo,
                resultado.p_valor_corrigido,
                ";".join(resultado.motivos) if not resultado.aprovada else "",
                agora,
            ),
        )

    def listar_candidatos(
        self,
        exp_id: str,
        *,
        aprovado: Optional[bool] = None,
        geracao: Optional[int] = None,
    ) -> list[dict[str, Any]]:
        sql = "SELECT * FROM candidatos WHERE experimento_id=?"
        params: list[Any] = [exp_id]
        if aprovado is not None:
            sql += " AND aprovado=?"
            params.append(1 if aprovado else 0)
        if geracao is not None:
            sql += " AND geracao_id IN (SELECT id FROM geracoes WHERE experimento_id=? AND numero=?)"
            params += [exp_id, geracao]
        sql += " ORDER BY retorno_liq DESC"
        cur = self.executar(sql, tuple(params))
        return [dict(r) for r in cur.fetchall()]

    def listar_aprovados(self, exp_id: str) -> list[dict[str, Any]]:
        return self.listar_candidatos(exp_id, aprovado=True)

    # ------------------------------------------------------------------
    # Resultados finais / ranking
    # ------------------------------------------------------------------
    def salvar_resultado_final(
        self,
        exp_id: str,
        ativo: str,
        melhor_genoma: Any,
        metricas: dict[str, Any],
    ) -> str:
        rid = _novo_id()
        agora = datetime.now().isoformat()
        self.executar(
            "INSERT INTO resultados_finais "
            "(id, experimento_id, ativo, melhor_genoma_json, metricas_json, criado_em) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (rid, exp_id, ativo, _serializar(melhor_genoma), _serializar(metricas), agora),
        )
        return rid

    def ranking_candidatos(self, exp_id: str, limit: int = 10) -> list[dict[str, Any]]:
        cur = self.executar(
            "SELECT * FROM candidatos WHERE experimento_id=? ORDER BY retorno_liq DESC LIMIT ?",
            (exp_id, limit),
        )
        return [dict(r) for r in cur.fetchall()]

    # ------------------------------------------------------------------
    # Checkpoints atomicos (orquestrador)
    # ------------------------------------------------------------------
    def checkpoint(self, exp_id: str, etapa: str, dados: dict[str, Any]) -> None:
        """Salva um ponto de retomada atomico (tabela interna checkpoints)."""
        with self._lock:
            self.con.execute("BEGIN IMMEDIATE")
            self.con.execute(
                """
                CREATE TABLE IF NOT EXISTS checkpoints (
                    id TEXT PRIMARY KEY,
                    experimento_id TEXT NOT NULL,
                    etapa TEXT NOT NULL,
                    dados_json TEXT NOT NULL,
                    criado_em TEXT NOT NULL,
                    UNIQUE(experimento_id, etapa)
                )
                """
            )
            cid = _novo_id()
            agora = datetime.now().isoformat()
            self.con.execute(
                "INSERT OR REPLACE INTO checkpoints "
                "(id, experimento_id, etapa, dados_json, criado_em) VALUES (?, ?, ?, ?, ?)",
                (cid, exp_id, etapa, _serializar(dados), agora),
            )
            self.con.execute("COMMIT")

    def carregar_checkpoint(self, exp_id: str, etapa: str) -> Optional[dict[str, Any]]:
        cur = self.executar(
            "SELECT dados_json FROM checkpoints WHERE experimento_id=? AND etapa=?",
            (exp_id, etapa),
        )
        row = cur.fetchone()
        return json.loads(row["dados_json"]) if row else None

    def fechar(self) -> None:
        with self._lock:
            self.con.close()


def _serializar(obj: Any) -> str:
    if obj is None:
        return "null"
    try:
        return json.dumps(obj, default=str)
    except (TypeError, ValueError):
        return str(obj)


def _chave_genoma(genoma: Any) -> str:
    if hasattr(genoma, "chave"):
        return "|".join(map(str, genoma.chave()))
    if isinstance(genoma, dict):
        return json.dumps(genoma, sort_keys=True, default=str)
    return str(genoma)


__all__ = ["LaboratorioDB", "_novo_id"]
