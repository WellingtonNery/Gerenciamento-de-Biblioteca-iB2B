"""Aplicação web (Flask): composition root + rotas finas.

create_app é o ÚNICO lugar que escolhe implementações: a família de
persistência (R8), a fachada (R4), o executor de solicitações (R6),
as reações à devolução (R5), o financeiro (R2 + R3), a consulta
decorada (R9) e os tratadores. As rotas só leem a requisição, chamam
um tratador e traduzem o Resultado em HTTP: nenhuma regra de domínio
aqui.

Resultado -> HTTP, pelo código (nunca pelo texto da mensagem):
OK 200 (cadastro criado 201); NAO_ENCONTRADO 404; ERRO_INTERNO 500;
qualquer outra recusa de regra 409.

Se ADMIN_TOKEN estiver definido, as rotas /admin/* exigem o cabeçalho
X-Admin-Token com esse valor (sem ele, a demonstração fica aberta).
"""

from __future__ import annotations

import hmac
import os
from functools import wraps

from flask import Flask, jsonify, render_template_string, request

from biblioteca.administracao.tratador import TratadorDeAdministracao
from biblioteca.cadastros.tratador import TratadorDeCadastro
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
from biblioteca.circulacao.relogio import RelogioDaCirculacao
from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
from biblioteca.circulacao.tratadores.devolucao import TratadorDeDevolucao
from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
from biblioteca.consulta.montador import ConfigConsulta, MontadorDeConsulta
from biblioteca.consulta.tratador import TratadorDeConsulta
from biblioteca.dominio import resultado as codigos
from biblioteca.dominio.resultado import Resultado
from biblioteca.financeiro.bancos.adaptadores import AdaptadorBancoA, AdaptadorBancoB
from biblioteca.financeiro.bancos.apis import ApiBancoA, ApiBancoB
from biblioteca.financeiro.multa.ouvinte import OuvinteMulta
from biblioteca.financeiro.multa.selecao import ConfiguracaoAdministrativa, SeletorDePolitica
from biblioteca.financeiro.multa.servico import ServicoDeMulta, ServicoDeSimulacao
from biblioteca.financeiro.quitacao import RegistroDeCobrancas, ServicoDeQuitacao
from biblioteca.persistencia.configurador import ConfiguradorDePersistencia
from biblioteca.persistencia.familia_mysql import FabricaMySQL
from biblioteca.web.config import carregar_env, ler_escolha, ler_ligado, ler_numero
from biblioteca.web.pagina import PAGINA

_HTTP_POR_CODIGO = {
    codigos.OK: 200,
    codigos.NAO_ENCONTRADO: 404,
    codigos.ERRO_INTERNO: 500,
}


def create_app(perfil: str | None = None) -> Flask:
    carregar_env()
    perfil = perfil or os.environ.get("PERFIL")

    # escolha ÚNICA da família (R8); perfil ausente interrompe aqui
    fabrica = ConfiguradorDePersistencia().fabrica_para(perfil)

    # configuração validada na partida (fail fast)
    banco = ler_escolha("BANCO", {"A", "B"}, "A")
    config_consulta = ConfigConsulta(
        com_medicao=ler_ligado("CONSULTA_MEDICAO"),
        com_cache=ler_ligado("CONSULTA_CACHE"),
        ttl_segundos=ler_numero("CONSULTA_TTL", 60),
    )
    token_admin = os.environ.get("ADMIN_TOKEN", "").strip()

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
    financeiro = ServicoDeMulta(configuracao_multa, adaptadores[banco], registro_cobrancas)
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

    # R4 + R6: fachada com o relógio da aplicação, executor e tratadores
    relogio = RelogioDaCirculacao()
    circulacao = ServicoDeCirculacao(fabrica, hoje=relogio.hoje)
    executor = ExecutorDeSolicitacoes(registro_solicitacoes)
    tratador_emprestimo = TratadorDeEmprestimo(circulacao, executor)
    tratador_devolucao = TratadorDeDevolucao(circulacao, publicador)

    # R9: consulta decorada conforme configuração da instalação
    montador = MontadorDeConsulta()
    tratador_consulta = TratadorDeConsulta(montador.montar(fabrica, config_consulta))

    # R7: cadastros; livro novo invalida o cache da consulta
    tratador_cadastro = TratadorDeCadastro(
        fabrica,
        ao_mudar_catalogo=montador.cache.invalidar if montador.cache else None,
    )

    tratador_admin = TratadorDeAdministracao(
        configuracao_multa, simulacao, relogio, publicador
    )

    app = Flask(__name__)

    # helpers

    def resposta(resultado: Resultado, sucesso_http: int = 200):
        corpo = {"sucesso": resultado.sucesso, "mensagem": resultado.mensagem}
        corpo.update(resultado.dados)
        if resultado.sucesso:
            return jsonify(corpo), sucesso_http
        return jsonify(corpo), _HTTP_POR_CODIGO.get(resultado.codigo, 409)

    def resposta_cadastro(resultado: Resultado):
        if not resultado.sucesso:
            corpo = {"status": "RECUSADO", "motivo": resultado.mensagem}
            return jsonify(corpo), _HTTP_POR_CODIGO.get(resultado.codigo, 409)
        criado = resultado.dados.get("status") == "CRIADO"
        return jsonify({"status": resultado.dados["status"]}), 201 if criado else 200

    def so_admin(rota):
        """Controle de acesso no servidor para as rotas administrativas."""

        @wraps(rota)
        def protegida(*args, **kwargs):
            if token_admin and not hmac.compare_digest(
                request.headers.get("X-Admin-Token", ""), token_admin
            ):
                return jsonify({"sucesso": False, "mensagem": "acesso negado"}), 401
            return rota(*args, **kwargs)

        return protegida

    corpo = lambda: request.get_json(force=True, silent=True) or {}

    # página de demonstração

    @app.get("/")
    def pagina():
        return render_template_string(
            PAGINA, perfil=perfil, banco=banco, admin_protegido=bool(token_admin)
        )

    # R7: cadastros

    @app.post("/pessoas")
    def criar_pessoa():
        d = corpo()
        return resposta_cadastro(
            tratador_cadastro.incluir_pessoa(d.get("id", ""), d.get("nome", ""))
        )

    @app.post("/livros")
    def criar_livro():
        d = corpo()
        return resposta_cadastro(
            tratador_cadastro.incluir_livro(
                d.get("id", ""), d.get("titulo", ""), d.get("autor", "")
            )
        )

    @app.post("/membros")
    def criar_membro():
        d = corpo()
        return resposta_cadastro(
            tratador_cadastro.incluir_membro(
                d.get("id", ""), d.get("nome", ""), d.get("email", "")
            )
        )

    @app.post("/atendentes")
    def criar_atendente():
        d = corpo()
        return resposta_cadastro(
            tratador_cadastro.incluir_atendente(
                d.get("id", ""), d.get("nome", ""), d.get("matricula", "")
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
        resultado = tratador_consulta.buscar(request.args.get("termo", ""))
        if not resultado.sucesso:
            return resposta(resultado)
        return jsonify(resultado.dados["itens"])

    # administração: política de multa (R2), relógio da demonstração, reações (R5)

    @app.post("/admin/politica")
    @so_admin
    def definir_politica():
        return resposta(tratador_admin.definir_politica(corpo().get("id", "")))

    @app.get("/admin/simulacao")
    @so_admin
    def simular():
        dias = request.args.get("dias", default=0, type=int)
        return jsonify(tratador_admin.simular_multa(dias).dados["valores"])

    @app.post("/admin/relogio")
    @so_admin
    def ajustar_relogio():
        d = corpo()
        avancar = d.get("avancar_dias")
        try:
            avancar = int(avancar) if avancar not in (None, "") else None
        except (TypeError, ValueError):
            return jsonify({"sucesso": False, "mensagem": "avancar_dias deve ser inteiro"}), 400
        voltar = str(d.get("voltar_ao_normal", "")).lower() in ("1", "true", "sim")
        return resposta(tratador_admin.ajustar_relogio(avancar, voltar))

    @app.post("/admin/reprocessar-falhas")
    @so_admin
    def reprocessar_falhas():
        return resposta(tratador_admin.reprocessar_falhas())

    # observabilidade da demonstração (somente leitura de contadores)

    @app.get("/metricas")
    def metricas():
        cache = montador.cache
        return jsonify(
            {
                "hoje_da_circulacao": relogio.hoje().isoformat(),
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
