"""Point-in-Time Data Manager.

Responsável por garantir que dados futuros nunca sejam acessados durante
simulações históricas. Implementa controle de acesso temporal para evitar
look-ahead bias.

Princípio: Se a simulação está em 02/01/2018, o sistema não pode utilizar
informações divulgadas posteriormente (preços, volume, balanços, dividendos,
notícias, indicadores econômicos, composição dos índices, eventos corporativos,
alterações cadastrais).
"""

from datetime import date, datetime
from enum import Enum
from typing import Any


class AcessoTemporal(str, Enum):
    """Resultado de uma verificação de acesso temporal."""

    PERMITIDO = "permitido"
    BLOQUEADO_FUTURO = "bloqueado_futuro"
    BLOQUEADO_NAO_DIVULGADO = "bloqueado_nao_divulgado"


class PointInTimeManager:
    """Gerenciador de controle temporal point-in-time.

    Controla a data de referência da simulação e valida se um dado pode
    ser acessado com base em sua data de referência, divulgação e
    disponibilização.
    """

    def __init__(self, data_referencia: date | None = None):
        """Inicializa o gerenciador com uma data de referência.

        Args:
            data_referencia: Data de referência da simulação. Se None,
                usa a data atual (modo operação ao vivo).

        """
        self._data_referencia: date | None = data_referencia
        self._data_coleta: datetime | None = None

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

    def verificar_acesso_temporal(
        self,
        data_referencia_dado: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> tuple[AcessoTemporal, str | None]:
        """Verifica se um dado pode ser acessado na data de referência atual.

        Regras point-in-time (política explícita para campos ausentes):
        1. Se não há data de referência definida (modo tempo real), acesso permitido.
        2. Se data_referencia_dado > data_referencia, acesso bloqueado (futuro).
        3. Se data_divulgacao não None e > data_referencia, bloqueado (não divulgado).
           - data_divulgacao None => assume já divulgado.
        4. Se data_disponibilizacao não None e > data_referencia, bloqueado (não disponibilizado).
           - data_disponibilizacao None => assume já disponibilizado.
        5. Caso contrário, acesso permitido.

        Política para campos ausentes:
        - data_divulgacao ausente => dado considerado divulgado (não bloqueia).
        - data_disponibilizacao ausente => dado considerado disponibilizado (não bloqueia).

        Args:
            data_referencia_dado: Data de referência do dado.
            data_divulgacao: Data de divulgação pública do dado.
            data_disponibilizacao: Data de disponibilização pelo provedor.

        Returns:
            Tupla com (status de acesso, motivo do bloqueio ou None).

        """
        # Modo tempo real: sem restrições
        if self._data_referencia is None:
            return AcessoTemporal.PERMITIDO, None

        # Regra 1: dado é do futuro (data de referência posterior)
        if data_referencia_dado > self._data_referencia:
            return (
                AcessoTemporal.BLOQUEADO_FUTURO,
                f"Dado de {data_referencia_dado} é posterior à data de referência "
                f"{self._data_referencia}",
            )

        # Regra 2: dado ainda não foi divulgado (apenas se data_divulgacao informada)
        if data_divulgacao is not None and data_divulgacao > self._data_referencia:
            return (
                AcessoTemporal.BLOQUEADO_NAO_DIVULGADO,
                f"Dado divulgado em {data_divulgacao} está posterior à data de "
                f"referência {self._data_referencia}",
            )

        # Regra 3: dado ainda não foi disponibilizado pelo provedor (apenas se informada)
        if data_disponibilizacao is not None and data_disponibilizacao > self._data_referencia:
            return (
                AcessoTemporal.BLOQUEADO_NAO_DIVULGADO,
                f"Dado disponibilizado em {data_disponibilizacao} está posterior à "
                f"data de referência {self._data_referencia}",
            )

        return AcessoTemporal.PERMITIDO, None

    def verificar_candle_acesso(
        self,
        data_candle: date,
        data_divulgacao: date | None = None,
        data_disponibilizacao: date | None = None,
    ) -> tuple[AcessoTemporal, str | None]:
        """Verifica se um candle pode ser acessado."""
        return self.verificar_acesso_temporal(data_candle, data_divulgacao, data_disponibilizacao)

    def verificar_balanco_acesso(
        self,
        data_referencia_balanco: date,
        data_divulgacao: date | None = None,
    ) -> tuple[AcessoTemporal, str | None]:
        """Verifica se um balanço pode ser acessado.

        Balanços só podem ser usados após a data de divulgação.
        """
        return self.verificar_acesso_temporal(data_referencia_balanco, data_divulgacao)

    def verificar_evento_corporativo_acesso(
        self,
        data_evento: date,
        data_divulgacao: date | None = None,
    ) -> tuple[AcessoTemporal, str | None]:
        """Verifica se um evento corporativo pode ser acessado."""
        return self.verificar_acesso_temporal(data_evento, data_divulgacao)

    def filtrar_dados_acessiveis(
        self,
        dados: list[dict[str, Any]],
        campo_data_referencia: str = "data_referencia",
        campo_data_divulgacao: str = "data_divulgacao",
        campo_data_disponibilizacao: str = "data_disponibilizacao",
    ) -> list[dict[str, Any]]:
        """Filtra uma lista de dados, retornando apenas os acessíveis.

        Remove dados que estejam no futuro, não divulgados ou não
        disponibilizados na data de referência atual.

        Args:
            dados: Lista de dicionários com os dados.
            campo_data_referencia: Nome do campo com a data de referência.
            campo_data_divulgacao: Nome do campo com a data de divulgação.
            campo_data_disponibilizacao: Nome do campo com a data de disponibilização.

        Returns:
            Lista filtrada com apenas dados acessíveis.

        """
        acessiveis = []
        for dado in dados:
            data_ref = dado.get(campo_data_referencia)
            data_div = dado.get(campo_data_divulgacao)
            data_disp = dado.get(campo_data_disponibilizacao)
            if data_ref is None:
                continue
            status, _ = self.verificar_acesso_temporal(data_ref, data_div, data_disp)
            if status == AcessoTemporal.PERMITIDO:
                acessiveis.append(dado)
        return acessiveis

    def verificar_look_ahead_bias(
        self,
        data_simulacao: date,
        data_dado: date,
        data_divulgacao: date | None = None,
        descricao: str = "",
    ) -> None:
        """Verifica se há tentativa de look-ahead bias e levanta exceção se encontrado.

        Este método deve ser usado em pontos críticos do código para garantir
        que nenhum dado futuro seja usado acidentalmente.

        Raises:
            ValueError: Se houver acesso a dados futuros.

        """
        status, motivo = self.verificar_acesso_temporal(data_dado, data_divulgacao)
        if status != AcessoTemporal.PERMITIDO:
            msg = (
                f"Look-ahead bias detectado: {descricao or 'dado'} "
                f"(data={data_dado}) não acessível na simulação de {data_simulacao}. "
                f"Motivo: {motivo}"
            )
            raise ValueError(msg)


__all__ = [
    "AcessoTemporal",
    "PointInTimeManager",
]
