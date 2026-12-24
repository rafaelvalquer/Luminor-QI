"""V7.4 — Eventos CONFIRMADOS documentalmente (fonte oficial) para WEGE3.

Fonte: WEG RI — Perguntas frequentes (ri.weg.net/perguntas-frequentes/), secao
"Já ocorreu algum desdobramento ou bonificação?":
  2014 bonificacao 30%; 2015 desdobramento 100%; 2018 bonificacao 30%;
  2021 desdobramento 100%.
Confirmado: TIPO e FATOR por ano (desdobramento 100% = 2x; bonificacao 30% = F1.30).
Datas-ex exatas devem ser confirmadas no comunicado; usamos a data do spike detectado
(2015-04-01, 2018-04-25, 2021-04-28) como data_ex provisoria, marcada para
confirmacao da data exata. Fator e tipo estao documentados.

NAO inclui 2014 (fora da janela analisada 2018+ e o spike nao detectado no range).
"""
from __future__ import annotations
from datetime import date
from decimal import Decimal as D
from core.corporate_actions.data_model import (EventoCorporativo, TipoEvento, StatusEvento)

# tipo, fator, data_ex (provisoria, do spike), nota
_WEGE = [
    ("desdobramento", "2", "2015-04-01", "Desdobramento 100% (2x) - RI FAQ 2015"),
    ("bonificacao", "1.30", "2018-04-25", "Bonificacao 30% (F1.30) - RI FAQ 2018"),
    ("desdobramento", "2", "2021-04-28", "Desdobramento 100% (2x) - RI FAQ 2021"),
]
_TIPO_MAP = {t.value: t for t in TipoEvento}


def eventos_weg3_confirmados() -> list[EventoCorporativo]:
    out = []
    for i, (tipo, fator, dat_ex, nota) in enumerate(_WEGE):
        ymd = dat_ex.split("-")
        ex = date(int(ymd[0]), int(ymd[1]), int(ymd[2]))
        out.append(EventoCorporativo(
            id=f"WEG3-{tipo}-{dat_ex}", instrumento_id="WEGE3", ticker_data="WEGE3",
            tipo=_TIPO_MAP[tipo], fator=D(fator),
            data_ex=ex, data_efetiva=ex,
            status=StatusEvento.CONFIRMADO, confianca="alta",
            fonte="WEG RI - Perguntas frequentes (desdobramento/bonificacao)",
            url_documento="https://ri.weg.net/perguntas-frequentes/",
            observacao=nota + " (data_ex provisoria via spike; confirmar data exata no comunicado)",
        ))
    return out
