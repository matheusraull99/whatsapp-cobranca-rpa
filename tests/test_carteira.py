"""Testes de leitura dos CSVs fictícios gerados com seed fixa."""
import os
import unittest
from decimal import Decimal

from cobranca.carteira import carregar_optout, carregar_sessoes, carregar_titulos

PASTA_DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "dados")


class TestCarteira(unittest.TestCase):

    def test_carrega_os_12_titulos_com_tipos_certos(self):
        titulos = carregar_titulos(os.path.join(PASTA_DADOS, "contas_receber.csv"))
        self.assertEqual(len(titulos), 12)
        self.assertIsInstance(titulos[0].valor, Decimal)
        self.assertTrue(all(t.telefone.startswith("5511") for t in titulos))

    def test_optout_e_sessoes_batem_com_a_carteira(self):
        titulos = carregar_titulos(os.path.join(PASTA_DADOS, "contas_receber.csv"))
        telefones = {t.telefone for t in titulos}
        optout = carregar_optout(os.path.join(PASTA_DADOS, "optout.csv"))
        sessoes = carregar_sessoes(os.path.join(PASTA_DADOS, "sessoes.csv"))
        self.assertEqual(len(optout), 2)
        self.assertEqual(len(sessoes), 3)
        self.assertTrue(optout <= telefones)
        self.assertTrue(set(sessoes) <= telefones)


if __name__ == "__main__":
    unittest.main()
