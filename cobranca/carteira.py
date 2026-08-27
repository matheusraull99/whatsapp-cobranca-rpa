"""Leitura dos CSVs fictícios: carteira, lista de opt-out e sessões de atendimento."""
from __future__ import annotations

import csv
from datetime import date, datetime
from decimal import Decimal

from .modelos import Titulo


def carregar_titulos(caminho: str) -> list[Titulo]:
    """Lê a carteira de contas a receber (um boleto por linha)."""
    titulos = []
    with open(caminho, newline="", encoding="utf-8") as arquivo:
        for linha in csv.DictReader(arquivo):
            titulos.append(Titulo(
                cliente=linha["cliente"],
                telefone=linha["telefone"],
                documento=linha["documento"],
                valor=Decimal(linha["valor"]),
                vencimento=date.fromisoformat(linha["vencimento"]),
            ))
    return titulos


def carregar_optout(caminho: str) -> frozenset[str]:
    """Telefones descadastrados — quem pediu para sair NUNCA recebe cobrança."""
    with open(caminho, newline="", encoding="utf-8") as arquivo:
        return frozenset(linha["telefone"] for linha in csv.DictReader(arquivo))


def carregar_sessoes(caminho: str) -> dict[str, datetime]:
    """Última mensagem RECEBIDA de cada cliente — é ela que abre a janela de 24h."""
    with open(caminho, newline="", encoding="utf-8") as arquivo:
        return {linha["telefone"]: datetime.fromisoformat(linha["ultima_mensagem_cliente"])
                for linha in csv.DictReader(arquivo)}
