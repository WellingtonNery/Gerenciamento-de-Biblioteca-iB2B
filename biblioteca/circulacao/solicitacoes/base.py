"""R6 Command: solicitação de circulação como objeto.

Papel GoF Command: SolicitacaoDeCirculacao declara executar(); as
subclasses concretas guardam os parâmetros e chamam o receptor
(ICirculacao, R4). Não há operação desfazer: a entrega física de um
livro não é revertida por software.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime, timezone

from biblioteca.circulacao.fachada import ICirculacao
from biblioteca.dominio.resultado import Resultado


class SolicitacaoDeCirculacao(ABC):
    """id, autor e criada_em são somente leitura; o id vem do cliente
    (UUID) para que um reenvio carregue o MESMO id."""

    def __init__(self, id: str, autor: str, circulacao: ICirculacao) -> None:
        self._id = id
        self._autor = autor
        self._criada_em = datetime.now(timezone.utc)
        self._circulacao = circulacao

    @property
    def id(self) -> str:
        return self._id

    @property
    def autor(self) -> str:
        return self._autor

    @property
    def criada_em(self) -> datetime:
        return self._criada_em

    @abstractmethod
    def executar(self) -> Resultado:
        """Aplica a regra chamando o receptor; as regras de domínio
        continuam no Livro (R1), nunca aqui."""
