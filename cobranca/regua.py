"""Régua de cobrança: qual estágio se aplica a cada atraso.

Cada estágio corresponde a um template pré-aprovado na Meta — fora da janela
de 24h a Cloud API só aceita template, então a régua inteira nasce aprovada.
"""
from __future__ import annotations

from .modelos import Estagio

ESTAGIOS: tuple[Estagio, ...] = (
    Estagio("d30", 30, "cobranca_ultimo_aviso", "último aviso antes de protesto"),
    Estagio("d15", 15, "cobranca_negociacao", "proposta de negociação"),
    Estagio("d7", 7, "cobranca_aviso", "aviso de atraso"),
    Estagio("d1", 1, "cobranca_lembrete", "lembrete amigável"),
)


def estagio_para(dias_de_atraso: int) -> Estagio | None:
    """Devolve o estágio mais avançado que o atraso já alcançou (ou None).

    Um boleto com 20 dias de atraso está no estágio D+15: a régua não
    "recupera" estágios pulados — cobra sempre o degrau atual.
    """
    for estagio in ESTAGIOS:
        if dias_de_atraso >= estagio.dias_minimos:
            return estagio
    return None
