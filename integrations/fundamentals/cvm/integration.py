"""Integração CVM - dados fundamentais com ponto no tempo (point-in-time)."""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any


@dataclass
class DadoFundamental:
    """Dado fundamental de uma empresa em um período."""
    empresa: str
    dt_referencia: str
    receita_liquida: float
    lucro_liquido: float
    patrimonio_liquido: float
    ativo_total: float
    ebit: float
    roe: float = 0.0
    roa: float = 0.0
    margem_liquida: float = 0.0
    ebit_ativo: float = 0.0


@dataclass
class BancaCVM:
    """Banco de dados fundamentais CVM com consulta point-in-time."""
    base_dir: Path = field(default_factory=lambda: Path("storage/processed/cvm"))
    _cache: dict[str, Any] = field(default_factory=dict, init=False)

    def _carregar(self, tipo: str, ano: int) -> dict[str, Any]:
        """Carrega um arquivo de dados CVM (com cache)."""
        chave = f"{tipo}_{ano}"
        if chave not in self._cache:
            path = self.base_dir / f"{tipo.lower()}_{ano}.json"
            if path.exists():
                self._cache[chave] = json.load(open(path, encoding="utf-8"))
            else:
                self._cache[chave] = {}
        return self._cache[chave]

    def dados_empresa(self, empresa_alvo: str, tipo: str = "DFP") -> list[dict[str, Any]]:
        """Retorna todos os períodos disponíveis para uma empresa."""
        resultados = []
        for ano in range(2010, 2026):
            dados = self._carregar(tipo, ano)
            for emp, periods in dados.items():
                if empresa_alvo.upper() in emp.upper():
                    resultados.extend(periods)
        return resultados

    def dados_no_tempo(self, empresa_alvo: str, dt_ref: str, tipo: str = "DFP") -> dict[str, Any] | None:
        """Retorna o dado mais recente disponível até dt_ref (point-in-time)."""
        all_dados = self.dados_empresa(empresa_alvo, tipo)
        # Filtrar até dt_ref
        validos = [d for d in all_dados if d.get("dt_referencia", "") <= dt_ref]
        if not validos:
            return None
        # Retornar o mais recente
        validos.sort(key=lambda x: x.get("dt_referencia", ""))
        return validos[-1]

    def empresas_disponiveis(self, tipo: str = "DFP") -> list[str]:
        """Lista todas as empresas no banco."""
        empresas = set()
        for ano in range(2010, 2026):
            dados = self._carregar(tipo, ano)
            empresas.update(dados.keys())
        return sorted(empresas)

    def cobertura(self) -> dict[str, int]:
        """Retorna a cobertura por ano."""
        return {
            str(ano): len(self._carregar("DFP", ano))
            for ano in range(2010, 2026)
        }


def buscar_fundamental(
    banco: BancaCVM,
    empresa_alvo: str,
    dt_ref: str,
    tipo: str = "DFP",
) -> DadoFundamental | None:
    """Busca fundamental com ponto no tempo para uma empresa."""
    dado = banco.dados_no_tempo(empresa_alvo, dt_ref, tipo)
    if not dado:
        return None
    return DadoFundamental(
        empresa=dado.get("empresa", empresa_alvo),
        dt_referencia=dado.get("dt_referencia", ""),
        receita_liquida=dado.get("receita_liquida", 0),
        lucro_liquido=dado.get("lucro_liquido", 0),
        patrimonio_liquido=dado.get("patrimonio_liquido", 0),
        ativo_total=dado.get("ativo_total", 0),
        ebit=dado.get("ebit", 0),
        roe=dado.get("roe", 0),
        roa=dado.get("roa", 0),
        margem_liquida=dado.get("margem_liquida", 0),
        ebit_ativo=dado.get("ebit_ativo", 0),
    )