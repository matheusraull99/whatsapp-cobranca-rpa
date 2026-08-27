"""Testes da régua: fronteiras exatas de cada estágio."""
import unittest

from cobranca.regua import estagio_para


class TestRegua(unittest.TestCase):

    def test_sem_atraso_nao_tem_estagio(self):
        self.assertIsNone(estagio_para(0))
        self.assertIsNone(estagio_para(-5))

    def test_d1_comeca_em_um_dia_e_vai_ate_seis(self):
        self.assertEqual(estagio_para(1).codigo, "d1")
        self.assertEqual(estagio_para(6).codigo, "d1")

    def test_fronteiras_exatas_de_cada_estagio(self):
        for dias, esperado in ((7, "d7"), (14, "d7"), (15, "d15"), (29, "d15"),
                               (30, "d30"), (365, "d30")):
            with self.subTest(dias=dias):
                self.assertEqual(estagio_para(dias).codigo, esperado)

    def test_todo_estagio_tem_template_aprovado(self):
        from cobranca.regua import ESTAGIOS
        for estagio in ESTAGIOS:
            self.assertTrue(estagio.template.startswith("cobranca_"))


if __name__ == "__main__":
    unittest.main()
