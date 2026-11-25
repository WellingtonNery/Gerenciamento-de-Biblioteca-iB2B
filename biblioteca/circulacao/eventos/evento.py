"""EventoDevolucao (R5): objeto de valor imutável, modelo push.

Carrega tudo que os ouvintes precisam, inclusive o e-mail do membro
(o empréstimo ativo é encerrado na devolução, então eles não poderiam
consultá-lo depois). dias_atraso é em dias corridos, nunca negativo.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime, timezone


@dataclass(frozen=True)
class EventoDevolucao:
    id_devolucao: str
    id_livro: str
    id_membro: str
    vencimento: date
    devolvido_em: date
    email_membro: str = ""
    ocorrido_em: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def dias_atraso(self) -> int:
        return max(0, (self.devolvido_em - self.vencimento).days)
