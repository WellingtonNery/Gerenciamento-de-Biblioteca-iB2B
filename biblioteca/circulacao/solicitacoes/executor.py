"""Executor de solicitações (R6, papel Invoker).

Segue o método submeter() do material da disciplina (Problema 6):
1. reservar_execucao(id): se falhar, devolve o resultado gravado (ou
   "em processamento" se a primeira execução ainda não concluiu);
2. executar() no comando; recusa de domínio vira Resultado final;
3. concluir(id, resultado): o resultado fica gravado e é reaproveitado
   em todas as repetições do mesmo id.
Falha técnica libera o id para nova tentativa e propaga o erro.
"""

from __future__ import annotations

import logging

from biblioteca.circulacao.solicitacoes.base import SolicitacaoDeCirculacao
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoes
from biblioteca.dominio.resultado import Resultado
from biblioteca.dominio.excecoes import ErroDeDominio

_log = logging.getLogger(__name__)


class ExecutorDeSolicitacoes:
    def __init__(self, registro: RegistroDeSolicitacoes) -> None:
        self._registro = registro

    def submeter(self, solicitacao: SolicitacaoDeCirculacao) -> Resultado:
        if not self._registro.reservar_execucao(solicitacao.id):
            gravado = self._registro.resultado_de(solicitacao.id)
            if gravado is not None:
                return gravado
            return Resultado.recusado(
                "solicitação em processamento", id_solicitacao=solicitacao.id
            )

        try:
            resultado = solicitacao.executar()
        except ErroDeDominio as erro:
            # Recusa de regra é um resultado FINAL: fica gravada e é
            # devolvida nas repetições (ex.: terceira renovação).
            resultado = Resultado.da_recusa(erro, id_solicitacao=solicitacao.id)
        except BaseException:
            _log.warning("falha técnica; id %s liberado para nova tentativa", solicitacao.id)
            self._registro.liberar(solicitacao.id)
            raise

        self._registro.concluir(solicitacao.id, resultado)
        return resultado
