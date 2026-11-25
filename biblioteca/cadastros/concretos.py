"""Cadastros concretos (R7, papel ConcreteClass).

No modelo da disciplina os papéis são Livro, Pessoa, Estudante e
Atendente; aqui: Livro, Pessoa, Membro (o papel do Estudante) e
Atendente. Membro e Atendente sobrescrevem o gancho e exigem a Pessoa
previamente cadastrada. Todos gravam pelos repositórios da família
de persistência (R8), dentro da unidade de trabalho de quem os chama.
"""

from __future__ import annotations

from dataclasses import dataclass

from biblioteca.cadastros.base import (
    CadastroBase,
    PessoaNaoCadastradaException,
    ValidacaoException,
)
from biblioteca.dominio.modelos import Atendente, Livro, Membro, Pessoa
from biblioteca.persistencia.contratos import (
    RepositorioAtendentes,
    RepositorioLivros,
    RepositorioMembros,
    RepositorioPessoas,
)


# dados de entrada (DTOs da fronteira de cadastro)


@dataclass(frozen=True)
class DadosPessoa:
    id: str
    nome: str


@dataclass(frozen=True)
class DadosLivro:
    id: str
    titulo: str
    autor: str


@dataclass(frozen=True)
class DadosMembro:
    id: str
    nome: str
    email: str


@dataclass(frozen=True)
class DadosAtendente:
    id: str
    nome: str
    matricula: str


class CadastroDePessoa(CadastroBase):
    """Gancho padrão (vazio): nada além da validação."""

    def __init__(self, pessoas: RepositorioPessoas) -> None:
        self._pessoas = pessoas

    def buscar_existente(self, dados: DadosPessoa) -> Pessoa | None:
        return self._pessoas.buscar(dados.id)

    def validar(self, dados: DadosPessoa) -> None:
        if not dados.id or not dados.nome.strip():
            raise ValidacaoException("pessoa exige id e nome")

    def criar(self, dados: DadosPessoa) -> Pessoa:
        return Pessoa(id=dados.id, nome=dados.nome.strip())

    def armazenar(self, entidade: Pessoa) -> None:
        self._pessoas.salvar(entidade)


class CadastroDeLivro(CadastroBase):
    def __init__(self, livros: RepositorioLivros) -> None:
        self._livros = livros

    def buscar_existente(self, dados: DadosLivro) -> Livro | None:
        return self._livros.buscar(dados.id)

    def validar(self, dados: DadosLivro) -> None:
        if not dados.id or not dados.titulo.strip() or not dados.autor.strip():
            raise ValidacaoException("livro exige id, título e autor")

    def criar(self, dados: DadosLivro) -> Livro:
        return Livro(id=dados.id, titulo=dados.titulo.strip(), autor=dados.autor.strip())

    def armazenar(self, entidade: Livro) -> None:
        self._livros.salvar(entidade)


class CadastroDeMembro(CadastroBase):
    """Sobrescreve o gancho: exige a Pessoa previamente cadastrada
    (Figura 7.2: CPF 999 falha em verificar_pre_requisitos e
    criar/armazenar não são chamados)."""

    def __init__(self, membros: RepositorioMembros, pessoas: RepositorioPessoas) -> None:
        self._membros = membros
        self._pessoas = pessoas

    def buscar_existente(self, dados: DadosMembro) -> Membro | None:
        return self._membros.buscar(dados.id)

    def validar(self, dados: DadosMembro) -> None:
        if not dados.id or not dados.nome.strip():
            raise ValidacaoException("membro exige id e nome")
        if "@" not in dados.email:
            raise ValidacaoException("e-mail inválido")

    def verificar_pre_requisitos(self, dados: DadosMembro) -> None:
        if self._pessoas.buscar(dados.id) is None:
            raise PessoaNaoCadastradaException(dados.id)

    def criar(self, dados: DadosMembro) -> Membro:
        return Membro(id=dados.id, nome=dados.nome.strip(), email=dados.email)

    def armazenar(self, entidade: Membro) -> None:
        self._membros.salvar(entidade)


class CadastroDeAtendente(CadastroBase):
    """Mesmo gancho do Membro: o Atendente também é uma Pessoa."""

    def __init__(
        self, atendentes: RepositorioAtendentes, pessoas: RepositorioPessoas
    ) -> None:
        self._atendentes = atendentes
        self._pessoas = pessoas

    def buscar_existente(self, dados: DadosAtendente) -> Atendente | None:
        return self._atendentes.buscar(dados.id)

    def validar(self, dados: DadosAtendente) -> None:
        if not dados.id or not dados.nome.strip() or not dados.matricula.strip():
            raise ValidacaoException("atendente exige id, nome e matrícula")

    def verificar_pre_requisitos(self, dados: DadosAtendente) -> None:
        if self._pessoas.buscar(dados.id) is None:
            raise PessoaNaoCadastradaException(dados.id)

    def criar(self, dados: DadosAtendente) -> Atendente:
        return Atendente(
            id=dados.id, nome=dados.nome.strip(), matricula=dados.matricula.strip()
        )

    def armazenar(self, entidade: Atendente) -> None:
        self._atendentes.salvar(entidade)
