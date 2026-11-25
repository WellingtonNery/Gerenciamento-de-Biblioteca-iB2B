"""R5 (Observer): reações independentes à devolução."""

from datetime import date
from decimal import Decimal

from biblioteca.circulacao.eventos.evento import EventoDevolucao
from biblioteca.circulacao.eventos.ouvintes import (
    AgendaDeInspecao,
    OuvinteEmail,
    OuvinteIndicadores,
    OuvinteInspecao,
    PainelDeIndicadores,
    ServicoDeEmail,
)
from biblioteca.circulacao.eventos.publicador import PublicadorDeDevolucao
from biblioteca.circulacao.fachada import ServicoDeCirculacao
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
from biblioteca.circulacao.tratadores.devolucao import TratadorDeDevolucao
from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
from biblioteca.dominio.modelos import Livro, Membro
from biblioteca.dominio.situacao import Situacao
from biblioteca.financeiro.bancos.adaptadores import AdaptadorBancoA
from biblioteca.financeiro.bancos.apis import ApiBancoA
from biblioteca.financeiro.multa.ouvinte import OuvinteMulta
from biblioteca.financeiro.multa.selecao import ConfiguracaoAdministrativa, SeletorDePolitica
from biblioteca.financeiro.multa.servico import ServicoDeMulta


def montar_reacoes(email_fora_do_ar: bool = False) -> dict:
    """Montagem da aplicação (R5): os ouvintes são registrados aqui,
    nunca dentro do tratador."""
    agenda = AgendaDeInspecao()
    painel = PainelDeIndicadores()
    email = ServicoDeEmail(fora_do_ar=email_fora_do_ar)
    api_a = ApiBancoA()
    financeiro = ServicoDeMulta(
        ConfiguracaoAdministrativa(SeletorDePolitica()), AdaptadorBancoA(api_a)
    )

    publicador = PublicadorDeDevolucao()
    publicador.registrar(OuvinteInspecao(agenda))
    publicador.registrar(OuvinteMulta(financeiro))
    publicador.registrar(OuvinteIndicadores(painel))
    publicador.registrar(OuvinteEmail(email))
    return {
        "publicador": publicador,
        "agenda": agenda,
        "painel": painel,
        "email": email,
        "financeiro": financeiro,
        "api_a": api_a,
    }


def evento_de_atraso(dias: int) -> EventoDevolucao:
    from datetime import timedelta

    return EventoDevolucao(
        id_devolucao="d1",
        id_livro="l7",
        id_membro="12345678900",
        vencimento=date(2026, 11, 10),
        devolvido_em=date(2026, 11, 10) + timedelta(days=dias),
        email_membro="estudante@biblioteca.example",
    )


def test_R05_devolucao_com_3_dias_de_atraso_dispara_as_quatro_reacoes():
    """Cenário do enunciado (Figura 5.3): vencimento 10/11 e devolução
    13/11: inspeção agendada, multa de R$ 3,00 emitida, indicadores
    atualizados e e-mail enviado."""
    reacoes = montar_reacoes()
    reacoes["publicador"].publicar(evento_de_atraso(3))

    assert reacoes["agenda"].agendados == ["l7"]
    assert reacoes["financeiro"].multas[0].valor == Decimal("3.00")
    assert len(reacoes["api_a"].titulos) == 1  # boleto emitido via R3
    assert reacoes["painel"].atrasos == [3]
    assert len(reacoes["email"].enviados) == 1


def test_R05_devolucao_no_prazo_nao_gera_multa():
    reacoes = montar_reacoes()
    reacoes["publicador"].publicar(evento_de_atraso(0))
    assert reacoes["financeiro"].multas == []
    assert reacoes["painel"].atrasos == [0]  # as demais reações ocorrem


def test_R05_falha_do_email_nao_desfaz_nada_e_vai_para_fila_de_reenvio():
    reacoes = montar_reacoes(email_fora_do_ar=True)
    reacoes["publicador"].publicar(evento_de_atraso(3))

    falhas = reacoes["publicador"].falhas
    assert len(falhas) == 1
    assert isinstance(falhas[0].ouvinte, OuvinteEmail)
    # os demais ouvintes foram notificados normalmente
    assert reacoes["agenda"].agendados == ["l7"]
    assert len(reacoes["financeiro"].multas) == 1


def test_R05_nova_reacao_e_so_registrar_outro_ouvinte():
    """Acoplamento: o tratador não muda para ganhar uma reação nova."""
    recebidos = []

    class OuvinteAuditoria:
        def ao_devolver(self, evento):
            recebidos.append(evento.id_devolucao)

    reacoes = montar_reacoes()
    reacoes["publicador"].registrar(OuvinteAuditoria())
    reacoes["publicador"].publicar(evento_de_atraso(1))
    assert recebidos == ["d1"]


def test_R05_tratador_publica_evento_depois_da_devolucao_confirmada():
    """Integração f5: a devolução real (fachada R4 + State R1) publica
    o evento com os dados do comprovante; livro fica DEVOLVIDO."""
    from biblioteca.persistencia.familia_memoria import FabricaEmMemoria

    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis")
    )
    fabrica.criar_repositorio_membros(uow).salvar(
        Membro(id="m1", nome="Ana", email="ana@biblioteca.example")
    )
    uow.confirmar()

    circulacao = ServicoDeCirculacao(fabrica)
    emprestimo = TratadorDeEmprestimo(
        circulacao, ExecutorDeSolicitacoes(RegistroDeSolicitacoesEmMemoria())
    )
    reacoes = montar_reacoes()
    devolucao = TratadorDeDevolucao(circulacao, publicador=reacoes["publicador"])

    emprestimo.reservar("l1", "m1")
    emprestimo.efetivar_emprestimo("l1", "m1")
    assert devolucao.registrar_devolucao("l1").sucesso

    assert reacoes["painel"].devolucoes == 1
    assert reacoes["agenda"].agendados == ["l1"]
    assert reacoes["financeiro"].multas == []  # devolvido no prazo
    uow = fabrica.criar_unidade_de_trabalho()
    livro = fabrica.criar_repositorio_livros(uow).buscar("l1")
    assert livro.situacao() == Situacao.DEVOLVIDO  # inspeção só agendada


def test_R05_devolucao_recusada_nao_publica_evento():
    from biblioteca.persistencia.familia_memoria import FabricaEmMemoria

    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    fabrica.criar_repositorio_livros(uow).salvar(
        Livro(id="l1", titulo="Dom Casmurro", autor="Machado de Assis")
    )
    uow.confirmar()

    reacoes = montar_reacoes()
    devolucao = TratadorDeDevolucao(
        ServicoDeCirculacao(fabrica), publicador=reacoes["publicador"]
    )

    retorno = devolucao.registrar_devolucao("l1")  # livro está LIVRE
    assert not retorno.sucesso
    assert reacoes["painel"].devolucoes == 0  # nenhum ouvinte notificado


def test_R05_email_vai_para_o_endereco_do_evento_e_falha_pode_ser_reprocessada():
    reacoes = montar_reacoes(email_fora_do_ar=True)
    reacoes["publicador"].publicar(evento_de_atraso(0))
    assert len(reacoes["publicador"].falhas) == 1

    reacoes["email"].fora_do_ar = False  # serviço voltou
    assert reacoes["publicador"].reprocessar_falhas() == 1
    assert reacoes["publicador"].falhas == []
    destinatario, _ = reacoes["email"].enviados[0]
    assert destinatario == "estudante@biblioteca.example"  # não o id
