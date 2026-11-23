"""Cadastros concretos (R7, papel ConcreteClass).

No modelo da disciplina os papéis são Livro, Pessoa, Estudante e
Atendente; aqui: Pessoa, Livro e Membro (o Membro faz o papel do
Estudante e exige a Pessoa previamente cadastrada, que é o caso de
uso do gancho). Os cadastros gravam pelos repositórios do R8.
"""

from __future__ import annotations

from dataclasses import dataclass

from biblioteca.cadastros.base import (
    CadastroBase,
    PessoaNaoCadastradaException,
    ValidacaoException,
)
from biblioteca.dominio.modelos import Livro, Membro
from biblioteca.persistencia.contratos import RepositorioLivros, RepositorioMembros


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
class Pessoa:
    id: str
    nome: str


class RegistroDePessoas:
    """Papel da interface iPessoa do modelo: responde existe(id)."""

    def __init__(self) -> None:
        self._pessoas: dict[str, Pessoa] = {}

    def existe(self, id_pessoa: str) -> bool:
        return id_pessoa in self._pessoas

    def buscar(self, id_pessoa: str) -> Pessoa | None:
        return self._pessoas.get(id_pessoa)

    def salvar(self, pessoa: Pessoa) -> None:
        self._pessoas[pessoa.id] = pessoa


class CadastroDePessoa(CadastroBase):
    """Gancho padrão (vazio): nada além da validação."""

    def __init__(self, pessoas: RegistroDePessoas) -> None:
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
    """Sobrescreve o gancho: exige a Pessoa previamente cadastrada,
    como Estudante/Atendente no modelo (Figura 7.2: CPF 999 falha em
    verificar_pre_requisitos e criar/armazenar não são chamados)."""

    def __init__(self, membros: RepositorioMembros, pessoas: RegistroDePessoas) -> None:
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
        if not self._pessoas.existe(dados.id):
            raise PessoaNaoCadastradaException(dados.id)

    def criar(self, dados: DadosMembro) -> Membro:
        return Membro(id=dados.id, nome=dados.nome.strip(), email=dados.email)

    def armazenar(self, entidade: Membro) -> None:
        self._membros.salvar(entidade)
