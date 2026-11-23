"""Exceções da camada de persistência (R8)."""

from __future__ import annotations

from typing import Any


class ErroDePersistencia(Exception):
    """Base dos erros de infraestrutura de dados."""


class FamiliaIncompativelException(ErroDePersistencia):
    """Unidade de trabalho de outra família passada a uma fábrica ou
    repositório. Na prática o serviço só recebe objetos de uma fábrica;
    esta é a verificação de defesa."""

    def __init__(self, esperado: str, recebido: str) -> None:
        super().__init__(
            f"unidade de trabalho incompatível: esperado {esperado}, recebido {recebido}"
        )


class PerfilDesconhecidoException(ErroDePersistencia):
    """Perfil ausente ou desconhecido: a inicialização é interrompida
    em vez de escolher uma família por omissão."""

    def __init__(self, perfil: Any) -> None:
        super().__init__(f"perfil de persistência ausente ou desconhecido: {perfil!r}")
