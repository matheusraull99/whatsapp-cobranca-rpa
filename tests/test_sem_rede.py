"""Prova de que o modo simulado NÃO faz nenhuma chamada de rede.

O teste roda o demo inteiro com socket e urllib sabotados: qualquer tentativa
de abrir conexão explode. Se o demo terminar bem, é porque nada tocou a rede.
"""
import io
import socket
import unittest
from unittest import mock

import demo


def _explode(*args, **kwargs):
    raise AssertionError("o modo simulado tentou acessar a rede!")


class TestModoSimuladoSemRede(unittest.TestCase):

    def test_demo_simulado_roda_com_a_rede_sabotada(self):
        saida = io.StringIO()
        with mock.patch.object(socket, "socket", _explode), \
             mock.patch.object(socket, "create_connection", _explode), \
             mock.patch("urllib.request.urlopen", _explode):
            numeros = demo.executar(enviar=False, imprimir=lambda s: saida.write(s + "\n"))
        self.assertEqual(numeros["resumo_1"].enviadas, 8)
        self.assertEqual(numeros["resumo_2"].enviadas, 0)
        self.assertIn("0 na rede", saida.getvalue())

    def test_carteira_do_demo_cobre_todos_os_caminhos(self):
        saida = []
        numeros = demo.executar(enviar=False, imprimir=saida.append)
        motivos = " | ".join(r.motivo for r in numeros["resultados_1"])
        self.assertIn("opt-out", motivos)
        self.assertIn("131047", motivos)
        self.assertIn("janela de 24h aberta", motivos)
        self.assertIn("em dia", motivos)


if __name__ == "__main__":
    unittest.main()
