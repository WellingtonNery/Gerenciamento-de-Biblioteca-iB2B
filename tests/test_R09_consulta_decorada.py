"""R9 (Decorator): consulta com medição e cache combináveis."""

from biblioteca.consulta.basica import ConsultaAcervoBasica
from biblioteca.consulta.contrato import ConsultaAcervo, Criterio, MetadadosLivro
from biblioteca.consulta.decoradores import (
    DecoradorDeCache,
    DecoradorDeMedicao,
    RegistroDeMetricas,
    Relogio,
)
from biblioteca.consulta.montador import ConfigConsulta, MontadorDeConsulta
from biblioteca.dominio.modelos import Livro
from biblioteca.persistencia.familia_memoria import FabricaEmMemoria


class RelogioDeTeste(Relogio):
    def __init__(self) -> None:
        self.instante = 0.0

    def agora(self) -> float:
        return self.instante


class FonteEspia(ConsultaAcervo):
    """Conta quantas vezes a fonte é realmente consultada."""

    def __init__(self, interno: ConsultaAcervo) -> None:
        self._interno = interno
        self.chamadas = 0

    def buscar_metadados(self, criterio):
        self.chamadas += 1
        return self._interno.buscar_metadados(criterio)


def fabrica_com_catalogo() -> FabricaEmMemoria:
    fabrica = FabricaEmMemoria()
    uow = fabrica.criar_unidade_de_trabalho()
    repositorio = fabrica.criar_repositorio_livros(uow)
    repositorio.salvar(Livro(id="L7", titulo="Dom Casmurro", autor="Machado de Assis"))
    repositorio.salvar(Livro(id="L8", titulo="Dom Quixote", autor="Cervantes"))
    repositorio.salvar(Livro(id="L9", titulo="Iracema", autor="José de Alencar"))
    uow.confirmar()
    return fabrica


def cadeia_completa():
    """Medicao(Cache(FonteEspia(Basica))), com relógio controlado."""
    relogio = RelogioDeTeste()
    metricas = RegistroDeMetricas()
    espia = FonteEspia(ConsultaAcervoBasica(fabrica_com_catalogo()))
    cache = DecoradorDeCache(espia, ttl_segundos=60, relogio=relogio)
    consulta = DecoradorDeMedicao(cache, metricas, relogio)
    return consulta, espia, cache, metricas, relogio


def test_R09_consulta_basica_filtra_por_titulo():
    consulta = ConsultaAcervoBasica(fabrica_com_catalogo())
    resultado = consulta.buscar_metadados(Criterio("  DOM "))
    assert {m.id for m in resultado} == {"L7", "L8"}
    assert all(isinstance(m, MetadadosLivro) for m in resultado)


def test_R09_segunda_consulta_atendida_pelo_cache_e_medida():
    """Cenário do enunciado (Figura 9.2): a repetição vem do cache sem
    ir à fonte, e a medição registra as DUAS durações."""
    consulta, espia, cache, metricas, _ = cadeia_completa()

    primeira = consulta.buscar_metadados(Criterio("Dom Casmurro"))
    segunda = consulta.buscar_metadados(Criterio("dom casmurro"))  # chave normalizada

    assert primeira == segunda == [MetadadosLivro("L7", "Dom Casmurro")]
    assert espia.chamadas == 1  # fonte consultada uma única vez
    assert cache.acertos == 1 and cache.perdas == 1
    assert len(metricas.duracoes) == 2


def test_R09_cache_expirado_volta_a_fonte():
    consulta, espia, _, _, relogio = cadeia_completa()
    consulta.buscar_metadados(Criterio("dom"))
    relogio.instante += 61  # além do TTL de 60s
    consulta.buscar_metadados(Criterio("dom"))
    assert espia.chamadas == 2


def test_R09_falha_na_metrica_nao_derruba_a_consulta():
    consulta, _, _, metricas, _ = cadeia_completa()
    metricas.quebrado = True
    resultado = consulta.buscar_metadados(Criterio("dom"))
    assert len(resultado) == 2  # consulta respondida normalmente


def test_R09_montador_compoe_conforme_a_configuracao():
    fabrica = fabrica_com_catalogo()

    completa = MontadorDeConsulta().montar(fabrica, ConfigConsulta())
    assert isinstance(completa, DecoradorDeMedicao)

    so_basica = MontadorDeConsulta().montar(
        fabrica, ConfigConsulta(com_medicao=False, com_cache=False)
    )
    assert isinstance(so_basica, ConsultaAcervoBasica)

    so_cache = MontadorDeConsulta().montar(fabrica, ConfigConsulta(com_medicao=False))
    assert isinstance(so_cache, DecoradorDeCache)
    # todas atendem o mesmo contrato
    for consulta in (completa, so_basica, so_cache):
        assert consulta.buscar_metadados(Criterio("iracema"))[0].id == "L9"


def test_R09_cache_nao_participa_de_reserva_nem_guarda_disponibilidade():
    """Figura 9.2, parte 2: os metadados não carregam situação; a
    decisão de reserva é da fonte autoritativa (tratador + State)."""
    consulta, _, _, _, _ = cadeia_completa()
    metadado = consulta.buscar_metadados(Criterio("dom casmurro"))[0]
    assert set(metadado.__dataclass_fields__) == {"id", "titulo"}


def test_R09_resultado_antigo_do_cache_nao_autoriza_reserva():
    """Figura 9.2, parte 2, ponta a ponta: o cache ainda lista o livro,
    mas ele deixou de estar LIVRE; a reserva consulta o estado atual
    (fachada + State) e é recusada."""
    from biblioteca.circulacao.fachada import ServicoDeCirculacao
    from biblioteca.circulacao.solicitacoes.executor import ExecutorDeSolicitacoes
    from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoesEmMemoria
    from biblioteca.circulacao.tratadores.emprestimo import TratadorDeEmprestimo
    from biblioteca.dominio.modelos import Membro

    fabrica = fabrica_com_catalogo()
    uow = fabrica.criar_unidade_de_trabalho()
    membros = fabrica.criar_repositorio_membros(uow)
    membros.salvar(Membro(id="m1", nome="Ana", email="ana@x.com"))
    membros.salvar(Membro(id="m2", nome="Bia", email="bia@x.com"))
    uow.confirmar()

    consulta = MontadorDeConsulta(relogio=RelogioDeTeste()).montar(fabrica, ConfigConsulta())
    tratador = TratadorDeEmprestimo(
        ServicoDeCirculacao(fabrica), ExecutorDeSolicitacoes(RegistroDeSolicitacoesEmMemoria())
    )

    assert [m.id for m in consulta.buscar_metadados(Criterio("dom casmurro"))] == ["L7"]
    assert tratador.reservar("L7", "m1").sucesso  # L7 deixa de estar LIVRE

    # o cache (TTL não venceu) ainda devolve L7 ...
    assert [m.id for m in consulta.buscar_metadados(Criterio("dom casmurro"))] == ["L7"]
    # ... mas isso não autoriza nada: a reserva olha o estado atual
    recusa = tratador.reservar("L7", "m2")
    assert not recusa.sucesso and "RESERVADO" in recusa.mensagem
