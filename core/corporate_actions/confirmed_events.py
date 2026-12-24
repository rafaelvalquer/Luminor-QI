"""V7.4 — Eventos CONFIRMADOS documentalmente (fontes oficiais/segundarias confiaveis).

Cada entrada: tipo, fator, data_ex (ex), data_com/anuncio quando conhecido, fonte/url,
notas. Confirmados:
- WEGE3 (WEG RI FAQ, depois de 2012): 2015 desdobramento 100% (2x); 2018 bonificacao
  30% (F1.30); 2021 desdobramento 100% (2x).
- SAPR4 (ADVFN/StatusInvest/dadosb3/cotab3/Sanepar RI 4T20): 2020-03-30 desdobramento
  3:1 (anuncio/com 27-03-2020, credit 01-04-2020); 2002-03-22 bonificacao 1.25x.
- PSSA3 (cotab3/alphaspread/investing/analitica): 2021-10-21 bonificacao 100% (2x;
  precos 47.36 -> ~23.92); 2008-03-31 desdobramento 3:1 (53.20 -> 17.80).

Datas-ex exatas podem variar 1 dia por fonte (com/ex); usa-se a data do evento
(spike/ex) e registra a incerteza. NAO inclui eventos nao confirmados.
"""
from __future__ import annotations
from datetime import date
from decimal import Decimal as D
from core.corporate_actions.data_model import (EventoCorporativo, TipoEvento, StatusEvento)

_TIPO = {t.value: t for t in TipoEvento}


def _ev(eid, inst, ticker, tipo, fator, ex, com=None, fonte="", url="", nota=""):
    ymd = ex.split("-")
    exd = date(int(ymd[0]), int(ymd[1]), int(ymd[2]))
    cmd = None
    if com:
        c = com.split("-")
        cmd = date(int(c[0]), int(c[1]), int(c[2]))
    return EventoCorporativo(
        id=eid, instrumento_id=inst, ticker_data=ticker, tipo=_TIPO[tipo],
        fator=D(fator), data_ex=exd, data_com=cmd, data_efetiva=exd,
        status=StatusEvento.CONFIRMADO, confianca="alta", fonte=fonte, url_documento=url,
        observacao=nota)


def eventos_confirmados() -> list[EventoCorporativo]:
    out = []
    # WEGE3 (WEG RI FAQ)
    out += [
        _ev("WEG3-split-2015", "WEGE3", "WEGE3", "desdobramento", "2", "2015-04-01",
            fonte="WEG RI FAQ", url="https://ri.weg.net/perguntas-frequentes/",
            nota="Desdobramento 100% (2x) 2015; data_ex provisoria (spike)"),
        _ev("WEG3-bonus-2018", "WEGE3", "WEGE3", "bonificacao", "1.30", "2018-04-25",
            fonte="WEG RI FAQ", url="https://ri.weg.net/perguntas-frequentes/",
            nota="Bonificacao 30% (F1.30) 2018; data_ex provisoria (spike)"),
        _ev("WEG3-split-2021", "WEGE3", "WEGE3", "desdobramento", "2", "2021-04-28",
            fonte="WEG RI FAQ", url="https://ri.weg.net/perguntas-frequentes/",
            nota="Desdobramento 100% (2x) 2021; data_ex provisoria (spike)"),
    ]
    # SAPR4 (ADVFN/StatusInvest/dadosb3/cotab3/Sanepar RI 4T20)
    out += [
        _ev("SAPR4-split-2020", "SAPR4", "SAPR4", "desdobramento", "3", "2020-03-30",
            com="2020-03-27", fonte="ADVFN/StatusInvest/dadosb3/cotab3",
            url="https://br.advfn.com/jornal/2020/03/sanepar-aprova-desdobramento-de-acoes-e-de-units",
            nota="Desdobramento 3:1; anuncio/com 27-03-2020, ex 30-03-2020, credit 01-04-2020"),
        _ev("SAPR4-bonus-2002", "SAPR4", "SAPR4", "bonificacao", "1.25", "2002-03-22",
            com="2002-03-22", fonte="dadosb3/falkcapital",
            nota="Bonificacao 1.25x 2002-03-22 (fora da janela 2018+; historico)"),
    ]
    # PSSA3 (cotab3/alphaspread/investing/analitica)
    out += [
        _ev("PSSA3-bonus-2021", "PSSA3", "PSSA3", "bonificacao", "2", "2021-10-21",
            com="2021-10-20", fonte="cotab3/alphaspread/investing",
            url="https://www.cotab3.com.br/cotacao/PSSA3",
            nota="Bonificacao 100% (2x) 21-10-2021; 47.36 -> ~23.92; com 20-10-2021"),
        _ev("PSSA3-split-2008", "PSSA3", "PSSA3", "desdobramento", "3", "2008-03-31",
            com="2008-03-28", fonte="cotab3/investing/analitica",
            url="https://www.cotab3.com.br/cotacao/PSSA3",
            nota="Desdobramento 3:1 31-03-2008; 53.20 -> 17.80; com 28-03-2008"),
    ]
    return out


def eventos_weg3_confirmados() -> list[EventoCorporativo]:
    """Alias para eventos confirmados do WEGE3 (uso do teste)."""
    return [ev for ev in eventos_confirmados() if ev.ticker_data == "WEGE3"]
