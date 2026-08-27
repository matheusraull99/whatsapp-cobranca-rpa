"""Testes do cliente da Cloud API com transporte fake — inclusive o erro 131047."""
import unittest
from datetime import datetime, timedelta

from cobranca.whatsapp import (
    ClienteWhatsApp,
    JanelaExpiradaError,
    TransporteSimulado,
    cliente_real_do_ambiente,
)

AGORA = datetime(2026, 10, 2, 9, 30)


class TestClienteWhatsApp(unittest.TestCase):

    def setUp(self):
        self.transporte = TransporteSimulado(
            sessoes={"5511990001": AGORA - timedelta(hours=2)}, agora=AGORA)
        self.cliente = ClienteWhatsApp(self.transporte)

    def test_template_e_aceito_mesmo_sem_janela_e_segue_o_contrato_da_meta(self):
        wamid = self.cliente.enviar_template("5511990099", "cobranca_aviso", ("Loja", "BOL-1"))
        self.assertTrue(wamid.startswith("wamid."))
        payload = self.transporte.chamadas[-1]["payload"]
        self.assertEqual(payload["messaging_product"], "whatsapp")
        self.assertEqual(payload["type"], "template")
        self.assertEqual(payload["template"]["name"], "cobranca_aviso")
        self.assertEqual(payload["template"]["language"]["code"], "pt_BR")
        parametros = payload["template"]["components"][0]["parameters"]
        self.assertEqual([p["text"] for p in parametros], ["Loja", "BOL-1"])

    def test_texto_livre_dentro_da_janela_passa(self):
        wamid = self.cliente.enviar_texto("5511990001", "Oi!")
        self.assertTrue(wamid.startswith("wamid."))

    def test_texto_livre_fora_da_janela_da_131047(self):
        with self.assertRaises(JanelaExpiradaError):
            self.cliente.enviar_texto("5511990099", "Oi!")
        transporte = TransporteSimulado(
            sessoes={"5511990001": AGORA - timedelta(hours=24, seconds=1)}, agora=AGORA)
        with self.assertRaises(JanelaExpiradaError):
            ClienteWhatsApp(transporte).enviar_texto("5511990001", "Oi!")

    def test_modo_real_sem_variaveis_de_ambiente_e_barrado(self):
        import os
        backup = {k: os.environ.pop(k, None)
                  for k in ("WHATSAPP_TOKEN", "WHATSAPP_PHONE_NUMBER_ID")}
        try:
            with self.assertRaises(RuntimeError):
                cliente_real_do_ambiente()
        finally:
            for chave, valor in backup.items():
                if valor is not None:
                    os.environ[chave] = valor


if __name__ == "__main__":
    unittest.main()
