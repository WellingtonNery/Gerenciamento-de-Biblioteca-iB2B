"""Tratador de administração: política de multa (R2), relógio da
demonstração e fila de reenvio das reações (R5).

Como os demais tratadores, devolve sempre um Resultado e não contém
regra de domínio: a escolha da política é validada pela configuração
administrativa, o cálculo é das estratégias e o reprocessamento é do
publicador.
"""

from __future__ import annotations

from biblioteca.circulacao.eventos.publicador import PublicadorDeDevolucao
from biblioteca.circulacao.relogio import RelogioDaCirculacao
from biblioteca.dominio.excecoes import ErroDeDominio
from biblioteca.dominio.resultado import Resultado
from biblioteca.financeiro.multa.selecao import ConfiguracaoAdministrativa
from biblioteca.financeiro.multa.servico import ServicoDeSimulacao


class TratadorDeAdministracao:
    def __init__(
        self,
        configuracao_multa: ConfiguracaoAdministrativa,
        simulacao: ServicoDeSimulacao,
        relogio: RelogioDaCirculacao,
        publicador: PublicadorDeDevolucao,
    ) -> None:
        self._configuracao = configuracao_multa
        self._simulacao = simulacao
        self._relogio = relogio
        self._publicador = publicador

    def definir_politica(self, id_politica: str) -> Resultado:
        try:
            self._configuracao.definir_politica(id_politica)
        except ErroDeDominio as erro:
            return Resultado.da_recusa(erro)
        return Resultado.ok("política definida", vigente=self._configuracao.politica_vigente)

    def simular_multa(self, dias: int) -> Resultado:
        valores = self._simulacao.simular(dias)
        return Resultado.ok(
            "simulação (nada é emitido)",
            valores={politica: str(valor) for politica, valor in valores.items()},
        )

    def ajustar_relogio(self, avancar_dias: int | None, voltar_ao_normal: bool) -> Resultado:
        """Só para a demonstração: adianta a data usada pela circulação."""
        if voltar_ao_normal:
            self._relogio.voltar_ao_normal()
        elif avancar_dias is not None:
            self._relogio.avancar(avancar_dias)
        return Resultado.ok(
            "relógio da circulação",
            hoje=self._relogio.hoje().isoformat(),
            deslocamento_dias=self._relogio.deslocamento_dias,
        )

    def reprocessar_falhas(self) -> Resultado:
        reprocessadas = self._publicador.reprocessar_falhas()
        return Resultado.ok(
            "reações reprocessadas",
            reprocessadas=reprocessadas,
            ainda_pendentes=len(self._publicador.falhas),
        )
