"""Livro-razão de envios em SQLite: ninguém é cobrado duas vezes no mesmo estágio.

A chave de idempotência é (telefone, documento, estagio). Se o robô rodar duas
vezes no mesmo dia — agendador disparou em dobro, alguém rodou na mão — o
segundo envio bate no UNIQUE e é recusado antes de chegar perto da API.
"""
from __future__ import annotations

import sqlite3


class LivroRazao:
    """Registro persistente (ou em memória) de tudo que já foi cobrado."""

    def __init__(self, caminho: str = ":memory:"):
        self._conn = sqlite3.connect(caminho)
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS envios (
                telefone   TEXT NOT NULL,
                documento  TEXT NOT NULL,
                estagio    TEXT NOT NULL,
                modo       TEXT NOT NULL,
                enviado_em TEXT NOT NULL,
                UNIQUE (telefone, documento, estagio)
            )
            """
        )
        self._conn.commit()

    def ja_enviado(self, telefone: str, documento: str, estagio: str) -> bool:
        linha = self._conn.execute(
            "SELECT 1 FROM envios WHERE telefone = ? AND documento = ? AND estagio = ?",
            (telefone, documento, estagio),
        ).fetchone()
        return linha is not None

    def registrar(self, telefone: str, documento: str, estagio: str,
                  modo: str, enviado_em: str) -> bool:
        """Grava o envio. Devolve False se já existia (proteção de corrida)."""
        try:
            self._conn.execute(
                "INSERT INTO envios VALUES (?, ?, ?, ?, ?)",
                (telefone, documento, estagio, modo, enviado_em),
            )
            self._conn.commit()
            return True
        except sqlite3.IntegrityError:
            return False

    def total_de_envios(self) -> int:
        return self._conn.execute("SELECT COUNT(*) FROM envios").fetchone()[0]

    def fechar(self) -> None:
        self._conn.close()
