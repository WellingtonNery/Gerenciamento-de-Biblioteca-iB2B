"""Ouvintes concretos da devolução (R5, papel ConcreteObserver).

Cada reação é uma classe registrada na montagem da aplicação; uma
nova reação não altera o TratadorDeDevolucao. Os colaboradores
(agenda, painel, serviço de e-mail) são simples e vivem aqui mesmo.
"""

from __future__ import annotations

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.circulacao.eventos.publicador import OuvinteDeDevolucao
from biblioteca.financeiro.multa.servico import ServicoDeMulta


class AgendaDeInspecao:
    def __init__(self) -> None:
        self.agendados: list[str] = []

    def agendar(self, id_livro: str) -> None:
        self.agendados.append(id_livro)


class PainelDeIndicadores:
    def __init__(self) -> None:
        self.devolucoes = 0
        self.atrasos: list[int] = []

    def registrar(self, atraso: int) -> None:
        self.devolucoes += 1
        self.atrasos.append(atraso)


class FalhaDeEnvioException(Exception):
    pass


class ServicoDeEmail:
    """Simulado: guarda os envios; pode ser configurado para falhar."""

    def __init__(self, fora_do_ar: bool = False) -> None:
        self.fora_do_ar = fora_do_ar
        self.enviados: list[tuple[str, str]] = []

    def enviar(self, destinatario: str, mensagem: str) -> None:
        if self.fora_do_ar:
            raise FalhaDeEnvioException("serviço de e-mail indisponível")
        self.enviados.append((destinatario, mensagem))


class OuvinteInspecao(OuvinteDeDevolucao):
    """A inspeção apenas é AGENDADA; o livro permanece DEVOLVIDO até a
    decisão registrada pela f6 (R1)."""

    def __init__(self, agenda: AgendaDeInspecao) -> None:
        self._agenda = agenda

    def ao_devolver(self, evento: EventoDevolucao) -> None:
        self._agenda.agendar(evento.id_livro)


class OuvinteMulta(OuvinteDeDevolucao):
    def __init__(self, financeiro: ServicoDeMulta) -> None:
        self._financeiro = financeiro

    def ao_devolver(self, evento: EventoDevolucao) -> None:
        if evento.dias_atraso() > 0:  # no prazo: nenhuma multa
            self._financeiro.gerar_multa(evento)


class OuvinteIndicadores(OuvinteDeDevolucao):
    def __init__(self, painel: PainelDeIndicadores) -> None:
        self._painel = painel

    def ao_devolver(self, evento: EventoDevolucao) -> None:
        self._painel.registrar(evento.dias_atraso())


class OuvinteEmail(OuvinteDeDevolucao):
    def __init__(self, email: ServicoDeEmail) -> None:
        self._email = email

    def ao_devolver(self, evento: EventoDevolucao) -> None:
        self._email.enviar(
            evento.id_membro,
            f"Devolução do livro {evento.id_livro} confirmada em {evento.devolvido_em}.",
        )
