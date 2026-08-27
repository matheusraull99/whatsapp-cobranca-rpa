"""Modelos de dados da régua de cobrança."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal


@dataclass(frozen=True)
class Titulo:
    """Um boleto em aberto na carteira de contas a receber."""

    cliente: str
    telefone: str
    documento: str
    valor: Decimal
    vencimento: date

    def dias_de_atraso(self, hoje: date) -> int:
        """Dias corridos desde o vencimento (negativo = ainda não venceu)."""
        return (hoje - self.vencimento).days


@dataclass(frozen=True)
class Estagio:
    """Um degrau da régua, amarrado a um template aprovado na Meta."""

    codigo: str
    dias_minimos: int
    template: str
    descricao: str


def formatar_reais(valor: Decimal) -> str:
    """Formata Decimal no padrão brasileiro: R$ 1.234,56."""
    texto = f"{valor:,.2f}"
    return "R$ " + texto.replace(",", "@").replace(".", ",").replace("@", ".")
