"""Decoradores da consulta (R9).

Papéis GoF: DecoradorDeConsulta (Decorator: guarda o interno e
delega), DecoradorDeMedicao e DecoradorDeCache (ConcreteDecorator).
Ambos implementam ConsultaAcervo, então qualquer combinação atende o
mesmo contrato e a básica não é alterada.

Tratamento de falhas do material: cache com erro interno loga e
delega direto ao interno (a consulta segue sem cache); falha ao
registrar métrica nunca derruba a consulta.
"""

from __future__ import annotations

import logging
import time

from biblioteca.consulta.contrato import ConsultaAcervo, Criterio, MetadadosLivro

_log = logging.getLogger(__name__)


class Relogio:
    """Injetável nos testes; o padrão usa o relógio monotônico."""

    def agora(self) -> float:
        return time.perf_counter()


class RegistroDeMetricas:
    def __init__(self) -> None:
        self.duracoes: list[float] = []
        self.quebrado = False  # simula destino de métricas fora do ar

    def registrar(self, duracao: float) -> None:
        if self.quebrado:
            raise RuntimeError("destino de métricas indisponível")
        self.duracoes.append(duracao)


class DecoradorDeConsulta(ConsultaAcervo):
    """Papel Decorator: mantém a referência ao interno e delega."""

    def __init__(self, interno: ConsultaAcervo) -> None:
        self._interno = interno

    def buscar_metadados(self, criterio: Criterio) -> list[MetadadosLivro]:
        return self._interno.buscar_metadados(criterio)


class DecoradorDeMedicao(DecoradorDeConsulta):
    def __init__(
        self,
        interno: ConsultaAcervo,
        metricas: RegistroDeMetricas,
        relogio: Relogio | None = None,
    ) -> None:
        super().__init__(interno)
        self._metricas = metricas
        self._relogio = relogio or Relogio()

    def buscar_metadados(self, criterio: Criterio) -> list[MetadadosLivro]:
        inicio = self._relogio.agora()
        try:
            return self._interno.buscar_metadados(criterio)
        finally:
            try:
                self._metricas.registrar(self._relogio.agora() - inicio)
            except Exception:
                _log.warning("falha ao registrar métrica da consulta", exc_info=True)
                # métrica nunca derruba a consulta


class DecoradorDeCache(DecoradorDeConsulta):
    def __init__(
        self,
        interno: ConsultaAcervo,
        ttl_segundos: float = 60.0,
        relogio: Relogio | None = None,
    ) -> None:
        super().__init__(interno)
        self._ttl = ttl_segundos
        self._relogio = relogio or Relogio()
        self._cache: dict[str, tuple[float, list[MetadadosLivro]]] = {}
        self.acertos = 0
        self.perdas = 0

    def buscar_metadados(self, criterio: Criterio) -> list[MetadadosLivro]:
        chave = criterio.normalizado()
        try:
            guardado = self._cache.get(chave)
            if guardado is not None:
                gravado_em, lista = guardado
                if self._relogio.agora() - gravado_em <= self._ttl:
                    self.acertos += 1
                    return list(lista)
        except Exception:
            # cache com erro: loga e segue direto à fonte, sem cache
            _log.warning("cache da consulta com erro; indo direto à fonte", exc_info=True)
            return self._interno.buscar_metadados(criterio)

        self.perdas += 1
        lista = self._interno.buscar_metadados(criterio)
        self._cache[chave] = (self._relogio.agora(), lista)
        return list(lista)

    def invalidar(self) -> None:
        self._cache.clear()
