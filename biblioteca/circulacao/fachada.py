"""R4 Facade: entrada única para as operações de circulação.

Papéis GoF:
- Facade: ICirculacao (contrato) / ServicoDeCirculacao
- Classes do subsistema: Livro (State, R1) e os repositórios da
  família de persistência (R8), que fazem o papel de Acervo,
  Relacionamento e Movimentacao do modelo da disciplina
- Clientes: os tratadores (que expõem f1 a f6 e delegam ao contrato)

Cada operação é atômica: abre uma unidade de trabalho, valida, muda
o estado do Livro, grava e confirma; qualquer recusa de regra leva a
desfazer() e nada é gravado.

A data de "hoje" vem de um relógio injetado (padrão: data do
sistema), e não de date.today() espalhado pelo código: é o que
permite à demonstração simular uma devolução atrasada.
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from datetime import date
from typing import Callable

from biblioteca.circulacao.comprovantes import (
    ComprovanteDevolucao,
    ComprovanteEmprestimo,
    ComprovanteRenovacao,
    ComprovanteReserva,
    SituacaoDTO,
)
from biblioteca.circulacao.excecoes import (
    LivroNaoEncontradoException,
    MembroNaoEncontradoException,
)
from biblioteca.dominio.modelos import Emprestimo, Livro
from biblioteca.persistencia.contratos import FabricaDePersistencia, desfazer_em_seguranca


class ICirculacao(ABC):
    """Contrato da circulação (iCirculacao no UML). A web e os
    tratadores dependem apenas dele."""

    @abstractmethod
    def reservar(self, id_livro: str, id_membro: str) -> ComprovanteReserva: ...

    @abstractmethod
    def efetivar_emprestimo(
        self, id_livro: str, id_membro: str
    ) -> ComprovanteEmprestimo: ...

    @abstractmethod
    def renovar(self, id_livro: str) -> ComprovanteRenovacao: ...

    @abstractmethod
    def consultar(self, id_livro: str) -> SituacaoDTO: ...

    @abstractmethod
    def devolver(self, id_livro: str) -> ComprovanteDevolucao: ...

    @abstractmethod
    def registrar_inspecao(self, id_livro: str, laudo: str) -> None: ...


class ServicoDeCirculacao(ICirculacao):
    def __init__(
        self,
        fabrica: FabricaDePersistencia,
        hoje: Callable[[], date] = date.today,
    ) -> None:
        # A fábrica chega pronta do composition root (R8): o serviço
        # não sabe nem decide qual família de persistência está em uso.
        self._fabrica = fabrica
        self._hoje = hoje

    # Operações de caso de uso

    def reservar(self, id_livro: str, id_membro: str) -> ComprovanteReserva:
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            membro = self._membro(uow, id_membro)
            livro.reservar(membro)  # regra no State (R1)
            self._fabrica.criar_repositorio_livros(uow).salvar(livro)
            uow.confirmar()
            return ComprovanteReserva(id_livro=livro.id, id_membro=membro.id)
        except BaseException:
            desfazer_em_seguranca(uow)  # não mascara o erro original
            raise

    def efetivar_emprestimo(
        self, id_livro: str, id_membro: str
    ) -> ComprovanteEmprestimo:
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            membro = self._membro(uow, id_membro)
            hoje = self._hoje()
            # RESERVADO -> EMPRESTADO (R1): valida a reserva, remove a
            # reserva ativa e registra o tomador, tudo dentro do State
            livro.emprestar(membro, hoje)
            emprestimo = Emprestimo.novo(
                id=str(uuid.uuid4()),
                id_livro=livro.id,
                id_membro=membro.id,
                retirada=hoje,
            )
            self._fabrica.criar_repositorio_movimentacao(uow).registrar(emprestimo)
            self._fabrica.criar_repositorio_livros(uow).salvar(livro)
            uow.confirmar()  # livro e movimentação no mesmo COMMIT (R8)
            assert livro.vencimento is not None
            return ComprovanteEmprestimo(
                id_emprestimo=emprestimo.id,
                id_livro=livro.id,
                id_membro=membro.id,
                vencimento=livro.vencimento,
            )
        except BaseException:
            desfazer_em_seguranca(uow)  # não mascara o erro original
            raise

    def renovar(self, id_livro: str) -> ComprovanteRenovacao:
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            livro.renovar()  # guarda numRenovacoes < 2 no State (R1)
            self._fabrica.criar_repositorio_livros(uow).salvar(livro)
            uow.confirmar()
            assert livro.vencimento is not None
            return ComprovanteRenovacao(
                id_livro=livro.id,
                novo_vencimento=livro.vencimento,
                num_renovacoes=livro.num_renovacoes,
            )
        except BaseException:
            desfazer_em_seguranca(uow)  # não mascara o erro original
            raise

    def consultar(self, id_livro: str) -> SituacaoDTO:
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            return SituacaoDTO(
                id_livro=livro.id,
                situacao=livro.situacao(),
                vencimento=livro.vencimento,
                num_renovacoes=livro.num_renovacoes,
            )
        finally:
            uow.desfazer()  # leitura: nada a confirmar

    def devolver(self, id_livro: str) -> ComprovanteDevolucao:
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            vencimento = livro.vencimento
            tomador = livro.tomador
            livro.devolver()  # EMPRESTADO/RENOVADO -> DEVOLVIDO (R1)
            self._fabrica.criar_repositorio_livros(uow).salvar(livro)
            uow.confirmar()
            assert vencimento is not None and tomador is not None
            return ComprovanteDevolucao(
                id_livro=livro.id,
                id_membro=tomador.id,
                email_membro=tomador.email,
                vencimento=vencimento,
                devolvido_em=self._hoje(),
            )
        except BaseException:
            desfazer_em_seguranca(uow)  # não mascara o erro original
            raise

    def registrar_inspecao(self, id_livro: str, laudo: str) -> None:
        """laudo: 'aprovado' volta o livro ao acervo; 'reparo' envia
        para reparo; 'irrecuperavel' só vale para livro em reparo."""
        uow = self._fabrica.criar_unidade_de_trabalho()
        try:
            livro = self._livro(uow, id_livro)
            if laudo == "aprovado":
                livro.aprovar_inspecao()
            elif laudo == "reparo":
                livro.enviar_para_reparo()
            elif laudo == "reparo_concluido":
                livro.concluir_reparo()
            elif laudo == "irrecuperavel":
                livro.registrar_laudo_irrecuperavel()
            else:
                raise ValueError(f"laudo desconhecido: {laudo!r}")
            self._fabrica.criar_repositorio_livros(uow).salvar(livro)
            uow.confirmar()
        except BaseException:
            desfazer_em_seguranca(uow)  # não mascara o erro original
            raise

    # Buscas com recusa clara

    def _livro(self, uow, id_livro: str) -> Livro:
        livro = self._fabrica.criar_repositorio_livros(uow).buscar(id_livro)
        if livro is None:
            raise LivroNaoEncontradoException(id_livro)
        return livro

    def _membro(self, uow, id_membro: str):
        membro = self._fabrica.criar_repositorio_membros(uow).buscar(id_membro)
        if membro is None:
            raise MembroNaoEncontradoException(id_membro)
        return membro
