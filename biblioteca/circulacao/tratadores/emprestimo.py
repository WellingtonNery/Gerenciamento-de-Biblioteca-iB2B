"""Tratador de empréstimo (f1 a f4 do modelo da disciplina).

Converte entrada bruta em chamadas de caso de uso e qualquer recusa
de regra em Resultado; exceção de domínio não atravessa esta camada.
Reserva (f1) e renovação (f3) passam pelo Command (R6): o tratador
cria a solicitação e a entrega ao executor, que garante a
idempotência por id.
"""

from __future__ import annotations

import logging
import uuid

from biblioteca.circulacao.fachada import ICirculacao
from biblioteca.circulacao.solicitacoes.concretas import (
    SolicitacaoDeRenovacao,
    SolicitacaoDeReserva,
)
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.dominio.excecoes import ErroDeDominio
from biblioteca.dominio.resultado import Resultado
from biblioteca.persistencia.excecoes import ErroDePersistencia

_log = logging.getLogger(__name__)


class TratadorDeEmprestimo:
    def __init__(self, circulacao: ICirculacao, executor: ExecutorDeSolicitacoes) -> None:
        self._circulacao = circulacao
        self._executor = executor

    def reservar(
        self, id_livro: str, id_membro: str, id_solicitacao: str | None = None
    ) -> Resultado:
        """f1. O id da solicitação vem do cliente (UUID) para que um
        reenvio carregue o mesmo id; gerar aqui é o fallback."""
        solicitacao = SolicitacaoDeReserva(
            id=id_solicitacao or str(uuid.uuid4()),
            autor=id_membro,
            circulacao=self._circulacao,
            id_livro=id_livro,
            id_membro=id_membro,
        )
        return self._proteger(lambda: self._executor.submeter(solicitacao))

    def efetivar_emprestimo(self, id_livro: str, id_membro: str) -> Resultado:
        """f2. Operação de balcão: não passa pelo registro de
        solicitações, a atomicidade fica na fachada."""

        def caso_de_uso() -> Resultado:
            comprovante = self._circulacao.efetivar_emprestimo(id_livro, id_membro)
            return Resultado.ok(
                "empréstimo efetivado",
                id_emprestimo=comprovante.id_emprestimo,
                id_livro=comprovante.id_livro,
                id_membro=comprovante.id_membro,
                vencimento=comprovante.vencimento.isoformat(),
            )

        return self._proteger(caso_de_uso)

    def renovar(
        self, id_livro: str, autor: str = "", id_solicitacao: str | None = None
    ) -> Resultado:
        """f3, via Command (R6)."""
        solicitacao = SolicitacaoDeRenovacao(
            id=id_solicitacao or str(uuid.uuid4()),
            autor=autor,
            circulacao=self._circulacao,
            id_livro=id_livro,
        )
        return self._proteger(lambda: self._executor.submeter(solicitacao))

    def consultar(self, id_livro: str) -> Resultado:
        """f4."""

        def caso_de_uso() -> Resultado:
            dto = self._circulacao.consultar(id_livro)
            return Resultado.ok(
                "consulta realizada",
                id_livro=dto.id_livro,
                situacao=dto.situacao.name,
                vencimento=dto.vencimento.isoformat() if dto.vencimento else None,
                num_renovacoes=dto.num_renovacoes,
            )

        return self._proteger(caso_de_uso)

    def _proteger(self, caso_de_uso) -> Resultado:
        try:
            return caso_de_uso()
        except ErroDeDominio as erro:
            return Resultado.da_recusa(erro)  # REGRA ou NAO_ENCONTRADO, pelo tipo
        except ErroDePersistencia:
            # erro técnico: sem detalhes internos na fronteira (R4)
            _log.exception("falha técnica na circulação")
            return Resultado.erro_interno("erro interno de circulação")
