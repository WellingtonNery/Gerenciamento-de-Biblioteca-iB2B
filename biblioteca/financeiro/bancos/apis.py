"""APIs simuladas dos bancos A e B (R3, papel Adaptee).

São deliberadamente incompatíveis entre si e com o contrato do
Financeiro, como no enunciado: A trabalha com centavos inteiros e
"nosso número"; B trabalha com decimal e txid. Nenhuma conexão
externa: cada uma guarda seus títulos em memória.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from decimal import Decimal


@dataclass
class TituloA:
    nosso_numero: str
    cpf: str
    centavos: int
    status: str = "EM_ABERTO"  # vocabulário do banco A


class ApiBancoA:
    def __init__(self) -> None:
        self.titulos: dict[str, TituloA] = {}

    def gerar_titulo(self, cpf: str, centavos: int) -> TituloA:
        if not isinstance(centavos, int):
            raise TypeError("banco A só aceita centavos inteiros")
        titulo = TituloA(nosso_numero=f"A-{uuid.uuid4().hex[:10]}", cpf=cpf, centavos=centavos)
        self.titulos[titulo.nosso_numero] = titulo
        return titulo

    def consultar_titulo(self, nosso_numero: str) -> str:
        titulo = self.titulos.get(nosso_numero)
        return titulo.status if titulo else "INEXISTENTE"


@dataclass
class CobrancaB:
    txid: str
    documento: str
    valor: Decimal
    situacao: str = "ativa"  # vocabulário do banco B


class ApiBancoB:
    def __init__(self) -> None:
        self.cobrancas: dict[str, CobrancaB] = {}

    def abrir_cobranca(self, documento: str, valor_decimal: Decimal) -> CobrancaB:
        if not isinstance(valor_decimal, Decimal):
            raise TypeError("banco B só aceita valor decimal")
        cobranca = CobrancaB(txid=f"B-{uuid.uuid4().hex[:10]}", documento=documento, valor=valor_decimal)
        self.cobrancas[cobranca.txid] = cobranca
        return cobranca

    def status_cobranca(self, txid: str) -> str:
        cobranca = self.cobrancas.get(txid)
        return cobranca.situacao if cobranca else "nao_encontrada"
