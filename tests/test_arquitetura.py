"""Regras de dependência entre pacotes (testes de arquitetura).

Funções de aptidão (fitness functions): se alguém criar uma
dependência proibida, a suíte falha. Elas protegem as decisões que a
revisão de arquitetura apontou:
- o domínio não conhece nenhum outro pacote do sistema nem o Flask;
- a circulação não depende do financeiro (o sentido é o contrário);
- só a camada web conhece o Flask.
"""

import ast
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1] / "biblioteca"


def importacoes(pacote: str) -> dict[str, set[str]]:
    """Mapeia cada arquivo .py do pacote para os módulos que ele importa."""
    resultado: dict[str, set[str]] = {}
    for arquivo in (RAIZ / pacote).rglob("*.py"):
        arvore = ast.parse(arquivo.read_text(encoding="utf-8"))
        modulos: set[str] = set()
        for no in ast.walk(arvore):
            if isinstance(no, ast.Import):
                modulos.update(alias.name for alias in no.names)
            elif isinstance(no, ast.ImportFrom) and no.module:
                modulos.add(no.module)
        resultado[str(arquivo.relative_to(RAIZ))] = modulos
    return resultado


def violacoes(pacote: str, proibido) -> list[str]:
    return [
        f"{arquivo} importa {modulo}"
        for arquivo, modulos in importacoes(pacote).items()
        for modulo in modulos
        if proibido(modulo)
    ]


def test_arquitetura_dominio_so_depende_de_si_mesmo():
    def proibido(modulo: str) -> bool:
        interno = modulo.startswith("biblioteca.") and not modulo.startswith("biblioteca.dominio")
        return interno or modulo.startswith(("flask", "mysql"))

    assert violacoes("dominio", proibido) == []


def test_arquitetura_circulacao_nao_depende_do_financeiro_nem_da_web():
    assert violacoes(
        "circulacao",
        lambda m: m.startswith(("biblioteca.financeiro", "biblioteca.web", "flask")),
    ) == []


def test_arquitetura_so_a_web_conhece_o_flask():
    for pacote in ("dominio", "circulacao", "financeiro", "cadastros", "consulta",
                   "persistencia", "administracao"):
        assert violacoes(pacote, lambda m: m.startswith("flask")) == [], pacote
