"""Aplicação web (Flask): composition root + rotas finas.

create_app é o ÚNICO lugar que escolhe a família de persistência
(R8), monta a fachada (R4), o executor de solicitações (R6), as
reações à devolução (R5), o financeiro (R2 + R3) e a consulta
decorada (R9). As rotas recebem a requisição, chamam um tratador ou
cadastro e traduzem o Resultado em HTTP: nenhuma regra de domínio
aqui.

Resultado -> HTTP: sucesso 200; recusa com "não encontrado" 404;
qualquer outra recusa de regra 409.
"""

from __future__ import annotations

import os

from flask import Flask, jsonify, render_template_string, request

from biblioteca.cadastros.concretos import (
    CadastroDeLivro,
    CadastroDeMembro,
    CadastroDePessoa,
    DadosLivro,
    DadosMembro,
    DadosPessoa,
    RegistroDePessoas,
)
from biblioteca.cadastros.base import ResultadoCadastro, StatusCadastro
from biblioteca.circulacao.eventos.ouvintes import (
    AgendaDeInspecao,
    OuvinteEmail,
    OuvinteIndicadores,
    OuvinteInspecao,
    OuvinteMulta,
    PainelDeIndicadores,
    ServicoDeEmail,
)
from biblioteca.circulacao.eventos.publicador import PublicadorDeDevolucao
from biblioteca.circulacao.fachada import ServicoDeCirculacao
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
from biblioteca.circulacao.tratadores.devolucao import TratadorDeDevolucao
from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
from biblioteca.consulta.contrato import Criterio
from biblioteca.consulta.decoradores import DecoradorDeCache
from biblioteca.consulta.montador import ConfigConsulta, MontadorDeConsulta
from biblioteca.dominio.resultado import Resultado
from biblioteca.financeiro.bancos.adaptadores import AdaptadorBancoA, AdaptadorBancoB
from biblioteca.financeiro.bancos.apis import ApiBancoA, ApiBancoB
from biblioteca.financeiro.multa.selecao import (
    ConfiguracaoAdministrativa,
    PoliticaInexistenteException,
    SeletorDePolitica,
)
from biblioteca.financeiro.multa.servico import ServicoDeMulta, ServicoDeSimulacao
from biblioteca.financeiro.quitacao import RegistroDeCobrancas, ServicoDeQuitacao
from biblioteca.persistencia.configurador import ConfiguradorDePersistencia
from biblioteca.persistencia.familia_mysql import FabricaMySQL
from biblioteca.web.config import carregar_env
from biblioteca.web.pagina import PAGINA


def create_app(perfil: str | None = None) -> Flask:
    carregar_env()
    perfil = perfil or os.environ.get("PERFIL")

    # escolha ÚNICA da família (R8); perfil ausente interrompe aqui
    fabrica = ConfiguradorDePersistencia().fabrica_para(perfil)

    # R6: registro de solicitações da mesma família da persistência
    if isinstance(fabrica, FabricaMySQL):
        from biblioteca.circulacao.solicitacoes.registro_mysql import (
            RegistroDeSolicitacoesMySQL,
        )

        registro_solicitacoes = RegistroDeSolicitacoesMySQL()
    else:
        registro_solicitacoes = RegistroDeSolicitacoesEmMemoria()

    # R2 + R3: financeiro com o banco escolhido por configuração
    seletor = SeletorDePolitica()
    configuracao_multa = ConfiguracaoAdministrativa(seletor)
    registro_cobrancas = RegistroDeCobrancas()
    quitacao = ServicoDeQuitacao(registro_cobrancas)
    api_a, api_b = ApiBancoA(), ApiBancoB()
    adaptadores = {
        "A": AdaptadorBancoA(api_a, receptor=quitacao),
        "B": AdaptadorBancoB(api_b, receptor=quitacao),
    }
    banco = os.environ.get("BANCO", "A").upper()
    gateway = adaptadores.get(banco, adaptadores["A"])
    financeiro = ServicoDeMulta(configuracao_multa, gateway, registro_cobrancas)
    simulacao = ServicoDeSimulacao(seletor)

    # R5: reações registradas na montagem
    agenda = AgendaDeInspecao()
    painel = PainelDeIndicadores()
    email = ServicoDeEmail()
    publicador = PublicadorDeDevolucao()
    publicador.registrar(OuvinteInspecao(agenda))
    publicador.registrar(OuvinteMulta(financeiro))
    publicador.registrar(OuvinteIndicadores(painel))
    publicador.registrar(OuvinteEmail(email))

    # R4 + tratadores
    circulacao = ServicoDeCirculacao(fabrica)
    executor = ExecutorDeSolicitacoes(registro_solicitacoes)
    tratador_emprestimo = TratadorDeEmprestimo(circulacao, executor)
    tratador_devolucao = TratadorDeDevolucao(circulacao, publicador)

    # R9: consulta decorada conforme configuração da instalação
    montador = MontadorDeConsulta()
    consulta = montador.montar(
        fabrica,
        ConfigConsulta(
            com_medicao=os.environ.get("CONSULTA_MEDICAO", "1") != "0",
            com_cache=os.environ.get("CONSULTA_CACHE", "1") != "0",
            ttl_segundos=float(os.environ.get("CONSULTA_TTL", "60")),
        ),
    )

    # R7: cadastros (o de pessoas vive em memória, apoio do gancho)
    pessoas = RegistroDePessoas()

    app = Flask(__name__)

    # helpers

    def resposta(resultado: Resultado):
        corpo = {"sucesso": resultado.sucesso, "mensagem": resultado.mensagem}
        corpo.update(resultado.dados)
        if resultado.sucesso:
            return jsonify(corpo), 200
        return jsonify(corpo), 404 if "não encontrado" in resultado.mensagem else 409

    def resposta_cadastro(resultado: ResultadoCadastro):
        if resultado.status is StatusCadastro.RECUSADO:
            return jsonify({"status": "RECUSADO", "motivo": resultado.motivo}), 409
        codigo = 201 if resultado.status is StatusCadastro.CRIADO else 200
        return jsonify({"status": resultado.status.name}), codigo

    def com_uow(montar_cadastro, dados):
        """Cadastro por requisição: uma unidade de trabalho, commit no
        fim (recusa não grava nada, então o commit é inofensivo)."""
        uow = fabrica.criar_unidade_de_trabalho()
        try:
            resultado = montar_cadastro(uow).incluir(dados)
            uow.confirmar()
            return resultado
        except BaseException:
            uow.desfazer()
            raise

    corpo = lambda: request.get_json(force=True, silent=True) or {}

    # página de demonstração

    @app.get("/")
    def pagina():
        return render_template_string(PAGINA, perfil=perfil, banco=banco)

    # R7: cadastros

    @app.post("/pessoas")
    def criar_pessoa():
        d = corpo()
        return resposta_cadastro(
            CadastroDePessoa(pessoas).incluir(
                DadosPessoa(id=d.get("id", ""), nome=d.get("nome", ""))
            )
        )

    @app.post("/livros")
    def criar_livro():
        d = corpo()
        return resposta_cadastro(
            com_uow(
                lambda uow: CadastroDeLivro(fabrica.criar_repositorio_livros(uow)),
                DadosLivro(
                    id=d.get("id", ""), titulo=d.get("titulo", ""), autor=d.get("autor", "")
                ),
            )
        )

    @app.post("/membros")
    def criar_membro():
        d = corpo()
        return resposta_cadastro(
            com_uow(
                lambda uow: CadastroDeMembro(
                    fabrica.criar_repositorio_membros(uow), pessoas
                ),
                DadosMembro(
                    id=d.get("id", ""), nome=d.get("nome", ""), email=d.get("email", "")
                ),
            )
        )

    # f1 a f6: circulação

    @app.post("/livros/<id_livro>/reservar")
    def reservar(id_livro):
        d = corpo()
        return resposta(
            tratador_emprestimo.reservar(
                id_livro, d.get("id_membro", ""), d.get("id_solicitacao")
            )
        )

    @app.post("/livros/<id_livro>/emprestar")
    def emprestar(id_livro):
        return resposta(
            tratador_emprestimo.efetivar_emprestimo(id_livro, corpo().get("id_membro", ""))
        )

    @app.post("/livros/<id_livro>/renovar")
    def renovar(id_livro):
        d = corpo()
        return resposta(
            tratador_emprestimo.renovar(
                id_livro, d.get("id_membro", ""), d.get("id_solicitacao")
            )
        )

    @app.get("/livros/<id_livro>")
    def consultar(id_livro):
        return resposta(tratador_emprestimo.consultar(id_livro))

    @app.post("/livros/<id_livro>/devolver")
    def devolver(id_livro):
        return resposta(tratador_devolucao.registrar_devolucao(id_livro))

    @app.post("/livros/<id_livro>/inspecao")
    def inspecao(id_livro):
        return resposta(
            tratador_devolucao.registrar_inspecao(id_livro, corpo().get("laudo", ""))
        )

    # R9: consulta pública

    @app.get("/consulta")
    def consulta_publica():
        termo = request.args.get("termo", "")
        metadados = consulta.buscar_metadados(Criterio(termo))
        return jsonify([{"id": m.id, "titulo": m.titulo} for m in metadados])

    # R2: administração e simulação de multa

    @app.post("/admin/politica")
    def definir_politica():
        try:
            configuracao_multa.definir_politica(corpo().get("id", ""))
            return jsonify({"vigente": configuracao_multa.politica_vigente}), 200
        except PoliticaInexistenteException as erro:
            return jsonify({"erro": str(erro)}), 409

    @app.get("/admin/simulacao")
    def simular():
        dias = request.args.get("dias", default=0, type=int)
        valores = simulacao.simular(dias)
        return jsonify({politica: str(valor) for politica, valor in valores.items()})

    # observabilidade da demonstração

    @app.get("/metricas")
    def metricas():
        cache = _achar_cache(consulta)
        return jsonify(
            {
                "consultas_medidas": len(montador.metricas.duracoes),
                "cache_acertos": cache.acertos if cache else None,
                "cache_perdas": cache.perdas if cache else None,
                "devolucoes": painel.devolucoes,
                "atrasos": painel.atrasos,
                "inspecoes_agendadas": agenda.agendados,
                "emails_enviados": len(email.enviados),
                "multas": [
                    {"valor": str(m.valor), "politica": m.politica_aplicada}
                    for m in financeiro.multas
                ],
                "boletos_banco_A": len(api_a.titulos),
                "cobrancas_banco_B": len(api_b.cobrancas),
                "falhas_de_ouvinte": len(publicador.falhas),
            }
        )

    return app


def _achar_cache(consulta) -> DecoradorDeCache | None:
    atual = consulta
    while atual is not None:
        if isinstance(atual, DecoradorDeCache):
            return atual
        atual = getattr(atual, "_interno", None)
    return None
