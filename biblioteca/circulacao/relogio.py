"""Relógio da circulação: a fonte da data de "hoje".

A fachada (R4) recebe o relógio pelo construtor em vez de chamar
date.today() direto. Na operação normal ele devolve a data do sistema;
na demonstração, o administrador pode adiantá-lo (por exemplo, 33
dias) para mostrar pela interface uma devolução atrasada e a multa,
como pede o item 2 da demonstração do enunciado. Nenhuma regra de
prazo ou de multa muda: só a data que entra nelas.
"""

from __future__ import annotations

import threading
from datetime import date, timedelta


class RelogioDaCirculacao:
    def __init__(self, deslocamento_dias: int = 0) -> None:
        self._deslocamento = deslocamento_dias
        self._lock = threading.Lock()

    def hoje(self) -> date:
        with self._lock:
            return date.today() + timedelta(days=self._deslocamento)

    def avancar(self, dias: int) -> None:
        """Adianta (ou atrasa, com valor negativo) o relógio."""
        with self._lock:
            self._deslocamento += dias

    def voltar_ao_normal(self) -> None:
        with self._lock:
            self._deslocamento = 0

    @property
    def deslocamento_dias(self) -> int:
        with self._lock:
            return self._deslocamento
