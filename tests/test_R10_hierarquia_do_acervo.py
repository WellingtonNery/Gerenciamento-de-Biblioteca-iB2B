"""R10 (Composite): hierarquia do acervo com invariantes."""

import pytest

from biblioteca.dominio.modelos import Livro
from biblioteca.dominio.organizacao.componentes import (
    GrupoDoAcervo,
    HierarquiaInvalidaException,
    ItemDoAcervo,
    TipoDeGrupo,
)
from biblioteca.dominio.organizacao.organizador import OrganizadorDoAcervo


def montar_unidade():
    """Unidade com seção A (3 itens) e seção B (2 itens)."""
    unidade = GrupoDoAcervo("Unidade Centro", TipoDeGrupo.UNIDADE)
    secao_a = GrupoDoAcervo("Seção A", TipoDeGrupo.SECAO)
    secao_b = GrupoDoAcervo("Seção B", TipoDeGrupo.SECAO)
    unidade.adicionar(secao_a)
    unidade.adicionar(secao_b)
    itens = [ItemDoAcervo(f"L{n}") for n in range(1, 6)]
    for item in itens[:3]:
        secao_a.adicionar(item)
    for item in itens[3:]:
        secao_b.adicionar(item)
    return unidade, secao_a, secao_b, itens


def test_R10_contagem_recursiva_soma_3_mais_2():
    """Cenário do enunciado (Figura 10.2): 3 + 2 = 5, pela mesma
    chamada em grupo e em item."""
    unidade, secao_a, secao_b, _ = montar_unidade()
    assert unidade.contar_livros() == 5
    assert secao_a.contar_livros() == 3
    assert secao_b.contar_livros() == 2
    assert secao_a.filhos[0].contar_livros() == 1  # folha, mesma interface


def test_R10_listar_ids_concatena_na_ordem_da_arvore():
    unidade, _, _, _ = montar_unidade()
    assert unidade.listar_ids() == ["L1", "L2", "L3", "L4", "L5"]


def test_R10_mover_item_entre_secoes_mantem_o_total_e_nao_toca_o_livro():
    unidade, secao_a, secao_b, itens = montar_unidade()
    livro = Livro(id="L1", titulo="Dom Casmurro", autor="Machado de Assis")
    situacao_antes = livro.situacao()

    OrganizadorDoAcervo(unidade).mover(itens[0], secao_b)

    assert itens[0].pai is secao_b
    assert secao_a.contar_livros() == 2
    assert secao_b.contar_livros() == 3
    assert unidade.contar_livros() == 5
    assert livro.situacao() == situacao_antes  # o Livro não recebe mensagem


def test_R10_profundidade_sem_novas_classes():
    unidade, secao_a, _, _ = montar_unidade()
    subsecao = GrupoDoAcervo("Subseção A.1", TipoDeGrupo.SUBSECAO)
    secao_a.adicionar(subsecao)
    subsecao.adicionar(ItemDoAcervo("L6"))
    assert unidade.contar_livros() == 6
    assert subsecao.pai is secao_a


def test_R10_ciclo_recusado_sem_alterar_a_arvore():
    unidade, secao_a, _, _ = montar_unidade()
    subsecao = GrupoDoAcervo("Subseção A.1", TipoDeGrupo.SUBSECAO)
    secao_a.adicionar(subsecao)

    with pytest.raises(HierarquiaInvalidaException):
        subsecao.adicionar(unidade)  # ancestral: ciclo
    with pytest.raises(HierarquiaInvalidaException):
        secao_a.adicionar(secao_a)  # o próprio grupo

    assert unidade.contar_livros() == 5  # árvore intacta


def test_R10_componente_com_pai_recusado():
    """No máximo um grupo por item: adicionar exige órfão."""
    _, _, secao_b, itens = montar_unidade()
    with pytest.raises(HierarquiaInvalidaException):
        secao_b.adicionar(itens[0])  # ainda é filho da seção A


def test_R10_mover_com_destino_invalido_devolve_o_item_a_origem():
    unidade, secao_a, _, _ = montar_unidade()
    subsecao = GrupoDoAcervo("Subseção A.1", TipoDeGrupo.SUBSECAO)
    secao_a.adicionar(subsecao)

    organizador = OrganizadorDoAcervo(unidade)
    with pytest.raises(HierarquiaInvalidaException):
        organizador.mover(subsecao, subsecao)  # destino é o próprio grupo

    assert subsecao.pai is secao_a  # removido e devolvido à origem
    assert unidade.contar_livros() == 5


def test_R10_remocao_de_grupo_com_filhos_recusada():
    unidade, secao_a, _, _ = montar_unidade()
    with pytest.raises(HierarquiaInvalidaException):
        unidade.remover(secao_a)  # tem 3 itens

    for item in secao_a.filhos:
        secao_a.remover(item)
    unidade.remover(secao_a)  # vazio: permitido
    assert unidade.contar_livros() == 2


def test_R10_mesmo_livro_em_dois_grupos_e_recusado():
    """Enunciado: o grupo recusa livros que já pertencem a outro grupo,
    mesmo por um item diferente com o mesmo id de Livro."""
    unidade, _, secao_b, _ = montar_unidade()
    with pytest.raises(HierarquiaInvalidaException):
        secao_b.adicionar(ItemDoAcervo("L1"))  # L1 já está na seção A
    assert unidade.contar_livros() == 5  # contagem não duplicou


def test_R10_mover_continua_permitido_apos_a_regra_de_livro_unico():
    unidade, secao_a, secao_b, itens = montar_unidade()
    OrganizadorDoAcervo(unidade).mover(itens[0], secao_b)  # remove antes de adicionar
    assert unidade.listar_ids().count("L1") == 1
