"""Testes da janela de horário comercial."""
import unittest
from datetime import datetime

from cobranca.horario import dentro_do_horario_comercial


class TestHorarioComercial(unittest.TestCase):

    def test_dia_util_de_manha_pode(self):
        self.assertTrue(dentro_do_horario_comercial(datetime(2026, 10, 2, 9, 30)))

    def test_fora_do_expediente_nao_pode(self):
        self.assertFalse(dentro_do_horario_comercial(datetime(2026, 10, 2, 7, 59)))
        self.assertFalse(dentro_do_horario_comercial(datetime(2026, 10, 2, 18, 0)))

    def test_fim_de_semana_nao_pode(self):
        self.assertFalse(dentro_do_horario_comercial(datetime(2026, 10, 3, 10, 0)))
        self.assertFalse(dentro_do_horario_comercial(datetime(2026, 10, 4, 10, 0)))


if __name__ == "__main__":
    unittest.main()
