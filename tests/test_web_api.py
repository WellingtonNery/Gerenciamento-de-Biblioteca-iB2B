"""Interface web (Flask): rotas finas sobre os tratadores.

Roda com o perfil TESTE (família em memória do R8): o mesmo
composition root da produção, só trocando a fábrica.
"""

import pytest

flask = pytest.importorskip("flask", reason="flask não instalado")

from biblioteca.persistencia.excecoes import PerfilDesconhecidoException
from biblioteca.web.app import create_app


@pytest.fixture
def cliente():
    return create_app(perfil="TESTE").test_client()


def preparar_catalogo(cliente):
    assert cliente.post("/pessoas", json={"id": "p1", "nome": "Ana"}).status_code == 201
    assert (
        cliente.post(
            "/membros", json={"id": "p1", "nome": "Ana", "email": "ana@x.com"}
        ).status_code
        == 201
    )
    assert (
        cliente.post(
            "/livros",
            json={"id": "l1", "titulo": "Dom Casmurro", "autor": "Machado de Assis"},
        ).status_code
        == 201
    )


def test_web_fluxo_completo_de_circulacao(cliente):
    preparar_catalogo(cliente)

    assert cliente.post("/livros/l1/reservar", json={"id_membro": "p1"}).status_code == 200
    assert cliente.post("/livros/l1/emprestar", json={"id_membro": "p1"}).status_code == 200
    assert cliente.post("/livros/l1/renovar", json={}).status_code == 200
    assert cliente.post("/livros/l1/devolver", json={}).status_code == 200
    assert (
        cliente.post("/livros/l1/inspecao", json={"laudo": "aprovado"}).status_code == 200
    )

    consulta = cliente.get("/livros/l1")
    assert consulta.status_code == 200
    assert consulta.get_json()["situacao"] == "LIVRE"

    metricas = cliente.get("/metricas").get_json()
    assert metricas["devolucoes"] == 1
    assert metricas["inspecoes_agendadas"] == ["l1"]
    assert metricas["emails_enviados"] == 1
    assert metricas["multas"] == []  # devolvido no prazo


def test_web_recusa_de_regra_vira_409(cliente):
    preparar_catalogo(cliente)
    cliente.post("/livros/l1/reservar", json={"id_membro": "p1"})
    cliente.post("/livros/l1/emprestar", json={"id_membro": "p1"})
    cliente.post("/livros/l1/renovar", json={})
    cliente.post("/livros/l1/renovar", json={})

    terceira = cliente.post("/livros/l1/renovar", json={})
    assert terceira.status_code == 409
    assert not terceira.get_json()["sucesso"]


def test_web_livro_inexistente_vira_404(cliente):
    assert cliente.get("/livros/fantasma").status_code == 404


def test_web_reenvio_idempotente_pela_rota(cliente):
    preparar_catalogo(cliente)
    cliente.post("/livros/l1/reservar", json={"id_membro": "p1"})
    cliente.post("/livros/l1/emprestar", json={"id_membro": "p1"})

    corpo = {"id_solicitacao": "S42"}
    primeira = cliente.post("/livros/l1/renovar", json=corpo).get_json()
    reenvio = cliente.post("/livros/l1/renovar", json=corpo).get_json()
    assert primeira == reenvio
    assert cliente.get("/livros/l1").get_json()["num_renovacoes"] == 1


def test_web_consulta_decorada_e_metricas(cliente):
    preparar_catalogo(cliente)
    assert cliente.get("/consulta?termo=dom").get_json() == [
        {"id": "l1", "titulo": "Dom Casmurro"}
    ]
    cliente.get("/consulta?termo=dom")

    metricas = cliente.get("/metricas").get_json()
    assert metricas["consultas_medidas"] == 2
    assert metricas["cache_acertos"] == 1
    assert metricas["cache_perdas"] == 1


def test_web_cadastro_recusado_e_admin_de_multa(cliente):
    sem_pessoa = cliente.post(
        "/membros", json={"id": "999", "nome": "X", "email": "x@x.com"}
    )
    assert sem_pessoa.status_code == 409
    assert "não cadastrada" in sem_pessoa.get_json()["motivo"]

    simulacao = cliente.get("/admin/simulacao?dias=5").get_json()
    assert simulacao == {"ORIGINAL": "5.00", "TETO": "5.00", "TOLERANCIA": "3.00"}

    assert cliente.post("/admin/politica", json={"id": "TETO"}).status_code == 200
    assert cliente.post("/admin/politica", json={"id": "DOBRO"}).status_code == 409


def test_web_devolucao_atrasada_emite_multa_pelo_banco_configurado(cliente, monkeypatch):
    """Força o atraso adiantando o 'hoje' da fachada: multa emitida e
    boleto no banco A (padrão)."""
    preparar_catalogo(cliente)
    cliente.post("/livros/l1/reservar", json={"id_membro": "p1"})
    cliente.post("/livros/l1/emprestar", json={"id_membro": "p1"})

    from datetime import date, timedelta

    import biblioteca.circulacao.fachada as fachada

    class DataFutura(date):
        @classmethod
        def today(cls):
            return date.today() + timedelta(days=33)  # 3 dias após o vencimento

    monkeypatch.setattr(fachada, "date", DataFutura)
    assert cliente.post("/livros/l1/devolver", json={}).status_code == 200

    metricas = cliente.get("/metricas").get_json()
    assert metricas["atrasos"] == [3]
    assert metricas["multas"] == [{"valor": "3.00", "politica": "ORIGINAL"}]
    assert metricas["boletos_banco_A"] == 1


def test_web_perfil_ausente_interrompe_a_inicializacao(monkeypatch):
    monkeypatch.delenv("PERFIL", raising=False)
    with pytest.raises(PerfilDesconhecidoException):
        create_app()
