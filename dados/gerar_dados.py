"""Gera a carteira fictícia com seed fixa — rodar de novo produz os mesmos CSVs.

Uso: python dados/gerar_dados.py (a partir da raiz do repo)

Os dados são 100% inventados: empresas, telefones e boletos não existem.
As datas são relativas à data de referência do demo (sex 02/10/2026) para
cobrir todos os caminhos da régua: D+1, D+7, D+15, D+30, opt-out, janela
de 24h aberta/expirada e títulos que ainda não entram na régua.
"""
from __future__ import annotations

import csv
import os
import random

SEED = 20261002
PASTA = os.path.dirname(os.path.abspath(__file__))

CARTEIRA = [
    # cliente, sufixo do telefone, documento, valor, vencimento
    ("Padaria Estrela do Norte", 1, "BOL-2026-101", "1890.50", "2026-10-01"),
    ("Oficina Dois Irmaos", 2, "BOL-2026-102", "3475.00", "2026-09-25"),
    ("Mercadinho Bom Preco", 3, "BOL-2026-103", "987.30", "2026-09-22"),
    ("Studio Pilates Corpo Leve", 4, "BOL-2026-104", "2150.00", "2026-09-17"),
    ("Transportadora Rota Certa", 5, "BOL-2026-105", "8920.00", "2026-09-02"),
    ("Pet Shop Amigo Fiel", 6, "BOL-2026-106", "640.00", "2026-08-20"),
    ("Academia Ferro & Foco", 7, "BOL-2026-107", "1299.90", "2026-09-27"),
    ("Distribuidora Vale Verde", 8, "BOL-2026-108", "5670.25", "2026-09-12"),
    ("Salao Bela Vista", 9, "BOL-2026-109", "430.00", "2026-09-01"),
    ("Restaurante Sabor Caseiro", 10, "BOL-2026-110", "2780.00", "2026-10-02"),
    ("Grafica Impressao Rapida", 11, "BOL-2026-111", "1150.00", "2026-10-05"),
    ("Clinica Sorriso Aberto", 12, "BOL-2026-112", "3300.00", "2026-09-24"),
]

OPTOUT = [(8, "2026-08-14"), (9, "2026-09-03")]

SESSOES = [
    (2, "2026-10-02T08:10:00"),   # janela aberta (1h20 antes da execução)
    (4, "2026-09-30T14:00:00"),   # janela expirada (quase 2 dias)
    (12, "2026-10-01T16:45:00"),  # janela aberta (16h45 antes da execução)
]


def telefone(rng: random.Random, sufixo: int) -> str:
    """Telefone fictício determinístico no formato E.164 brasileiro."""
    return f"5511998{rng.randint(10, 99)}{sufixo:04d}"


def gerar() -> None:
    rng = random.Random(SEED)
    fones = {sufixo: telefone(rng, sufixo) for _, sufixo, *_ in CARTEIRA}

    with open(os.path.join(PASTA, "contas_receber.csv"), "w",
              newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["cliente", "telefone", "documento", "valor", "vencimento"])
        for cliente, sufixo, documento, valor, vencimento in CARTEIRA:
            escritor.writerow([cliente, fones[sufixo], documento, valor, vencimento])

    with open(os.path.join(PASTA, "optout.csv"), "w",
              newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["telefone", "data_descadastro"])
        for sufixo, data in OPTOUT:
            escritor.writerow([fones[sufixo], data])

    with open(os.path.join(PASTA, "sessoes.csv"), "w",
              newline="", encoding="utf-8") as arquivo:
        escritor = csv.writer(arquivo)
        escritor.writerow(["telefone", "ultima_mensagem_cliente"])
        for sufixo, quando in SESSOES:
            escritor.writerow([fones[sufixo], quando])

    print("Gerados: contas_receber.csv (12), optout.csv (2), sessoes.csv (3)")


if __name__ == "__main__":
    gerar()
