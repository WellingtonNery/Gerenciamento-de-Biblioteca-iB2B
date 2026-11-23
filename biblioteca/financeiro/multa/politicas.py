"""R2 Strategy: políticas de cálculo de multa.

Papéis GoF: PoliticaDeMulta (Strategy), MultaDiaria, MultaComTeto e
MultaComTolerancia (ConcreteStrategy). Fórmulas do material:
ORIGINAL d x 1,00; TETO min(d x 1,00; 20,00); TOLERANCIA
max(0; d - 2) x 1,00. Dinheiro é sempre Decimal com escala 2 e
arredondamento explícito; float é proibido no financeiro.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import ROUND_HALF_UP, Decimal

_DOIS_DIGITOS = Decimal("0.01")


def _escala2(valor: Decimal) -> Decimal:
    return valor.quantize(_DOIS_DIGITOS, rounding=ROUND_HALF_UP)


class PoliticaDeMulta(ABC):
    @abstractmethod
    def id(self) -> str: ...

    @abstractmethod
    def calcular(self, dias: int) -> Decimal:
        """dias = dias corridos inteiros de atraso (d >= 0); devolução
        antes do vencimento chega como 0 (defesa max(0, ...))."""


class MultaDiaria(PoliticaDeMulta):
    VALOR_DIA = Decimal("1.00")

    def id(self) -> str:
        return "ORIGINAL"

    def calcular(self, dias: int) -> Decimal:
        return _escala2(max(0, dias) * self.VALOR_DIA)


class MultaComTeto(PoliticaDeMulta):
    VALOR_DIA = Decimal("1.00")
    TETO = Decimal("20.00")

    def id(self) -> str:
        return "TETO"

    def calcular(self, dias: int) -> Decimal:
        return _escala2(min(max(0, dias) * self.VALOR_DIA, self.TETO))


class MultaComTolerancia(PoliticaDeMulta):
    VALOR_DIA = Decimal("1.00")
    TOLERANCIA_DIAS = 2

    def id(self) -> str:
        return "TOLERANCIA"

    def calcular(self, dias: int) -> Decimal:
        return _escala2(max(0, dias - self.TOLERANCIA_DIAS) * self.VALOR_DIA)
