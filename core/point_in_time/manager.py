"""Point-in-Time Data Manager.

Responsável por garantir que dados futuros nunca sejam acessados durante
simulações históricas. Implementa controle de acesso temporal para evitar
look-ahead bias.

Princípio: Se a simulação está em 02/01/2018, o sistema não pode utilizar
informações divulgadas posteriormente (preços, volume, balanços, dividendos,
notícias, indicadores econômicos, composição dos índices, eventos corporativos,
alterações cadastrais).

Política para dados sem procedência temporal comprovada:
- Modo STRICT: dados sem data de divulgação ou disponibilização são colocados
  em quarentena (não acessíveis para pesquisas históricas aprovadas).
- Modo PERMISSIVE: dados sem datas temporais são considerados acessíveis
  (comportamento legado, não recomendado para produção).
"""

from dataclasses import dataclass
from datetime import date, datetime
from enum import Enum
from typing import Any


class AcessoTemporal(str, Enum):
    """Resultado de uma verificação de acesso temporal."""

    PERMITIDO = "permitido"
    BLOQUEADO_FUTURO = "bloqueado_futuro"
    BLOQUEADO_NAO_DIVULGADO = "bloqueado_nao_divulgado"
    QUARANTENA = "quarentena"


class PoliticaTemporal(str, Enum):
    """Política para dados com campos temporais ausentes."""

    STRICT = "strict"
    PERMISSIVE = "permissive"


@dataclass
class ResultadoAcesso:
    """Resultado detalhado de verificação de acesso temporal."""

    status: AcessoTemporal
    motivo: str | None
    em_quarentena: bool = False


class PointInTimeManager:
    """Gerenciador de controle temporal point-in-time.

    Controla a data de referência da simulação e valida se um dado pode
    ser acessado com base em sua data de referência, divulgação e
    disponibilização.

    Args:
        data_referencia: Data de referência da simulação. Se None,
            usa a data atual (modo operação ao vivo).
        politica: Política para dados com campos temporais ausentes.
            STRICT coloca dados sem procedência em quarentena.
            PERMISSIVE considera dados ausentes como acessíveis.

    """

    def __init__(
        self,
        data_referencia: date | None = None,
        politica: PoliticaTemporal = PoliticaTemporal.STRICT,
    ):
        """Inicializa o gerenciador point-in-time.

        Args:
            data_referencia: Data de referência da simulação.
            politica: Política para dados com campos temporais ausentes.

        """
        self._data_referencia: date | None = data_referencia
        self._data_coleta: datetime | None = None
        self.politica = politica

    @property
    def data_referencia(self) -> date | None:
        """Data de referência da simulação."""
        return self._data_referencia

    @data_referencia.setter
    def data_referencia(self, valor: date | None) -> None:
        self._data_referencia = valor

    @property
    def data_coleta(self) -> datetime | None:
        """Data/hora de coleta dos dados."""
        return self._data_coleta

    @data_coleta.setter
    def data_coleta(self, valor: datetime | None) -> None:
        self._data_coleta = valor

    @property
    def politica(self) -> PoliticaTemporal:
        """Política temporal em vigor."""
        return self._politica

    @politica.setter
    def politica(self, valor: PoliticaTemporal) -> None:
        self._politica = valor

    def definir_data_referencia(self, data: date) -> None:
        """Define a data de referência da simulação."""
        self._data_referencia = data
        self._data_coleta = datetime.now()

    def modo_tempo_real(self) -> None:
        """Muda para modo tempo real (sem restrições temporais)."""
        self._data_referencia = None
        self._data_coleta = datetime.now()

    def esta_em_modo_historico(self) -> bool:
        """Retorna True se o gerenciador está em modo histórico."""
        return self._data_referencia is not None

    def _dado_tem_procedencia_temporal(
        self, data_divulgacao: date | None, data_disponibilizacao: date | None
    ) -> bool:
        """Verifica se o dado tem procedência temporal comprovada.

        Um dado tem procedência temporal se pelo menos uma das datas
        (divulgação ou disponibilização) está informada.
        """
        return data_divulgacao is not None or data_disponibilizacao is not None

    def verificar_acesso_temporal(
        self,
        data_referencia_dado: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um dado pode ser acessado na data de referência atual.

        Regras point-in-time:
        1. Se não há data de referência definida (modo tempo real), acesso permitido.
        2. Se data_referencia_dado > data_referencia, acesso bloqueado (futuro).
        3. Se data_divulgacao não None e > data_referencia, bloqueado (não divulgado).
        4. Se data_disponibilizacao não None e > data_referencia, bloqueado (não disponibilizado).
        5. Se dados sem procedência temporal e política STRICT, quarentena.
        6. Caso contrário, acesso permitido.

        Política para campos ausentes (configurável via self.politica):
        - STRICT: dados sem data_de_divulgacao E sem data_disponibilizacao =>
          QUARANTENA (não acessível para pesquisas históricas aprovadas).
        - PERMISSIVE: dados sem datas temporais => PERMITIDO.

        Args:
            data_referencia_dado: Data de referência do dado.
            data_divulgacao: Data de divulgação pública do dado.
            data_disponibilizacao: Data de disponibilização pelo provedor.

        Returns:
            ResultadoAcesso com status, motivo e flag de quarentena.

        """
        # Modo tempo real: sem restrições
        if self._data_referencia is None:
            return ResultadoAcesso(
                status=AcessoTemporal.PERMITIDO, motivo=None, em_quarentena=False
            )

        # Regra 1: dado é do futuro (data de referência posterior)
        if data_referencia_dado > self._data_referencia:
            return ResultadoAcesso(
                status=AcessoTemporal.BLOQUEADO_FUTURO,
                motivo=(
                    f"Dado de {data_referencia_dado} é posterior à data de referência "
                    f"{self._data_referencia}"
                ),
                em_quarentena=False,
            )

        # Regra 2: dado ainda não foi divulgado (apenas se data_divulgacao informada)
        if data_divulgacao is not None and data_divulgacao > self._data_referencia:
            return ResultadoAcesso(
                status=AcessoTemporal.BLOQUEADO_NAO_DIVULGADO,
                motivo=(
                    f"Dado divulgado em {data_divulgacao} está posterior à data de "
                    f"referência {self._data_referencia}"
                ),
                em_quarentena=False,
            )

        # Regra 3: dado ainda não foi disponibilizado pelo provedor (apenas se informada)
        if data_disponibilizacao is not None and data_disponibilizacao > self._data_referencia:
            return ResultadoAcesso(
                status=AcessoTemporal.BLOQUEADO_NAO_DIVULGADO,
                motivo=(
                    f"Dado disponibilizado em {data_disponibilizacao} está posterior à "
                    f"data de referência {self._data_referencia}"
                ),
                em_quarentena=False,
            )

        # Regra 4: dados sem procedência temporal comprovada
        if not self._dado_tem_procedencia_temporal(data_divulgacao, data_disponibilizacao):
            if self.politica == PoliticaTemporal.STRICT:
                return ResultadoAcesso(
                    status=AcessoTemporal.QUARANTENA,
                    motivo=(
                        "Dado sem procedência temporal comprovada (sem data de "
                        "divulgação nem disponibilização) colocado em quarentena"
                    ),
                    em_quarentena=True,
                )
            # PERMISSIVE: considera acessível
            return ResultadoAcesso(
                status=AcessoTemporal.PERMITIDO,
                motivo=("Dado sem procedência temporal - modo permissivo"),
                em_quarentena=False,
            )

        return ResultadoAcesso(status=AcessoTemporal.PERMITIDO, motivo=None, em_quarentena=False)

    def verificar_candle_acesso(
        self,
        data_candle: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um candle pode ser acessado."""
        return self.verificar_acesso_temporal(data_candle, data_divulgacao, data_disponibilizacao)

    def verificar_balanco_acesso(
        self,
        data_referencia_balanco: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um balanço pode ser acessado.

        Balanços só podem ser usados após a data de divulgação.
        """
        return self.verificar_acesso_temporal(
            data_referencia_balanco, data_divulgacao, data_disponibilizacao
        )

    def verificar_evento_corporativo_acesso(
        self,
        data_evento: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um evento corporativo pode ser acessado."""
        return self.verificar_acesso_temporal(data_evento, data_divulgacao, data_disponibilizacao)

    def verificar_indicador_macro_acesso(
        self,
        data_referencia_indicador: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um indicador macroeconômico pode ser acessado.

        Indicadores só podem ser usados após a data de divulgação.
        """
        return self.verificar_acesso_temporal(
            data_referencia_indicador, data_divulgacao, data_disponibilizacao
        )

    def verificar_ativo_acesso(
        self,
        data_listagem: date | None,
        data_deslistagem: date | None,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> ResultadoAcesso:
        """Verifica se um ativo pode ser acessado na data de referência.

        Um ativo é acessível se:
        - Está listado na data de referência (data_listagem <= referencia)
        - Não foi deslistado antes da referência (data_deslistagem > referencia ou None)
        - Respeita point-in-time de divulgação/disponibilização
        """
        # Primeiro verifica point-in-time de divulgação/disponibilização
        data_ref = data_listagem or self._data_referencia
        if data_ref is None:
            data_ref = date.today()
        resultado = self.verificar_acesso_temporal(
            data_ref,
            data_divulgacao,
            data_disponibilizacao,
        )
        if resultado.status != AcessoTemporal.PERMITIDO:
            return resultado

        # Verifica se o ativo está listado na data de referência
        if self._data_referencia is not None and data_listagem is not None:
            if data_listagem > self._data_referencia:
                return ResultadoAcesso(
                    status=AcessoTemporal.BLOQUEADO_FUTURO,
                    motivo=(
                        f"Ativo listado em {data_listagem} é posterior à data de "
                        f"referência {self._data_referencia}"
                    ),
                    em_quarentena=False,
                )

        if (
            self._data_referencia is not None
            and data_deslistagem is not None
            and data_deslistagem <= self._data_referencia
        ):
            return ResultadoAcesso(
                status=AcessoTemporal.BLOQUEADO_NAO_DIVULGADO,
                motivo=(
                    f"Ativo deslistado em {data_deslistagem} está inativo na data de "
                    f"referência {self._data_referencia}"
                ),
                em_quarentena=False,
            )

        return ResultadoAcesso(status=AcessoTemporal.PERMITIDO, motivo=None, em_quarentena=False)

    def filtrar_dados_acessiveis(
        self,
        dados: list[dict[str, Any]],
        campo_data_referencia: str = "data_referencia",
        campo_data_divulgacao: str = "data_divulgacao",
        campo_data_disponibilizacao: str = "data_disponibilizacao",
    ) -> list[dict[str, Any]]:
        """Filtra uma lista de dados, retornando apenas os acessíveis.

        Remove dados que estejam no futuro, não divulgados, não
        disponibilizados ou em quarentena na data de referência atual.

        Args:
            dados: Lista de dicionários com os dados.
            campo_data_referencia: Nome do campo com a data de referência.
            campo_data_divulgacao: Nome do campo com a data de divulgação.
            campo_data_disponibilizacao: Nome do campo com a data de disponibilização.

        Returns:
            Lista filtrada com apenas dados acessíveis (sem quarentena).

        """
        acessiveis = []
        for dado in dados:
            data_ref = dado.get(campo_data_referencia)
            data_div = dado.get(campo_data_divulgacao)
            data_disp = dado.get(campo_data_disponibilizacao)
            if data_ref is None:
                continue
            resultado = self.verificar_acesso_temporal(data_ref, data_div, data_disp)
            if resultado.status == AcessoTemporal.PERMITIDO:
                acessiveis.append(dado)
        return acessiveis

    def verificar_look_ahead_bias(
        self,
        data_simulacao: date,
        data_dado: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
        descricao: str = "",
    ) -> None:
        """Verifica se há tentativa de look-ahead bias e levanta exceção se encontrado.

        Este método deve ser usado em pontos críticos do código para garantir
        que nenhum dado futuro seja usado acidentalmente.

        Raises:
            ValueError: Se houver acesso a dados futuros ou em quarentena.

        """
        resultado = self.verificar_acesso_temporal(
            data_dado, data_divulgacao, data_disponibilizacao
        )
        if resultado.status != AcessoTemporal.PERMITIDO:
            msg = (
                f"Look-ahead bias detectado: {descricao or 'dado'} "
                f"(data={data_dado}) não acessível na simulação de {data_simulacao}. "
                f"Motivo: {resultado.motivo}"
            )
            raise ValueError(msg)


__all__ = [
    "AcessoTemporal",
    "PoliticaTemporal",
    "ResultadoAcesso",
    "PointInTimeManager",
]
