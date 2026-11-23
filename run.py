"""Ponto de entrada da aplicação web.

    python run.py

Perfil: variável PERFIL (ou .env). PRODUCAO usa MySQL (rode o
schema.sql antes); TESTE usa a família em memória, útil como plano B
na demonstração.
"""

import os

from biblioteca.web.app import create_app
from biblioteca.web.config import carregar_env

if __name__ == "__main__":
    carregar_env()
    perfil = os.environ.get("PERFIL", "PRODUCAO")
    create_app(perfil).run(debug=True)
