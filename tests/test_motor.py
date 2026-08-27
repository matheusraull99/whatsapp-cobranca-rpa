"""Testes do motor: opt-out, horário, idempotência e o fallback do 131047."""
import unittest
from datetime import date, datetime, timedelta
from decimal import Decimal

from cobranca.livro_razao import LivroRazao
from cobranca.modelos import Titulo
from cobranca.motor import ENVIADA, PULADA, MotorCobranca, resumir
from cobranca.whatsapp import ClienteWhatsApp, TransporteSimulado

AGORA = datetime(2026, 10, 2, 9, 30)


def titulo(telefone="5511990001", dias_de_atraso=10, valor="100.00"):
    return Titulo("Cliente Teste", telefone, "BOL-T1", Decimal(valor),
                  AGORA.date() - timedelta(days=dias_de_atraso))


def montar_motor(optout=frozenset(), sessoes=None, agora=AGORA):
    transporte = TransporteSimulado(sessoes=sessoes or {}, agora=agora)
    motor = MotorCobranca(ClienteWhatsApp(transporte), LivroRazao(":memory:"),
                          optout=optout, sessoes=sessoes or {}, agora=agora)
    return motor, transporte


class TestMotorCobranca(unittest.TestCase):

    def test_atraso_de_10_dias_envia_template_d7(self):
        motor, transporte = montar_motor()
        resultado = motor.processar([titulo()])[0]
        self.assertEqual(resultado.situacao, ENVIADA)
        self.assertEqual(resultado.estagio.codigo, "d7")
        self.assertEqual(transporte.chamadas[0]["payload"]["type"], "template")

    def test_optout_nunca_recebe_nem_no_d30(self):
        motor, transporte = montar_motor(optout=frozenset({"5511990001"}))
        resultado = motor.processar([titulo(dias_de_atraso=45)])[0]
        self.assertEqual(resultado.situacao, PULADA)
        self.assertIn("opt-out", resultado.motivo)
        self.assertEqual(transporte.chamadas, [])

    def test_fora_do_horario_comercial_nao_envia_nada(self):
        madrugada = datetime(2026, 10, 2, 3, 0)
        motor, transporte = montar_motor(agora=madrugada)
        resultado = motor.processar([titulo()])[0]
        self.assertEqual(resultado.situacao, PULADA)
        self.assertIn("horário", resultado.motivo)
        self.assertEqual(transporte.chamadas, [])

    def test_segunda_execucao_nao_cobra_de_novo(self):
        motor, transporte = montar_motor()
        motor.processar([titulo()])
        resultado = motor.processar([titulo()])[0]
        self.assertEqual(resultado.situacao, PULADA)
        self.assertIn("já cobrado", resultado.motivo)
        self.assertEqual(len(transporte.chamadas), 1)

    def test_janela_aberta_manda_texto_personalizado(self):
        sessoes = {"5511990001": AGORA - timedelta(hours=2)}
        motor, transporte = montar_motor(sessoes=sessoes)
        resultado = motor.processar([titulo()])[0]
        self.assertEqual(resultado.modo, "texto")
        self.assertEqual(transporte.chamadas[0]["payload"]["type"], "text")

    def test_janela_expirada_cai_para_template_apos_131047(self):
        sessoes = {"5511990001": AGORA - timedelta(hours=30)}
        motor, transporte = montar_motor(sessoes=sessoes)
        resultado = motor.processar([titulo()])[0]
        self.assertEqual(resultado.situacao, ENVIADA)
        self.assertEqual(resultado.modo, "template")
        self.assertIn("131047", resultado.motivo)
        tipos = [c["payload"]["type"] for c in transporte.chamadas]
        self.assertEqual(tipos, ["text", "template"])

    def test_resumo_ignora_boleto_a_vencer_e_soma_so_o_enviado(self):
        motor, transporte = montar_motor(optout=frozenset({"5511990002"}))
        resultados = motor.processar([
            titulo("5511990001", 10, "150.00"),
            titulo("5511990002", 10, "999.00"),
            titulo("5511990003", 0, "500.00"),
            titulo("5511990004", -3, "700.00"),
        ])
        resumo = resumir(resultados)
        self.assertEqual(resumo.enviadas, 1)
        self.assertEqual(resumo.puladas, 3)
        self.assertEqual(resumo.valor_em_cobranca, Decimal("150.00"))
        self.assertEqual(len(transporte.chamadas), 1)


if __name__ == "__main__":
    unittest.main()
