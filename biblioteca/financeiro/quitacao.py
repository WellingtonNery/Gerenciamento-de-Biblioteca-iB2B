"""Quitação de cobranças (R3): a idempotência mora no serviço, não no
adaptador.

ServicoDeQuitacao localiza a cobrança por (banco, id_externo) e chama
quitar_se_aberta, uma atualização condicional atômica: devolve False
se a cobrança já estiver quitada, e a notificação repetida não gera
segunda quitação (Figura 3.3). Notificação de cobrança desconhecida é
registrada para conciliação manual, sem quitar nada.
"""

from __future__ import annotations

import threading

from biblioteca.financeiro.bancos.contratos import (
    Cobranca,
    ConfirmacaoPagamento,
    ReceptorDePagamento,
)


class RegistroDeCobrancas:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._cobrancas: dict[str, Cobranca] = {}
        self._quitadas: dict[str, str] = {}  # id_cobranca -> id_pagamento

    def registrar(self, cobranca: Cobranca) -> None:
        with self._lock:
            self._cobrancas[cobranca.id_cobranca] = cobranca

    def buscar(self, banco: str, id_externo: str) -> Cobranca | None:
        with self._lock:
            for cobranca in self._cobrancas.values():
                if cobranca.banco == banco and cobranca.id_externo == id_externo:
                    return cobranca
            return None

    def quitar_se_aberta(self, id_cobranca: str, id_pagamento: str) -> bool:
        """Atualização condicional atômica (no MySQL: UPDATE com
        WHERE quitada IS NULL)."""
        with self._lock:
            if id_cobranca in self._quitadas:
                return False
            self._quitadas[id_cobranca] = id_pagamento
            return True

    def esta_quitada(self, id_cobranca: str) -> bool:
        with self._lock:
            return id_cobranca in self._quitadas


class ServicoDeQuitacao(ReceptorDePagamento):
    def __init__(self, registro: RegistroDeCobrancas) -> None:
        self._registro = registro
        self.nao_conciliadas: list[ConfirmacaoPagamento] = []

    def confirmar(self, confirmacao: ConfirmacaoPagamento) -> None:
        cobranca = self._registro.buscar(confirmacao.banco, confirmacao.id_externo)
        if cobranca is None:
            self.nao_conciliadas.append(confirmacao)  # conciliação manual
            return
        self._registro.quitar_se_aberta(cobranca.id_cobranca, confirmacao.id_pagamento)
        # False = já quitada: respondemos sucesso mesmo assim, para o
        # banco parar de reenviar; nenhuma segunda quitação é gravada.
