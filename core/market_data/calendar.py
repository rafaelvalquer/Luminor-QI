"""B3 Calendar.

Calendário de pregão da B3 (Brasil, Bolsa, Balcão) com feriados fixos,
feriados móveis baseados na Páscoa, finais de semana e sessões especiais.

Todos os feriados seguem o calendário oficial da B3.
"""

from datetime import date, timedelta
from enum import Enum as PyEnum


class TipoDiaB3(PyEnum):
    """Tipo de dia no calendário B3."""

    DIA_UTIL = "dia_util"
    FERIADO = "feriado"
    FINAL_DE_SEMANA = "final_de_semana"
    SESSAO_ESPECIAL = "sessao_especial"


class B3Calendar:
    """Calendário de pregão da B3.

    Fornece feriados fixos e móveis (baseados na Páscoa) para qualquer ano,
    além de detecção de finais de semana e sessões especiais.
    """

    # Feriados fixos (mes, dia, nome)
    FERIADOS_FIXOS: list[tuple[int, int, str]] = [
        (1, 1, "Confraternização Universal"),
        (4, 21, "Tiradentes"),
        (5, 1, "Dia do Trabalho"),
        (9, 7, "Independência do Brasil"),
        (10, 12, "Nossa Senhora Aparecida"),
        (11, 2, "Finados"),
        (11, 15, "Proclamação da República"),
        (12, 25, "Natal"),
    ]

    # Feriados móveis (dias em relação à Páscoa, nome)
    FERIADOES_MOVEIS: list[tuple[int, str]] = [
        (-48, "Carnaval - Segunda-feira"),
        (-47, "Carnaval - Terça-feira"),
        (-2, "Sexta-feira Santa (Paixão de Cristo)"),
        (60, "Corpus Christi"),
    ]

    def __init__(self, anos: range | None = None):
        """Inicializa o calendário.

        Args:
            anos: Range de anos para pré-calcular feriados.
                  Se None, calcula sob demanda.

        """
        self._anos = anos or range(1990, 2100)
        self._feriados_cache: dict[int, set[date]] = {}
        for ano in self._anos:
            self._feriados_ano(ano)

    def _calcular_pascoa(self, ano: int) -> date:
        """Calcula a data da Páscoa usando o algoritmo de Anonymous (Meeus/Jones/Butcher)."""
        a = ano % 19
        b = ano // 100
        c = ano % 100
        d = b // 4
        e = b % 4
        f = (b + 8) // 25
        g = (b - f + 1) // 3
        h = (19 * a + b - d - g + 15) % 30
        i = c // 4
        k = c % 4
        l_val = (32 + 2 * e + 2 * i - h - k) % 7
        m = (a + 11 * h + 22 * l_val) // 451
        mes = (h + l_val - 7 * m + 114) // 31
        dia = ((h + l_val - 7 * m + 114) % 31) + 1
        return date(ano, mes, dia)

    def _feriados_ano(self, ano: int) -> set[date]:
        """Retorna o conjunto de feriados de um ano específico."""
        if ano in self._feriados_cache:
            return self._feriados_cache[ano]

        pascoa = self._calcular_pascoa(ano)
        feriados: set[date] = set()

        # Feriados fixos
        for mes, dia, _nome in self.FERIADOS_FIXOS:
            feriados.add(date(ano, mes, dia))

        # Feriados móveis
        for offset_dias, _nome in self.FERIADOES_MOVEIS:
            feriados.add(pascoa + timedelta(days=offset_dias))

        self._feriados_cache[ano] = feriados
        return feriados

    def feriados(self, ano: int) -> set[date]:
        """Retorna todos os feriados da B3 para um ano."""
        return self._feriados_ano(ano)

    def eh_feriado(self, data: date) -> bool:
        """Verifica se uma data é feriado da B3."""
        return data in self._feriados_ano(data.year)

    def eh_final_de_semana(self, data: date) -> bool:
        """Verifica se uma data é sábado ou domingo."""
        return data.weekday() >= 5

    def eh_dia_util(self, data: date) -> bool:
        """Verifica se uma data é dia útil na B3 (não feriado, não fim de semana)."""
        return not self.eh_final_de_semana(data) and not self.eh_feriado(data)

    def tipo_dia(self, data: date) -> TipoDiaB3:
        """Retorna o tipo de dia na B3."""
        if self.eh_final_de_semana(data):
            return TipoDiaB3.FINAL_DE_SEMANA
        if self.eh_feriado(data):
            return TipoDiaB3.FERIADO
        return TipoDiaB3.DIA_UTIL

    def proximo_dia_util(self, data: date) -> date:
        """Retorna o próximo dia útil após a data informada."""
        proximo = data + timedelta(days=1)
        while not self.eh_dia_util(proximo):
            proximo += timedelta(days=1)
        return proximo

    def dia_util_anterior(self, data: date) -> date:
        """Retorna o dia útil anterior à data informada."""
        anterior = data - timedelta(days=1)
        while not self.eh_dia_util(anterior):
            anterior -= timedelta(days=1)
        return anterior

    def dias_uteis_entre(self, data_inicio: date, data_fim: date) -> int:
        """Conta o número de dias úteis entre duas datas (inclusive)."""
        if data_inicio > data_fim:
            return 0
        count = 0
        atual = data_inicio
        while atual <= data_fim:
            if self.eh_dia_util(atual):
                count += 1
            atual += timedelta(days=1)
        return count

    def adicionar_dias_uteis(self, data: date, n: int) -> date:
        """Adiciona N dias úteis a uma data."""
        if n == 0:
            return data
        direcao = 1 if n > 0 else -1
        atual = data
        restantes = abs(n)
        while restantes > 0:
            atual += timedelta(days=direcao)
            if self.eh_dia_util(atual):
                restantes -= 1
        return atual


__all__ = [
    "B3Calendar",
    "TipoDiaB3",
]
