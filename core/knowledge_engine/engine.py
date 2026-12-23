"""Knowledge Engine (P9).

Base de conhecimento de estratégias com registro, versionamento e
rastreabilidade completa. Seguindo o princípio point-in-time: todo dado
tem data de referência, divulgação, disponibilização, coleta, versão
e origem. Nenhuma estratégia é promovida sem validação estatística.
"""

from __future__ import annotations

import functools
import hashlib
import json
import threading
from dataclasses import dataclass
from datetime import date, datetime
from typing import Any

from core.knowledge_engine.models import (
    KnowledgeEntry,
    Strategy,
    StrategyRecord,
    StrategyVersion,
)
from core.knowledge_engine.persistence import (
    KnowledgeEntryPersisted,
    KnowledgeRecordPersisted,
    StrategyPersisted,
    StrategyVersionPersisted,
    init_db,
    list_records,
    persist_record,
)


@dataclass
class RegistroResultado:
    """Resultado de um registro de estratégia."""

    sucesso: bool
    strategy_id: str
    versao: int
    mensagem: str


def _com_lock(metodo: Any) -> Any:
    """Executa o metodo sob lock (concorrencia segura)."""

    @functools.wraps(metodo)
    def wrapper(self: Any, *args: Any, **kwargs: Any) -> Any:
        with self._lock:
            return metodo(self, *args, **kwargs)

    return wrapper


class KnowledgeEngine:
    """Gerencia o registro, versionamento e consulta de estratégias.

    Mantém uma base de conhecimento imutável: versões nunca são
    sobrescritas, apenas adicionadas. Cada registro tem rastreabilidade
    completa (origem, versão, data, parâmetros, métricas).
    """

    def __init__(self, db_url: str | None = None) -> None:
        """Inicializa o engine com base de conhecimento vazia.

        Quando ``db_url`` e informado, usa persistência SQLAlchemy
        (PostgreSQL/SQLite) e carrega estrategias ja registradas.
        Quando omitido, opera apenas em memoria (compatível com testes).
        """
        self._estrategias: dict[str, StrategyRecord] = {}
        self._contador_ids: dict[str, int] = {}
        self._por_identidade: dict[tuple[Any, ...], str] = {}
        self._versao_por_hash: dict[tuple[str, str], str] = {}
        self._lock = threading.RLock()
        self._db_url = db_url
        self._session_factory = None
        if db_url is not None:
            db = init_db(db_url)
            self._session_factory = db["session_factory"]
            self._carregar_do_banco()

    def _carregar_do_banco(self) -> None:
        """Carrega estrategias ja registradas do banco de persistencia."""
        if self._session_factory is None:
            return

        with self._session_factory() as session:
            records = list_records(session)
            for rec in records:
                estrategia = rec.strategy
                versoes: list[StrategyVersion] = []
                for v in rec.versoes:
                    versoes.append(
                        StrategyVersion(
                            id=v.id,
                            strategy_id=v.strategy_id,
                            versao=v.versao,
                            parametros=v.parametros,
                            regras=v.regras,
                            metricas=v.metricas,
                            data_criacao=datetime.fromisoformat(v.data_criacao_iso).date() if v.data_criacao_iso else date.min,
                            origem=v.origem,
                            observacoes=v.observacoes,
                            dados_referencia=v.dados_referencia,
                        )
                    )
                conhecimento = []
                for e in rec.conhecimento:
                    conhecimento.append(
                        KnowledgeEntry(
                            id=e.id,
                            strategy_id=e.strategy_id,
                            versao_id=e.versao_id,
                            tipo=e.tipo,
                    descricao=e.descricao,
                    data_registro=datetime.fromisoformat(e.data_registro_iso) if e.data_registro_iso else datetime.min,
                    origem_dados=e.origem_dados,
                    periodo_inicio=datetime.fromisoformat(e.periodo_inicio_iso).date() if e.periodo_inicio_iso else None,
                    periodo_fim=datetime.fromisoformat(e.periodo_fim_iso).date() if e.periodo_fim_iso else None,
                    observacoes=e.observacoes,
                    tags=e.tags or [],
                        )
                    )
                strategy = Strategy(
                    id=estrategia.strategy_id,
                    nome=estrategia.nome,
                    descricao=estrategia.descricao,
                    tipo=estrategia.tipo,
                    ativo=estrategia.ativo,
                    setor=estrategia.setor,
                    criado_em=datetime.fromisoformat(estrategia.criacao_iso) if estrategia.criacao_iso else datetime.now(),
                    atualizado_em=datetime.fromisoformat(estrategia.atualizado_em_iso) if estrategia.atualizado_em_iso else datetime.now(),
                    versao_atual=estrategia.versao_atual,
                    ativa=estrategia.ativa,
                    estado_homologacao=estrategia.estado_homologacao,
                    criterios_desativacao=[],
                    desativada_em=None,
                    historico_alteracoes=[],
                )
                record = StrategyRecord(strategy=strategy, versoes=versoes, conhecimento=conhecimento)
                self._estrategias[estrategia.strategy_id] = record
                self._por_identidade[(estrategia.nome, estrategia.tipo, estrategia.ativo, estrategia.setor)] = estrategia.strategy_id
                self._contador_ids["STRAT"] = max(self._contador_ids.get("STRAT", 0), int(estrategia.strategy_id.split("_")[-1]) if "_" in estrategia.strategy_id else 0)
                for v in versoes:  # type: ignore[assignment]
                    self._contador_ids[f"VER{v.strategy_id[-4:]}"] = max(self._contador_ids.get(f"VER{v.strategy_id[-4:]}", 0), int(v.id.split("_")[-1]) if "_" in v.id else 0)
                    h = self._hash_conteudo(v.parametros, v.metricas, v.origem, v.regras)
                    self._versao_por_hash[(v.strategy_id, h)] = v.id

    def _persist(self) -> None:
        """Persist todo o estado em memoria para o banco de dados."""
        if self._session_factory is None:
            return

        for record in self._estrategias.values():
            s = record.strategy
            versoes_persisted = []
            for v in record.versoes:
                versoes_persisted.append(
                    StrategyVersionPersisted(
                        id=v.id,
                        strategy_id=v.strategy_id,
                        versao=v.versao,
                        parametros=v.parametros,
                        regras=v.regras,
                        metricas=v.metricas,
                        data_criacao_iso=v.data_criacao.isoformat() if hasattr(v.data_criacao, 'isoformat') else str(v.data_criacao),
                        origem=v.origem,
                        observacoes=v.observacoes,
                        dados_referencia=v.dados_referencia,
                        tags=[],
                    )
                )
            conhecimento_persisted = []
            for e in record.conhecimento:
                conhecimento_persisted.append(
                    KnowledgeEntryPersisted(
                        id=e.id,
                        strategy_id=e.strategy_id,
                        versao_id=e.versao_id,
                        tipo=e.tipo,
                        descricao=e.descricao,
                        data_registro_iso=e.data_registro.isoformat() if hasattr(e.data_registro, 'isoformat') else str(e.data_registro),
                        origem_dados=e.origem_dados,
                        periodo_inicio_iso=e.periodo_inicio.isoformat() if e.periodo_inicio and hasattr(e.periodo_inicio, 'isoformat') else None,
                        periodo_fim_iso=e.periodo_fim.isoformat() if e.periodo_fim and hasattr(e.periodo_fim, 'isoformat') else None,
                        observacoes=e.observacoes,
                        tags=e.tags or [],
                    )
                )
            rec = KnowledgeRecordPersisted(
                strategy=StrategyPersisted(
                    strategy_id=s.id,
                    nome=s.nome,
                    descricao=s.descricao,
                    tipo=s.tipo,
                    ativo=s.ativo,
                    setor=s.setor,
                    criacao_iso=s.criado_em.isoformat() if s.criado_em else "",
                    atualizado_em_iso=s.atualizado_em.isoformat() if s.atualizado_em else "",
                    versao_atual=s.versao_atual,
                    ativa=s.ativa,
                    estado_homologacao=s.estado_homologacao,
                ),
                versoes=versoes_persisted,
                conhecimento=conhecimento_persisted,
            )
            with self._session_factory() as session:
                persist_record(session, rec)
                session.commit()

    @staticmethod
    def _hash_conteudo(parametros: dict[str, Any], metricas: dict[str, Any], origem: str, regras: dict[str, Any]) -> str:
        """Hash deterministico do conteudo de uma versao (para idempotencia)."""
        payload = json.dumps(
            [parametros, metricas, origem, regras], sort_keys=True, default=str
        )
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def _novo_id(self, prefixo: str) -> str:
        """Gera um ID sequencial com prefixo."""
        n = self._contador_ids.get(prefixo, 0) + 1
        self._contador_ids[prefixo] = n
        return f"{prefixo}_{n:04d}"

    @_com_lock
    def registrar_estrategia(
        self,
        nome: str,
        descricao: str,
        tipo: str,
        ativo: str | None = None,
        setor: str | None = None,
    ) -> RegistroResultado:
        """Registra uma nova estratégia na base de conhecimento.

        Idempotente: se já existe estratégia com mesma (nome, tipo, ativo, setor),
        retorna a existente sem duplicar.
        """
        identidade = (nome, tipo, ativo, setor)
        existente = self._por_identidade.get(identidade)
        if existente is not None:
            return RegistroResultado(
                sucesso=True,
                strategy_id=existente,
                versao=self._estrategias[existente].strategy.versao_atual,
                mensagem=f"Estratégia '{nome}' ja existia (ID {existente}); sem duplicacao.",
            )
        strategy_id = self._novo_id("STRAT")
        strategy = Strategy(
            id=strategy_id,
            nome=nome,
            descricao=descricao,
            tipo=tipo,
            ativo=ativo,
            setor=setor,
        )
        record = StrategyRecord(strategy=strategy)
        self._estrategias[strategy_id] = record
        self._por_identidade[identidade] = strategy_id
        strategy.historico_alteracoes.append(
            {
                "acao": "registro_estrategia",
                "em": datetime.now().isoformat(),
                "strategy_id": strategy_id,
                "nome": nome,
                "tipo": tipo,
                "ativo": ativo,
            }
        )
        self._persist()
        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=0,
            mensagem=f"Estratégia '{nome}' registrada com ID {strategy_id}",
        )

    @_com_lock
    def registrar_versao(
        self,
        strategy_id: str,
        parametros: dict[str, Any],
        regras: dict[str, Any],
        metricas: dict[str, float],
        data_criacao: date,
        origem: str,
        observacoes: str = "",
        dados_referencia: dict[str, Any] | None = None,
    ) -> RegistroResultado:
        """Registra uma nova versão de uma estratégia.

        Versões são imutáveis: sempre adiciona uma nova versão,
        nunca sobrescreve a existente.
        """
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )

        # Idempotencia: versao identica (parametros/metricas/origem/regras) nao duplica
        h = self._hash_conteudo(parametros, metricas, origem, regras)
        versao_existente_hash = self._versao_por_hash.get((strategy_id, h))
        if versao_existente_hash is not None:
            return RegistroResultado(
                sucesso=True,
                strategy_id=strategy_id,
                versao=self._estrategias[strategy_id].strategy.versao_atual,
                mensagem="Versão idêntica já registrada; sem duplicação.",
            )

        record = self._estrategias[strategy_id]
        versao = record.strategy.versao_atual + 1
        version_id = self._novo_id(f"VER{strategy_id[-4:]}")

        versao_obj = StrategyVersion(
            id=version_id,
            strategy_id=strategy_id,
            versao=versao,
            parametros=dict(parametros),
            regras=dict(regras),
            metricas=dict(metricas),
            data_criacao=data_criacao,
            origem=origem,
            observacoes=observacoes,
            dados_referencia=dict(dados_referencia) if dados_referencia else None,
        )

        record.versoes.append(versao_obj)
        record.strategy.versao_atual = versao
        record.strategy.atualizado_em = datetime.now()
        self._versao_por_hash[(strategy_id, h)] = version_id
        record.strategy.historico_alteracoes.append(
            {
                "acao": "registro_versao",
                "em": datetime.now().isoformat(),
                "versao_id": version_id,
                "versao": versao,
                "origem": origem,
            }
        )
        self._persist()

        # Registra entrada de conhecimento para a nova versão
        self._adicionar_conhecimento(
            strategy_id=strategy_id,
            versao_id=version_id,
            tipo="descoberta",
            descricao=f"Versão {versao} registrada com origem={origem}",
            origem_dados=origem,
        )

        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=versao,
            mensagem=f"Versão {versao} registrada para estratégia {strategy_id}",
        )

    @_com_lock
    @_com_lock
    @_com_lock
    @_com_lock
    def _adicionar_conhecimento(
        self,
        strategy_id: str,
        versao_id: str,
        tipo: str,
        descricao: str,
        origem_dados: str = "",
        periodo_inicio: date | None = None,
        periodo_fim: date | None = None,
        observacoes: str = "",
        tags: list[str] | None = None,
    ) -> KnowledgeEntry:
        """Adiciona uma entrada na base de conhecimento."""
        entry_id = self._novo_id("KNOW")
        entry = KnowledgeEntry(
            id=entry_id,
            strategy_id=strategy_id,
            versao_id=versao_id,
            tipo=tipo,
            descricao=descricao,
            data_registro=datetime.now(),
            origem_dados=origem_dados,
            periodo_inicio=periodo_inicio,
            periodo_fim=periodo_fim,
            observacoes=observacoes,
            tags=tags or [],
        )
        record = self._estrategias[strategy_id]
        record.conhecimento.append(entry)
        return entry
    @_com_lock
    def registrar_validacao(
        self,
        strategy_id: str,
        versao_id: str,
        metricas_validacao: dict[str, float],
        origem_dados: str = "",
        periodo_inicio: date | None = None,
        periodo_fim: date | None = None,
        observacoes: str = "",
    ) -> RegistroResultado:
        """Registra um resultado de validação estatística para uma versão."""
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )

        # Atualiza métricas da versão se existir
        record = self._estrategias[strategy_id]
        for v in record.versoes:
            if v.id == versao_id:
                v.metricas.update(metricas_validacao)
                break

        self._adicionar_conhecimento(
            strategy_id=strategy_id,
            versao_id=versao_id,
            tipo="validacao",
            descricao=f"Validação estatística registrada: {metricas_validacao}",
            origem_dados=origem_dados,
            periodo_inicio=periodo_inicio,
            periodo_fim=periodo_fim,
            observacoes=observacoes,
            tags=["validacao"],
        )
        record.strategy.historico_alteracoes.append(
            {
                "acao": "validacao",
                "em": datetime.now().isoformat(),
                "versao_id": versao_id,
                "metricas": metricas_validacao,
            }
        )
        self._persist()

        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=0,
            mensagem=f"Validação registrada para versão {versao_id}",
        )

    @_com_lock
    def registrar_rejeicao(
        self,
        strategy_id: str,
        versao_id: str,
        motivo: str,
        observacoes: str = "",
    ) -> RegistroResultado:
        """Registra a rejeição de uma versão da estratégia."""
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )

        self._adicionar_conhecimento(
            strategy_id=strategy_id,
            versao_id=versao_id,
            tipo="rejeicao",
            descricao=f"Versão rejeitada: {motivo}",
            origem_dados="knowledge_engine",
            observacoes=observacoes,
            tags=["rejeitada"],
        )
        record = self._estrategias[strategy_id]
        record.strategy.historico_alteracoes.append(
            {
                "acao": "rejeicao",
                "em": datetime.now().isoformat(),
                "versao_id": versao_id,
                "motivo": motivo,
            }
        )
        self._persist()

        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=0,
            mensagem=f"Rejeição registrada para versão {versao_id}",
        )

    @_com_lock
    def promover_estrategia(
        self,
        strategy_id: str,
        versao_id: str,
        observacoes: str = "",
        aprovador: str | None = None,
        evidencias: dict[str, Any] | None = None,
    ) -> RegistroResultado:
        """Promove uma versão da estratégia como a ativa recomendada (champion).

        Define a estratégia como ativa, atualiza ``versao_atual`` para a
        versão promovida e registra a decisão com evidências e aprovador
        para trilha de auditoria (P16).
        """
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )

        record = self._estrategias[strategy_id]
        versao_obj: StrategyVersion | None = None
        for v in record.versoes:
            if v.id == versao_id:
                versao_obj = v
                break
        if versao_obj is None:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Versão {versao_id} não encontrada na estratégia {strategy_id}",
            )

        # Atualiza a estratégia: versão ativa recomendada (champion)
        record.strategy.ativa = True
        record.strategy.versao_atual = versao_obj.versao
        record.strategy.atualizado_em = datetime.now()
        record.strategy.historico_alteracoes.append(
            {
                "acao": "promocao",
                "em": datetime.now().isoformat(),
                "versao_id": versao_id,
                "versao": versao_obj.versao,
                "observacoes": observacoes,
                "aprovador": aprovador,
                "evidencias": evidencias or {},
            }
        )

        self._adicionar_conhecimento(
            strategy_id=strategy_id,
            versao_id=versao_id,
            tipo="promocao",
            descricao=f"Versão {versao_obj.versao} promovida como ativa (champion)",
            origem_dados="knowledge_engine",
            observacoes=observacoes,
            tags=["promovida"],
        )
        self._persist()

        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=versao_obj.versao,
            mensagem=f"Versão {versao_obj.versao} promovida como ativa para estratégia {strategy_id}",
        )

    @_com_lock
    def listar_estrategias(self, ativa_apenas: bool = False) -> list[StrategyRecord]:
        """Lista todas as estratégias registradas."""
        if ativa_apenas:
            return [r for r in self._estrategias.values() if r.strategy.ativa]
        return list(self._estrategias.values())

    @_com_lock
    def buscar_estrategia(self, strategy_id: str) -> StrategyRecord | None:
        """Busca uma estratégia por ID."""
        return self._estrategias.get(strategy_id)

    @_com_lock
    def buscar_versao(self, strategy_id: str, versao: int) -> StrategyVersion | None:
        """Busca uma versão específica de uma estratégia."""
        record = self._estrategias.get(strategy_id)
        if record is None:
            return None
        for v in record.versoes:
            if v.versao == versao:
                return v
        return None

    @_com_lock
    def versao_recomendada(self, strategy_id: str) -> StrategyVersion | None:
        """Retorna a versão mais recente promovida (champion) da estratégia.

        Retorna ``None`` quando não há versão promovida — não recai sobre a
        versão mais recente não validada, evitando promover automaticamente
        estratégias sem homologação.
        """
        record = self._estrategias.get(strategy_id)
        if record is None:
            return None
        promovidas = [e for e in record.conhecimento if e.tipo == "promocao"]
        if not promovidas:
            return None
        # Pega a última promoção por data de registro
        ultima_promocao = max(promovidas, key=lambda e: e.data_registro)
        for v in record.versoes:
            if v.id == ultima_promocao.versao_id:
                return v
        return None

    @_com_lock
    def filtrar_por_tipo(self, tipo: str) -> list[StrategyRecord]:
        """Filtra estratégias por tipo (ex: 'sma_crossover')."""
        return [r for r in self._estrategias.values() if r.strategy.tipo == tipo]

    @_com_lock
    def filtrar_por_ativo(self, ativo: str) -> list[StrategyRecord]:
        """Filtra estratégias por ativo."""
        return [r for r in self._estrategias.values() if r.strategy.ativo == ativo]

    @_com_lock
    def definir_homologacao(
        self,
        strategy_id: str,
        estado: str,
        evidencias: dict[str, Any] | None = None,
    ) -> RegistroResultado:
        """Define o estado de homologação de uma estratégia.

        Estados aceitos: PENDENTE, VALIDADO, HOMOLOGADO, DESATIVADA.
        Não promove para HOMOLOGADO sem evidências de validação (ex.: métricas
        out-of-sample). Registra alteração em historico_alteracoes.
        """
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )
        if estado not in ("PENDENTE", "VALIDADO", "HOMOLOGADO", "DESATIVADA"):
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estado de homologação inválido: {estado}",
            )
        record = self._estrategias[strategy_id]
        if estado == "HOMOLOGADO" and not evidencias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem="HOMOLOGADO exige evidências de validação (evidencias)",
            )
        record.strategy.estado_homologacao = estado
        record.strategy.atualizado_em = datetime.now()
        record.strategy.historico_alteracoes.append(
            {
                "acao": f"homologacao_{estado}",
                "em": datetime.now().isoformat(),
                "evidencias": evidencias or {},
            }
        )
        self._persist()
        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=0,
            mensagem=f"Homologação definida: {estado}",
        )

    @_com_lock
    def desativar_estrategia(
        self,
        strategy_id: str,
        motivos: list[str],
    ) -> RegistroResultado:
        """Desativa uma estratégia por critérios de desativação.

        Define estado_homologacao=DESATIVADA, ativa=False e registra motivos
        em criterios_desativacao e historico_alteracoes.
        """
        if strategy_id not in self._estrategias:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem=f"Estratégia {strategy_id} não encontrada",
            )
        if not motivos:
            return RegistroResultado(
                sucesso=False,
                strategy_id=strategy_id,
                versao=0,
                mensagem="Desativação exige ao menos um motivo/critério",
            )
        record = self._estrategias[strategy_id]
        record.strategy.ativa = False
        record.strategy.estado_homologacao = "DESATIVADA"
        record.strategy.desativada_em = datetime.now()
        record.strategy.criterios_desativacao = list(motivos)
        record.strategy.historico_alteracoes.append(
            {
                "acao": "desativacao",
                "em": datetime.now().isoformat(),
                "motivos": list(motivos),
            }
        )
        self._persist()
        return RegistroResultado(
            sucesso=True,
            strategy_id=strategy_id,
            versao=0,
            mensagem=f"Estratégia desativada: {motivos}",
        )

    @_com_lock
    def resumo(self) -> dict[str, Any]:
        """Retorna um resumo da base de conhecimento."""
        total = len(self._estrategias)
        ativas = sum(1 for r in self._estrategias.values() if r.strategy.ativa)
        total_versoes = sum(len(r.versoes) for r in self._estrategias.values())
        total_conhecimento = sum(len(r.conhecimento) for r in self._estrategias.values())
        tipos: dict[str, int] = {}
        for r in self._estrategias.values():
            tipos[r.strategy.tipo] = tipos.get(r.strategy.tipo, 0) + 1
        return {
            "total_estrategias": total,
            "estrategias_ativas": ativas,
            "total_versoes": total_versoes,
            "total_entradas_conhecimento": total_conhecimento,
            "tipos": tipos,
        }


__all__ = [
    "KnowledgeEngine",
    "RegistroResultado",
]
