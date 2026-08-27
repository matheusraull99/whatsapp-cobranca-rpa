"""Janela de horário comercial: cobrança às 23h vira reclamação (e denúncia)."""
from __future__ import annotations

from datetime import datetime

HORA_INICIO = 8
HORA_FIM = 18


def dentro_do_horario_comercial(agora: datetime) -> bool:
    """Dia útil (seg–sex) entre 08:00 e 17:59."""
    return agora.weekday() < 5 and HORA_INICIO <= agora.hour < HORA_FIM
