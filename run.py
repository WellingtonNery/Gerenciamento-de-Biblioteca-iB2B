"""Ponto de entrada da aplicação web.

    python run.py

Perfil: variável PERFIL (ou .env). PRODUCAO usa MySQL (rode o
schema.sql antes); TESTE usa a família em memória, útil como plano B
na demonstração.

DEBUG=1 liga o modo de depuração do Flask (só na máquina local: o
depurador permite executar código pelo navegador). No perfil TESTE o
servidor atende uma requisição por vez, porque a transação da família
em memória (snapshot) não foi feita para requisições simultâneas.
"""

import logging
import os

from biblioteca.web.app import create_app
from biblioteca.web.config import carregar_env, ler_ligado

if __name__ == "__main__":
    carregar_env()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    perfil = os.environ.get("PERFIL", "PRODUCAO")
    app = create_app(perfil)
    app.run(
        debug=ler_ligado("DEBUG", padrao=False),
        threaded=perfil.strip().upper() != "TESTE",
    )
