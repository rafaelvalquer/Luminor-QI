"""Importador B3 COTAHIST — layout oficial de 245 bytes (largura fixa).

Documentação oficial:
https://www.b3.com.br/data/files/C8/F3/08/B4/297BE410F816C9E492D828A8/SeriesHistoricas_Layout.pdf

Estrutura do registro (1-indexed, inclusive na posição final):
    TIPREG     1-2     (tipo de registro: 00=header, 01=detalhe, 99=trailer)
    DATPRE     3-10    (data do pregão AAAAMMDD)
    CODBDI     11-12   (código de mercado/bd)
    CODNEG     13-24   (código de negociação)
    TPMERC     25-27   (tipo de mercado, 3 chars)
    NOMRES     28-39   (nome do registro, 12 chars)
    ESPECI     40-49   (especificação, 10 chars)
    PRAZOT     50-52   (prazo, 3 chars)
    MODREF     53-56   (modalidade de referência, 4 chars)
    PREABE     57-69   (preço de abertura, 13 chars, 4 casas decimais implícitas)
    PREMAX     70-82   (preço máximo, 13 chars, 4 casas)
    PREMIN     83-95   (preço mínimo, 13 chars, 4 casas)
    PREMED     96-108  (preço médio, 13 chars, 4 casas)
    PREULT     109-121 (preço última, 13 chars, 4 casas)
    PREOFC     122-134 (preço oferta, 13 chars, 4 casas)
    PREOFV     135-147 (preço oferta valor, 13 chars, 4 casas)
    TOTNEG     148-152 (total negócios, 5 chars, inteiro)
    QUATOT     153-170 (quantidade total, 18 chars, inteiro)
    VOLTOT     171-188 (volume total, 18 chars, 4 casas)
    PREEXE     189-201 (preço execução, 13 chars, 4 casas)
    INDOPC     202     (indicador de processamento, 1 char)
    DATVEN     203-210 (data vencimento AAAAMMDD, 8 chars)
    FATCOT     211-217 (fator de cotação, 7 chars, 4 casas)
    PTOEXE     218-230 (prazo execução, 13 chars)
    CODISI     231-242 (ISIN, 12 chars)
    DISMES     243-245 (dígitos/mês, 3 chars)

Escalas decimais implícitas:
    PREABE/PREMAX/PREMIN/PREMED/PREULT/PREOFC/PREOFV/PREEXE: 4 casas (multiplicar/10000)
    VOLTOT: 4 casas
    FATCOT: 4 casas

O arquivo contém header (00), detalhes (01) e trailer (99) por arquivo/mês.
O trailer declara a quantidade total de registros detalhe.

NÃO executar download automático. O usuário fornece arquivos locais legítimos.
"""

from __future__ import annotations

import csv
import zipfile
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Iterable

from integrations.data_ingestion.manifest import (
    ManifestoImportacao,
    calcular_sha256,
    salvar_manifesto,
)

TAMANHO_REGISTRO = 245
TAMANHO_HEADER = 245
TAMANHO_TRAILER = 245

# Offsets 0-indexed (posição oficial - 1)
_FIELD_OFFSETS = {
    "tipreg": (0, 2),
    "datpre": (2, 10),
    "codbdi": (10, 12),
    "codneg": (12, 24),
    "tmperc": (24, 27),
    "nomres": (27, 39),
    "especi": (39, 49),
    "prazot": (49, 52),
    "modref": (52, 56),
    "preabe": (56, 69),
    "premax": (69, 82),
    "premin": (82, 95),
    "premed": (95, 108),
    "preult": (108, 121),
    "preofc": (121, 134),
    "preofv": (134, 147),
    "totneg": (147, 152),
    "quatot": (152, 170),
    "voltot": (170, 188),
    "preex": (188, 201),
    "indopc": (201, 202),
    "datven": (202, 210),
    "faccot": (210, 217),
    "ptoexe": (217, 230),
    "codisi": (230, 242),
    "dismes": (242, 245),
}


@dataclass
class CotahistRecord:
    """Registro individual do COTAHIST (tipo 01)."""

    data_pregao: date
    codbdi: str
    codneg: str
    tmperc: str
    nomres: str
    especi: str
    prazot: str
    modref: str
    preabe: Decimal | None
    premax: Decimal | None
    premim: Decimal | None
    premed: Decimal | None
    preult: Decimal | None
    preofc: Decimal | None
    preofv: Decimal | None
    totneg: int
    quatot: int
    voltot: Decimal | None
    preex: Decimal | None
    indopc: str
    datven: date | None
    faccot: int | None
    ptoexe: str
    codisi: str
    dismes: str
    data_coleta: date = field(default_factory=date.today)


@dataclass
class ResultadoParse:
    """Resultado do parse: registros válidos, quarentena e erros."""

    registros: list[CotahistRecord] = field(default_factory=list)
    quarentena: list[dict[str, Any]] = field(default_factory=list)
    erros: list[str] = field(default_factory=list)
    total_declarado: int | None = None
    total_processado: int = 0
    total_quarentena: int = 0


def _campo(linha: str, chave: str) -> str:
    inicio, fim = _FIELD_OFFSETS[chave]
    if len(linha) < fim:
        return ""
    return linha[inicio:fim]


def _parse_decimais_implicitos(value: str, casas: int = 2) -> Decimal | None:
    """Parse string para Decimal aplicando escala implícita (casas decimais).

    Conforme o layout oficial da B3 (SeriesHistoricas_Layout.pdf):
    - Preços (PREABE/PREMAX/PREMIN/PREMED/PREULT/PREOFC/PREOFV/PREEXE) e
      VOLTOT são `(11)V99` / `(16)V99` → 2 casas decimais implícitas.
      Ex.: 0000000003525 → 35,25 (multiplicado por 1/100, NÃO /10000).
    - VOLTOT é `(16)V99` com 2 casas implícitas.
    """
    value = (value or "").strip()
    if not value:
        return None
    # Remove espaços e pontos que podem indicar separador; o layout é numérico fixo.
    value = value.replace(" ", "")
    if not value:
        return None
    try:
        # O layout tem casas decimais implícitas: o valor inteiro representa
        # o número real multiplicado por 10**casas. Para preços e volume,
        # casas = 2 (conforme especificação oficial).
        return Decimal(value) / (Decimal(10) ** casas)
    except InvalidOperation:
        return None


def _parse_int_faccot(value: str) -> int | None:
    """Parse FATCOT como inteiro (`N(07)`, sem casas implícitas).

    '1' = cotação unitária; '1000' = cotação por lote de mil ações.
    """
    value = (value or "").strip()
    if not value:
        return None
    value = value.replace(" ", "")
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_int_fixo(value: str) -> int | None:
    """Parse string numérica fixa (sem decimais) para inteiro."""
    value = (value or "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None


def _parse_date_fixo(value: str) -> date | None:
    """Parse data AAAAMMDD (8 dígitos) para date."""
    value = (value or "").strip()
    if len(value) != 8 or not value.isdigit():
        return None
    try:
        return date(int(value[0:4]), int(value[4:6]), int(value[6:8]))
    except ValueError:
        return None


def _parse_registro(linha: str) -> CotahistRecord | None:
    """Parse uma linha (registro de 245 bytes) em CotahistRecord."""
    if len(linha) != TAMANHO_REGISTRO:
        return None
    tipreg = _campo(linha, "tipreg").strip()
    if tipreg != "01":
        return None

    datpre = _campo(linha, "datpre")
    data_pregao = _parse_date_fixo(datpre)
    if data_pregao is None:
        return None

    return CotahistRecord(
        data_pregao=data_pregao,
        codbdi=_campo(linha, "codbdi").strip(),
        codneg=_campo(linha, "codneg").strip(),
        tmperc=_campo(linha, "tmperc").strip(),
        nomres=_campo(linha, "nomres").strip(),
        especi=_campo(linha, "especi").strip(),
        prazot=_campo(linha, "prazot").strip(),
        modref=_campo(linha, "modref").strip(),
        preabe=_parse_decimais_implicitos(_campo(linha, "preabe")),
        premax=_parse_decimais_implicitos(_campo(linha, "premax")),
        premim=_parse_decimais_implicitos(_campo(linha, "premin")),
        premed=_parse_decimais_implicitos(_campo(linha, "premed")),
        preult=_parse_decimais_implicitos(_campo(linha, "preult")),
        preofc=_parse_decimais_implicitos(_campo(linha, "preofc")),
        preofv=_parse_decimais_implicitos(_campo(linha, "preofv")),
        totneg=_parse_int_fixo(_campo(linha, "totneg")) or 0,
        quatot=_parse_int_fixo(_campo(linha, "quatot")) or 0,
        voltot=_parse_decimais_implicitos(_campo(linha, "voltot")),
        preex=_parse_decimais_implicitos(_campo(linha, "preex")),
        indopc=_campo(linha, "indopc").strip(),
        datven=_parse_date_fixo(_campo(linha, "datven")),
        faccot=_parse_int_faccot(_campo(linha, "faccot")),
        ptoexe=_campo(linha, "ptoexe").strip(),
        codisi=_campo(linha, "codisi").strip(),
        dismes=_campo(linha, "dismes").strip(),
    )


# Offset do trailer TOTAL DE REGISTROS (posições 32–42 1-based → offset 31:42)
_TRAILER_TOTAL_OFFSET = (31, 42)


def _parse_trailer(linha: str) -> int | None:
    """Parse trailer (tipo 99) e retorna a contagem total declarada.

    O campo TOTAL DE REGISTROS oficial está nas posições 32–42 (N(11)),
    0-based offset 31:42. A convenção mudou ao longo das décadas:
    - Arquivos antigos (ex.: A2010): contam header + trailer junto com as
      cotações → total = cotações + 2.
    - Arquivos atuais (ex.: A2025/2026): contam apenas as cotações.
    Aceita-se as duas convenções; o chamador valida contra o número real.
    """
    if len(linha) != TAMANHO_REGISTRO:
        return None
    tipreg = _campo(linha, "tipreg").strip()
    if tipreg != "99":
        return None
    # Lê o total declarado da região oficial (offset 31:42), não de totneg/quatot.
    valor = linha[_TRAILER_TOTAL_OFFSET[0] : _TRAILER_TOTAL_OFFSET[1]]
    total = _parse_int_fixo(valor)
    if total is None:
        # Fallback: tenta totneg para arquivos antigos/corrompidos
        total = _parse_int_fixo(_campo(linha, "totneg"))
    return total


def contagem_compativeis(total_declarado: int, n_validos: int, n_quarentena: int) -> bool:
    """Verifica se a contagem do trailer é compatível com os registros processados.

    Aceita as duas convenções históricas: total == cotações válidas+quarentena
    (arquivos atuais) OU total == cotações+quarentena+2 (header+trailer,
    arquivos antigos).
    """
    n_cotacoes_validas = n_validos + n_quarentena
    return total_declarado == n_cotacoes_validas or total_declarado == n_cotacoes_validas + 2


def validar_ohlc_issues(r: CotahistRecord) -> list[str]:
    """Valida consistência OHLC de um registro."""
    problemas: list[str] = []
    if r.premax is not None and r.premim is not None and r.premax < r.premim:
        problemas.append("PREMAX < PREMIN")
    return problemas


def parse_cotahist_texto(  # noqa: C901
    conteudo: str,
    validar_ohlc: bool = True,
) -> ResultadoParse:
    """Parseia conteúdo COTAHIST (TXT) em registros com quarentena e erros."""
    resultado = ResultadoParse()
    for linha in conteudo.splitlines():
        linha = linha.rstrip("\n")
        if not linha:
            continue
        # Linha curta pode ser trailer truncado ou linha vazia; tenta identificar.
        if len(linha) != TAMANHO_REGISTRO:
            resultado.erros.append(
                f"Registro com {len(linha)} bytes (esperado {TAMANHO_REGISTRO}): {linha[:40]!r}"
            )
            continue
        tipreg = _campo(linha, "tipreg").strip()
        if tipreg == "00":
            # Header: ignore para registros
            continue
        if tipreg == "99":
            total = _parse_trailer(linha)
            if total is not None:
                resultado.total_declarado = total
            continue
        if tipreg != "01":
            resultado.erros.append(f"TIPREG desconhecido: {tipreg!r}")
            continue

        r = _parse_registro(linha)
        if r is None:
            resultado.quarentena.append({"linha": linha[:60], "motivo": "parse falhou"})
            continue

        problemas: list[str] = []
        if validar_ohlc:
            problemas = validar_ohlc_issues(r)
        if problemas:
            resultado.quarentena.append(
                {
                    "data": r.data_pregao.isoformat(),
                    "codneg": r.codneg,
                    "motivos": problemas,
                }
            )
            continue

        resultado.registros.append(r)
        resultado.total_processado += 1

    if resultado.total_declarado is not None and not contagem_compativeis(
        resultado.total_declarado,
        resultado.total_processado,
        resultado.total_quarentena,
    ):
        resultado.erros.append(
            f"Contagem do trailer ({resultado.total_declarado}) != processados+quarentena "
            f"({resultado.total_processado + resultado.total_quarentena}) "
            f"(aceitos: cotações ou cotações+2 para header/trailer)"
        )
    return resultado


def _stream_linhas_txt(caminho: Path) -> Iterable[str]:
    """Gera linhas de arquivo TXT (streaming)."""
    with open(caminho, "r", encoding="latin-1", errors="replace") as f:
        for linha in f:
            yield linha.rstrip("\n")


def _stream_linhas_zip(caminho: Path) -> Iterable[str]:
    """Gera linhas do primeiro membro TXT de um ZIP (streaming)."""
    with zipfile.ZipFile(caminho) as zf:
        for nome in zf.namelist():
            # Aceita membros com ou sem extensão .txt
            if nome.lower().endswith(".txt") or "." not in nome:
                with zf.open(nome) as f:
                    for linha in f:
                        yield linha.decode("latin-1", errors="replace").rstrip("\n")
                return


def iterar_linhas_cotahist(arquivo: Path) -> Iterable[str]:
    """Itera linhas de um arquivo COTAHIST (TXT ou ZIP)."""
    if arquivo.suffix.lower() == ".zip":
        yield from _stream_linhas_zip(arquivo)
    else:
        yield from _stream_linhas_txt(arquivo)


def parse_cotahist_stream(arquivo: Path, validar_ohlc: bool = True) -> ResultadoParse:  # noqa: C901
    """Parse streaming de COTAHIST (TXT ou ZIP) com quarentena."""
    resultado = ResultadoParse()
    for linha in iterar_linhas_cotahist(arquivo):
        linha = linha.rstrip("\n")
        if not linha:
            continue
        if len(linha) != TAMANHO_REGISTRO:
            resultado.erros.append(
                f"Registro com {len(linha)} bytes (esperado {TAMANHO_REGISTRO}): {linha[:40]!r}"
            )
            continue
        tipreg = _campo(linha, "tipreg").strip()
        if tipreg == "00":
            continue
        if tipreg == "99":
            total = _parse_trailer(linha)
            if total is not None:
                resultado.total_declarado = total
            continue
        if tipreg != "01":
            resultado.erros.append(f"TIPREG desconhecido: {tipreg!r}")
            continue
        r = _parse_registro(linha)
        if r is None:
            resultado.quarentena.append({"linha": linha[:60], "motivo": "parse falhou"})
            continue
        problemas = validar_ohlc_issues(r) if validar_ohlc else []
        if problemas:
            resultado.quarentena.append(
                {"data": r.data_pregao.isoformat(), "codneg": r.codneg, "motivos": problemas}
            )
            continue
        resultado.registros.append(r)
        resultado.total_processado += 1
    if resultado.total_declarado is not None and not contagem_compativeis(
        resultado.total_declarado,
        resultado.total_processado,
        resultado.total_quarentena,
    ):
        resultado.erros.append(
            f"Contagem do trailer ({resultado.total_declarado}) != processados+quarentena "
            f"({resultado.total_processado + resultado.total_quarentena}) "
            f"(aceitos: cotações ou cotações+2 para header/trailer)"
        )
    return resultado


def ler_cotahist(arquivo: Path) -> list[CotahistRecord]:
    """Lê arquivo COTAHIST (TXT ou ZIP) e retorna registros (streaming)."""
    resultado = parse_cotahist_stream(arquivo)
    return resultado.registros


def exportar_csv(registros: list[CotahistRecord], destino: Path) -> None:
    """Exporta registros para CSV normalizado."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    with open(destino, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "data_pregao",
                "codbdi",
                "codneg",
                "tmperc",
                "nomres",
                "especi",
                "prazot",
                "modref",
                "preabe",
                "premax",
                "premim",
                "premed",
                "preult",
                "preofc",
                "preofv",
                "totneg",
                "quatot",
                "voltot",
                "preex",
                "indopc",
                "datven",
                "faccot",
                "ptoexe",
                "codisi",
                "dismes",
            ]
        )
        for r in registros:
            writer.writerow(
                [
                    r.data_pregao.isoformat(),
                    r.codbdi,
                    r.codneg,
                    r.tmperc,
                    r.nomres,
                    r.especi,
                    r.prazot,
                    r.modref,
                    r.preabe,
                    r.premax,
                    r.premim,
                    r.premed,
                    r.preult,
                    r.preofc,
                    r.preofv,
                    r.totneg,
                    r.quatot,
                    r.voltot,
                    r.preex,
                    r.indopc,
                    r.datven.isoformat() if r.datven else "",
                    r.faccot,
                    r.ptoexe,
                    r.codisi,
                    r.dismes,
                ]
            )


def importar_cotahist(
    arquivo: Path,
    pasta: Path,
    origem_licenca: str = "B3 COTAHIST (arquivo local)",
    validar_ohlc: bool = True,
) -> ManifestoImportacao:
    """Executa importação de COTAHIST, persiste CSV normalizado e cria manifesto."""
    if not arquivo.exists():
        raise FileNotFoundError(f"Arquivo COTAHIST não encontrado: {arquivo}")
    resultado = parse_cotahist_stream(arquivo, validar_ohlc=validar_ohlc)
    if not resultado.registros:
        detalhes = "; ".join(resultado.erros[:5]) or "nenhum registro válido"
        raise ValueError(f"Nenhum registro válido encontrado no arquivo COTAHIST: {detalhes}")
    arquivo_saida = pasta / f"cotahist_{arquivo.stem}_{date.today().isoformat()}.csv"
    pasta.mkdir(parents=True, exist_ok=True)
    exportar_csv(resultado.registros, arquivo_saida)
    hash_arquivo = calcular_sha256(arquivo_saida)
    datas = [r.data_pregao for r in resultado.registros]
    observacoes = [f"origem_licenca={origem_licenca}"]
    if resultado.total_declarado is not None:
        observacoes.append(f"contagem_trailer={resultado.total_declarado}")
    if resultado.total_quarentena:
        observacoes.append(f"quarentena={resultado.total_quarentena}")
    if resultado.erros:
        observacoes.append(f"erros={len(resultado.erros)}")
    manifesto = ManifestoImportacao(
        fonte="B3 COTAHIST",
        ativo="(múltiplos)",
        periodo_inicio=min(datas).isoformat(),
        periodo_fim=max(datas).isoformat(),
        arquivo=str(arquivo_saida),
        sha256=hash_arquivo,
        registros=len(resultado.registros),
        status="importado" if not resultado.erros else "importado_com_avisos",
        observacoes=observacoes,
    )
    salvar_manifesto(manifesto, pasta / f"cotahist_manifesto_{arquivo.stem}.json")
    return manifesto


__all__ = [
    "CotahistRecord",
    "ResultadoParse",
    "parse_cotahist_texto",
    "parse_cotahist_stream",
    "ler_cotahist",
    "exportar_csv",
    "importar_cotahist",
    "validar_ohlc_issues",
    "TAMANHO_REGISTRO",
]
