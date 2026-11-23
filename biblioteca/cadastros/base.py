"""R7 Template Method: rotina comum para cadastros.

Papéis GoF: CadastroBase (AbstractClass) com o método-modelo
incluir(d), marcado @final; buscar_existente, validar, criar e
armazenar (operações primitivas abstratas); verificar_pre_requisitos
(gancho, vazio por padrão). O Python não impede sobrescrita como o
final do Java: @typing.final é verificado por ferramentas (mypy) e é
um combinado de projeto.

Ordem fixa do material (página 33): buscar existente (devolve
EXISTENTE sem revalidar), validar, verificar pré-requisitos, criar,
armazenar, apresentar. Falha de validação ou de pré-requisito vira
ResultadoCadastro(RECUSADO, motivo) e NADA é gravado.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum, auto
from typing import Any, final

from biblioteca.dominio.excecoes import ErroDeDominio


class StatusCadastro(Enum):
    CRIADO = auto()
    EXISTENTE = auto()
    RECUSADO = auto()


@dataclass(frozen=True)
class ResultadoCadastro:
    status: StatusCadastro
    entidade: Any | None = None
    motivo: str | None = None


class ValidacaoException(ErroDeDominio):
    pass


class PessoaNaoCadastradaException(ErroDeDominio):
    def __init__(self, id_pessoa: str) -> None:
        super().__init__(f"pessoa não cadastrada: {id_pessoa}")


class CadastroBase(ABC):
    @final
    def incluir(self, dados: Any) -> ResultadoCadastro:
        """Método-modelo: a ordem dos passos mora SOMENTE aqui."""
        existente = self.buscar_existente(dados)
        if existente is not None:
            return self._apresentar(existente, novo=False)
        try:
            self.validar(dados)                   # pode lançar ValidacaoException
            self.verificar_pre_requisitos(dados)  # gancho
        except ErroDeDominio as erro:
            # criar/armazenar não são chamados: nenhuma gravação parcial
            return ResultadoCadastro(StatusCadastro.RECUSADO, motivo=str(erro))
        novo = self.criar(dados)
        self.armazenar(novo)
        return self._apresentar(novo, novo=True)

    # Operações primitivas: cada cadastro concentra só o que lhe é próprio.

    @abstractmethod
    def buscar_existente(self, dados: Any) -> Any | None: ...

    @abstractmethod
    def validar(self, dados: Any) -> None: ...

    @abstractmethod
    def criar(self, dados: Any) -> Any: ...

    @abstractmethod
    def armazenar(self, entidade: Any) -> None: ...

    # Gancho: vazio por padrão; sobrescrito por quem exige pré-requisito.

    def verificar_pre_requisitos(self, dados: Any) -> None:
        return None

    def _apresentar(self, entidade: Any, novo: bool) -> ResultadoCadastro:
        """Nunca monta dados de um papel inexistente: só chega aqui
        entidade encontrada ou recém-criada."""
        status = StatusCadastro.CRIADO if novo else StatusCadastro.EXISTENTE
        return ResultadoCadastro(status, entidade=entidade)
