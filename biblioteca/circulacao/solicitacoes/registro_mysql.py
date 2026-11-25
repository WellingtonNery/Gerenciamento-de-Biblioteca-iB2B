"""Registro de solicitações no MySQL (R6, perfil PRODUCAO).

A atomicidade do reservar_execucao vem da chave primária da tabela
solicitacoes: o INSERT duplicado falha (IntegrityError) e o executor
devolve o resultado gravado. Mesmo contrato da versão em memória.
"""

from __future__ import annotations

import json
from typing import Any

from biblioteca.circulacao.solicitacoes.registro import RegistroDeSolicitacoes
from biblioteca.dominio.resultado import Resultado
from biblioteca.persistencia.familia_mysql import _conectar, config_do_ambiente


class RegistroDeSolicitacoesMySQL(RegistroDeSolicitacoes):
    def __init__(self, config: dict[str, Any] | None = None) -> None:
        self._config = config or config_do_ambiente()

    def reservar_execucao(self, id_solicitacao: str) -> bool:
        from mysql.connector import errors

        conexao = _conectar(self._config)
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute(
                    "INSERT INTO solicitacoes (id, resultado) VALUES (%s, NULL)",
                    (id_solicitacao,),
                )
                conexao.commit()
                return True
            except errors.IntegrityError:
                conexao.rollback()
                return False  # id já executado ou em execução
            finally:
                cursor.close()
        finally:
            conexao.close()

    def concluir(self, id_solicitacao: str, resultado: Resultado) -> None:
        corpo = json.dumps(
            {
                "sucesso": resultado.sucesso,
                "mensagem": resultado.mensagem,
                "dados": resultado.dados,
                "codigo": resultado.codigo,
            }
        )
        self._executar(
            "UPDATE solicitacoes SET resultado = %s WHERE id = %s",
            (corpo, id_solicitacao),
        )

    def resultado_de(self, id_solicitacao: str) -> Resultado | None:
        linhas = self._executar(
            "SELECT resultado FROM solicitacoes WHERE id = %s", (id_solicitacao,)
        )
        if not linhas or linhas[0][0] is None:
            return None
        corpo = json.loads(linhas[0][0])
        return Resultado(
            sucesso=corpo["sucesso"],
            mensagem=corpo["mensagem"],
            dados=corpo["dados"],
            codigo=corpo.get("codigo", "OK" if corpo["sucesso"] else "REGRA"),
        )

    def liberar(self, id_solicitacao: str) -> None:
        self._executar(
            "DELETE FROM solicitacoes WHERE id = %s", (id_solicitacao,)
        )

    def _executar(self, sql: str, parametros: tuple) -> list[tuple]:
        conexao = _conectar(self._config)
        try:
            cursor = conexao.cursor()
            try:
                cursor.execute(sql, parametros)
                linhas = cursor.fetchall() if cursor.with_rows else []
                conexao.commit()
                return linhas
            finally:
                cursor.close()
        finally:
            conexao.close()
