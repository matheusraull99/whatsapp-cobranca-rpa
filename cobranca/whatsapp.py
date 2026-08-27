"""Cliente mínimo da WhatsApp Cloud API (Meta) — stdlib pura, atrás de interface.

A regra que separa quem leu a doc de quem integrou de verdade: a Cloud API só
aceita mensagem de texto livre dentro da janela de 24h aberta pela ÚLTIMA
mensagem do cliente. Fora dela, texto livre volta com o erro 131047
("Re-engagement message") e a única saída é um template pré-aprovado.

O envio real usa urllib e só liga com --enviar + variáveis de ambiente.
O padrão do projeto é o TransporteSimulado, que imita as respostas da Meta
(inclusive o 131047) sem encostar na rede.
"""
from __future__ import annotations

import json
import os
import urllib.request
from abc import ABC, abstractmethod
from datetime import datetime, timedelta

URL_GRAPH = "https://graph.facebook.com/v21.0"
ERRO_JANELA_EXPIRADA = 131047
JANELA_DE_ATENDIMENTO = timedelta(hours=24)


class JanelaExpiradaError(RuntimeError):
    """A Meta recusou texto livre fora da janela de 24h (erro 131047)."""


class Transporte(ABC):
    """Interface de transporte HTTP — o que os testes trocam por um fake."""

    @abstractmethod
    def post(self, url: str, payload: dict, headers: dict) -> dict:
        """Envia um POST JSON e devolve o corpo da resposta como dict."""


class TransporteHTTP(Transporte):
    """Envio real via urllib. Nunca é instanciado no modo simulado."""

    def post(self, url: str, payload: dict, headers: dict) -> dict:
        dados = json.dumps(payload).encode("utf-8")
        requisicao = urllib.request.Request(url, data=dados, headers=headers, method="POST")
        with urllib.request.urlopen(requisicao, timeout=30) as resposta:
            return json.loads(resposta.read().decode("utf-8"))


class TransporteSimulado(Transporte):
    """Imita a Cloud API: template passa sempre; texto livre exige janela aberta."""

    def __init__(self, sessoes: dict[str, datetime] | None = None,
                 agora: datetime | None = None):
        self.sessoes = dict(sessoes or {})
        self.agora = agora or datetime.now()
        self.chamadas: list[dict] = []
        self._contador = 0

    def post(self, url: str, payload: dict, headers: dict) -> dict:
        self.chamadas.append({"url": url, "payload": payload})
        if payload.get("type") == "text":
            ultima = self.sessoes.get(payload.get("to", ""))
            if ultima is None or self.agora - ultima > JANELA_DE_ATENDIMENTO:
                return {"error": {"code": ERRO_JANELA_EXPIRADA,
                                  "type": "OAuthException",
                                  "message": "Re-engagement message"}}
        self._contador += 1
        return {"messages": [{"id": f"wamid.SIM{self._contador:04d}"}]}


class ClienteWhatsApp:
    """Fachada de envio: template (sempre aceito) e texto livre (janela de 24h)."""

    def __init__(self, transporte: Transporte,
                 phone_number_id: str = "000000000000",
                 token: str = "token-simulado"):
        self._transporte = transporte
        self._url = f"{URL_GRAPH}/{phone_number_id}/messages"
        self._headers = {"Authorization": f"Bearer {token}",
                         "Content-Type": "application/json"}

    def enviar_template(self, telefone: str, template: str, variaveis=()) -> str:
        payload = {
            "messaging_product": "whatsapp",
            "to": telefone,
            "type": "template",
            "template": {
                "name": template,
                "language": {"code": "pt_BR"},
                "components": [{
                    "type": "body",
                    "parameters": [{"type": "text", "text": str(v)} for v in variaveis],
                }],
            },
        }
        return self._postar(payload)

    def enviar_texto(self, telefone: str, texto: str) -> str:
        payload = {"messaging_product": "whatsapp", "to": telefone,
                   "type": "text", "text": {"body": texto}}
        return self._postar(payload)

    def _postar(self, payload: dict) -> str:
        resposta = self._transporte.post(self._url, payload, self._headers)
        erro = resposta.get("error")
        if erro:
            if erro.get("code") == ERRO_JANELA_EXPIRADA:
                raise JanelaExpiradaError(erro.get("message", "janela de 24h expirada"))
            raise RuntimeError(f"Cloud API recusou o envio: {erro}")
        return resposta["messages"][0]["id"]


def cliente_real_do_ambiente() -> ClienteWhatsApp:
    """Monta o cliente real a partir de WHATSAPP_TOKEN e WHATSAPP_PHONE_NUMBER_ID."""
    token = os.environ.get("WHATSAPP_TOKEN")
    phone_id = os.environ.get("WHATSAPP_PHONE_NUMBER_ID")
    if not token or not phone_id:
        raise RuntimeError(
            "Envio real exige WHATSAPP_TOKEN e WHATSAPP_PHONE_NUMBER_ID no ambiente."
        )
    return ClienteWhatsApp(TransporteHTTP(), phone_number_id=phone_id, token=token)
