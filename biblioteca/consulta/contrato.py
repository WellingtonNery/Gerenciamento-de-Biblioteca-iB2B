"""R9 Decorator: contrato da consulta pública ao catálogo.

MetadadosLivro carrega SÓ id e título: disponibilidade não passa pela
consulta nem pelo cache; quem decide reserva é a fonte autoritativa
(tratador + repositório + State, Figura 9.2).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class Criterio:
    termo: str

    def normalizado(self) -> str:
        """Chave canônica do cache: minúsculas e sem espaços nas pontas."""
        return self.termo.strip().lower()


@dataclass(frozen=True)
class MetadadosLivro:
    id: str
    titulo: str


class ConsultaAcervo(ABC):
    """Papel Component: um único contrato para a consulta básica e
    para qualquer combinação de decoradores."""

    @abstractmethod
    def buscar_metadados(self, criterio: Criterio) -> list[MetadadosLivro]: ...
