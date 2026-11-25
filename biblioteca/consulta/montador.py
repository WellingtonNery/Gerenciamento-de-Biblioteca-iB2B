"""Montador da cadeia de consulta (R9).

A composição é decidida por configuração da instalação, na montagem
da aplicação: Medicao(Cache(Basica)), Medicao(Basica), Cache(Basica)
ou a básica pura. Os clientes recebem só ConsultaAcervo e não sabem
quantas camadas existem.
"""

from __future__ import annotations

from dataclasses import dataclass

from biblioteca.consulta.basica import ConsultaAcervoBasica
from biblioteca.consulta.contrato import ConsultaAcervo
from biblioteca.consulta.decoradores import (
    DecoradorDeCache,
    DecoradorDeMedicao,
    RegistroDeMetricas,
    Relogio,
)
from biblioteca.persistencia.contratos import FabricaDePersistencia


@dataclass(frozen=True)
class ConfigConsulta:
    com_medicao: bool = True
    com_cache: bool = True
    ttl_segundos: float = 60.0


class MontadorDeConsulta:
    def __init__(
        self, metricas: RegistroDeMetricas | None = None, relogio: Relogio | None = None
    ) -> None:
        self.metricas = metricas or RegistroDeMetricas()
        self._relogio = relogio
        self.cache: DecoradorDeCache | None = None  # exposto para métricas e invalidação

    def montar(
        self, fabrica: FabricaDePersistencia, config: ConfigConsulta
    ) -> ConsultaAcervo:
        consulta: ConsultaAcervo = ConsultaAcervoBasica(fabrica)
        if config.com_cache:  # cache por dentro da medição (Figura 9.2)
            self.cache = DecoradorDeCache(consulta, config.ttl_segundos, self._relogio)
            consulta = self.cache
        if config.com_medicao:
            consulta = DecoradorDeMedicao(consulta, self.metricas, self._relogio)
        return consulta
