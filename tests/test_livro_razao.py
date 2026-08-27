"""Testes do livro-razão: a chave de idempotência (telefone, documento, estágio)."""
import os
import tempfile
import unittest

from cobranca.livro_razao import LivroRazao


class TestLivroRazao(unittest.TestCase):

    def setUp(self):
        self.razao = LivroRazao(":memory:")

    def tearDown(self):
        self.razao.fechar()

    def test_registro_novo_e_aceito_e_repeticao_e_recusada(self):
        self.assertTrue(self.razao.registrar("5511999", "BOL-1", "d1", "template", "2026-10-02"))
        self.assertTrue(self.razao.ja_enviado("5511999", "BOL-1", "d1"))
        self.assertFalse(self.razao.registrar("5511999", "BOL-1", "d1", "template", "2026-10-02"))
        self.assertEqual(self.razao.total_de_envios(), 1)

    def test_estagio_diferente_do_mesmo_boleto_e_aceito(self):
        self.razao.registrar("5511999", "BOL-1", "d1", "template", "2026-10-02")
        self.assertTrue(self.razao.registrar("5511999", "BOL-1", "d7", "template", "2026-10-08"))

    def test_persiste_entre_conexoes(self):
        caminho = os.path.join(tempfile.mkdtemp(), "razao.db")
        primeira = LivroRazao(caminho)
        primeira.registrar("5511999", "BOL-1", "d1", "template", "2026-10-02")
        primeira.fechar()
        segunda = LivroRazao(caminho)
        try:
            self.assertTrue(segunda.ja_enviado("5511999", "BOL-1", "d1"))
        finally:
            segunda.fechar()


if __name__ == "__main__":
    unittest.main()
