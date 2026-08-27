"""Demo determinístico da régua de cobrança — modo SIMULADO por padrão.

Uso:
    python demo.py            # simulado: nenhuma chamada de rede, nunca
    python demo.py --enviar   # real: exige WHATSAPP_TOKEN e WHATSAPP_PHONE_NUMBER_ID

A data de referência é fixa (sex 02/10/2026 09:30) para a saída ser sempre a
mesma. O demo roda a régua DUAS vezes de propósito: a segunda execução prova
a idempotência — o livro-razão barra qualquer cobrança repetida.
"""
from __future__ import annotations

import argparse
import os
import sys
from datetime import datetime

from cobranca.carteira import carregar_optout, carregar_sessoes, carregar_titulos
from cobranca.livro_razao import LivroRazao
from cobranca.modelos import formatar_reais
from cobranca.motor import ENVIADA, MotorCobranca, Resultado, resumir
from cobranca.whatsapp import ClienteWhatsApp, TransporteSimulado, cliente_real_do_ambiente

AGORA = datetime(2026, 10, 2, 9, 30)
PASTA_DADOS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dados")


def linha_do_resultado(resultado: Resultado, hoje) -> str:
    titulo = resultado.titulo
    dias = titulo.dias_de_atraso(hoje)
    atraso = f"{dias}d" if dias > 0 else ("hoje" if dias == 0 else "a vencer")
    estagio = resultado.estagio.codigo.upper().replace("D", "D+") if resultado.estagio else "--"
    prefixo = "[OK]  " if resultado.situacao == ENVIADA else "[WARN]"
    acao = resultado.motivo if resultado.situacao == ENVIADA else f"PULADA: {resultado.motivo}"
    return (f"{prefixo} {titulo.cliente:<26} {titulo.documento:<13} "
            f"{formatar_reais(titulo.valor):>12}  {atraso:>8}  {estagio:<5} {acao}")


def executar(enviar: bool = False, imprimir=print) -> dict:
    """Roda o demo de ponta a ponta e devolve os números para os testes."""
    modo = "REAL (--enviar)" if enviar else "SIMULADO (nenhuma chamada de rede)"
    imprimir(f"=== whatsapp-cobranca-rpa — régua de boletos vencidos | modo {modo} ===")
    imprimir(f"Data de referência: sex 02/10/2026 09:30 — dentro do horário comercial")
    imprimir("")

    titulos = carregar_titulos(os.path.join(PASTA_DADOS, "contas_receber.csv"))
    optout = carregar_optout(os.path.join(PASTA_DADOS, "optout.csv"))
    sessoes = carregar_sessoes(os.path.join(PASTA_DADOS, "sessoes.csv"))
    valor_total = formatar_reais(sum(t.valor for t in titulos))
    imprimir(f"[OK]   Carteira: {len(titulos)} boletos em aberto somando {valor_total}")
    imprimir(f"[OK]   Opt-out: {len(optout)} contatos descadastrados (nunca recebem cobrança)")
    imprimir(f"[OK]   Sessões: {len(sessoes)} conversas com mensagem recebida do cliente")
    imprimir("")

    if enviar:
        whatsapp = cliente_real_do_ambiente()
        transporte = None
    else:
        transporte = TransporteSimulado(sessoes=sessoes, agora=AGORA)
        whatsapp = ClienteWhatsApp(transporte)

    razao = LivroRazao(":memory:")
    motor = MotorCobranca(whatsapp, razao, optout=optout, sessoes=sessoes, agora=AGORA)

    imprimir("--- Execução 1: aplicando a régua (D+1, D+7, D+15, D+30) ---")
    resultados_1 = motor.processar(titulos)
    for resultado in resultados_1:
        imprimir(linha_do_resultado(resultado, AGORA.date()))
    resumo_1 = resumir(resultados_1)
    imprimir(f"Resumo 1: {resumo_1.enviadas} enviadas | {resumo_1.puladas} puladas | "
             f"{formatar_reais(resumo_1.valor_em_cobranca)} em cobrança")
    imprimir("")

    imprimir("--- Execução 2 (o robô rodou de novo por engano): idempotência ---")
    resultados_2 = motor.processar(titulos)
    for resultado in resultados_2:
        if resultado.estagio and "já cobrado" in resultado.motivo:
            imprimir(linha_do_resultado(resultado, AGORA.date()))
    resumo_2 = resumir(resultados_2)
    imprimir(f"Resumo 2: {resumo_2.enviadas} enviadas | {resumo_2.puladas} puladas — "
             f"ninguém foi cobrado duas vezes")
    imprimir("")

    chamadas = len(transporte.chamadas) if transporte else "-"
    imprimir(f"[OK]   Livro-razão: {razao.total_de_envios()} envios registrados (SQLite)")
    if transporte:
        imprimir(f"[OK]   Transporte simulado: {chamadas} requisições interceptadas, 0 na rede")
    razao.fechar()

    return {"resumo_1": resumo_1, "resumo_2": resumo_2,
            "chamadas_simuladas": chamadas, "resultados_1": resultados_1}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Régua de cobrança via WhatsApp Cloud API")
    parser.add_argument("--enviar", action="store_true",
                        help="envio REAL (exige WHATSAPP_TOKEN e WHATSAPP_PHONE_NUMBER_ID)")
    argumentos = parser.parse_args(argv)
    executar(enviar=argumentos.enviar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
