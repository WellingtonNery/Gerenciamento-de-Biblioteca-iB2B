"""R7 (Template Method): rotina única de cadastro."""

from biblioteca.cadastros.base import StatusCadastro
from biblioteca.cadastros.concretos import (
    CadastroDeLivro,
    CadastroDeMembro,
    CadastroDePessoa,
    DadosLivro,
    DadosMembro,
    DadosPessoa,
    RegistroDePessoas,
)
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria


def montar():
    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    livros = fabrica.criar_repositorio_livros(uow)
    membros = fabrica.criar_repositorio_membros(uow)
    pessoas = RegistroDePessoas()
    return {
        "uow": uow,
        "livros": livros,
        "membros": membros,
        "pessoas": pessoas,
        "cadastro_pessoa": CadastroDePessoa(pessoas),
        "cadastro_livro": CadastroDeLivro(livros),
        "cadastro_membro": CadastroDeMembro(membros, pessoas),
    }


def test_R07_inclusao_nova_percorre_a_rotina_completa():
    ambiente = montar()
    resultado = ambiente["cadastro_livro"].incluir(
        DadosLivro(id="l1", titulo="  Dom Casmurro ", autor="Machado de Assis")
    )
    assert resultado.status is StatusCadastro.CRIADO
    assert resultado.entidade.titulo == "Dom Casmurro"  # normalizado em criar()
    assert ambiente["livros"].buscar("l1") is not None  # armazenado


def test_R07_registro_existente_nao_revalida_nem_regrava():
    ambiente = montar()
    cadastro = ambiente["cadastro_livro"]
    cadastro.incluir(DadosLivro(id="l1", titulo="Dom Casmurro", autor="Machado"))

    # título agora INVÁLIDO: se validar() rodasse, seria recusado
    repetido = cadastro.incluir(DadosLivro(id="l1", titulo="", autor=""))
    assert repetido.status is StatusCadastro.EXISTENTE
    assert ambiente["livros"].buscar("l1").titulo == "Dom Casmurro"  # intacto


def test_R07_validacao_recusa_sem_gravar():
    ambiente = montar()
    resultado = ambiente["cadastro_livro"].incluir(
        DadosLivro(id="l2", titulo="   ", autor="Machado")
    )
    assert resultado.status is StatusCadastro.RECUSADO
    assert "título" in resultado.motivo
    assert ambiente["livros"].buscar("l2") is None


def test_R07_gancho_recusa_membro_sem_pessoa_cadastrada():
    """Cenário do enunciado (Figura 7.2, CPF 999): o gancho falha e
    criar/armazenar não são chamados."""
    ambiente = montar()
    resultado = ambiente["cadastro_membro"].incluir(
        DadosMembro(id="999", nome="Maria", email="maria@x.com")
    )
    assert resultado.status is StatusCadastro.RECUSADO
    assert "não cadastrada" in resultado.motivo
    assert ambiente["membros"].buscar("999") is None


def test_R07_gancho_satisfeito_cria_o_membro():
    ambiente = montar()
    ambiente["cadastro_pessoa"].incluir(DadosPessoa(id="p1", nome="Maria"))
    resultado = ambiente["cadastro_membro"].incluir(
        DadosMembro(id="p1", nome="Maria", email="maria@x.com")
    )
    assert resultado.status is StatusCadastro.CRIADO
    assert ambiente["membros"].buscar("p1") is not None


def test_R07_a_ordem_dos_passos_mora_somente_no_metodo_modelo():
    """incluir() é o mesmo objeto de código para todos os cadastros
    concretos (nenhum o sobrescreve)."""
    assert "incluir" not in CadastroDeLivro.__dict__
    assert "incluir" not in CadastroDeMembro.__dict__
    assert "incluir" not in CadastroDePessoa.__dict__
