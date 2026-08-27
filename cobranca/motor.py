"""Motor da régua: decide quem recebe o quê — e quem NUNCA recebe.

Ordem das barreiras, da mais barata à mais cara:
1. atraso alcança algum estágio? (sem estágio, sem cobrança)
2. opt-out — quem se descadastrou não recebe nem o último aviso;
3. horário comercial — fora dele o robô não envia nada;
4. livro-razão — já cobrado neste estágio? então é repetição, pula;
5. envio: com janela de 24h aberta tenta texto personalizado; se a Meta
   devolver 131047 (janela expirou entre a leitura e o envio), cai para
   o template aprovado do estágio — nunca desiste da cobrança por isso.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from .horario import dentro_do_horario_comercial
from .livro_razao import LivroRazao
from .modelos import Estagio, Titulo, formatar_reais
from .regua import estagio_para
from .whatsapp import ClienteWhatsApp, JanelaExpiradaError

ENVIADA = "enviada"
PULADA = "pulada"


@dataclass(frozen=True)
class Resultado:
    """O que aconteceu com um título nesta rodada da régua."""

    titulo: Titulo
    estagio: Estagio | None
    situacao: str
    motivo: str
    modo: str = ""


@dataclass(frozen=True)
class Resumo:
    """Números finais de uma rodada."""

    enviadas: int
    puladas: int
    valor_em_cobranca: Decimal = field(default_factory=lambda: Decimal("0"))


class MotorCobranca:
    """Orquestra a régua sobre a carteira, com todas as barreiras de segurança."""

    def __init__(self, whatsapp: ClienteWhatsApp, razao: LivroRazao,
                 optout: frozenset[str] = frozenset(),
                 sessoes: dict[str, datetime] | None = None,
                 agora: datetime | None = None):
        self._whatsapp = whatsapp
        self._razao = razao
        self._optout = optout
        self._sessoes = dict(sessoes or {})
        self._agora = agora or datetime.now()

    def processar(self, titulos: list[Titulo]) -> list[Resultado]:
        comercial = dentro_do_horario_comercial(self._agora)
        return [self._processar_um(titulo, comercial) for titulo in titulos]

    def _processar_um(self, titulo: Titulo, comercial: bool) -> Resultado:
        dias = titulo.dias_de_atraso(self._agora.date())
        estagio = estagio_para(dias)
        if estagio is None:
            motivo = "em dia" if dias < 0 else "venceu hoje: régua começa em D+1"
            return Resultado(titulo, None, PULADA, motivo)
        if titulo.telefone in self._optout:
            return Resultado(titulo, estagio, PULADA, "opt-out: contato descadastrado")
        if not comercial:
            return Resultado(titulo, estagio, PULADA, "fora do horário comercial")
        if self._razao.ja_enviado(titulo.telefone, titulo.documento, estagio.codigo):
            return Resultado(titulo, estagio, PULADA,
                             f"já cobrado no estágio {estagio.codigo.upper()}")
        modo, motivo = self._enviar(titulo, estagio, dias)
        self._razao.registrar(titulo.telefone, titulo.documento, estagio.codigo,
                              modo, self._agora.isoformat())
        return Resultado(titulo, estagio, ENVIADA, motivo, modo)

    def _enviar(self, titulo: Titulo, estagio: Estagio, dias: int) -> tuple[str, str]:
        valor = formatar_reais(titulo.valor)
        variaveis = (titulo.cliente, titulo.documento, valor, str(dias))
        if titulo.telefone in self._sessoes:
            texto = (f"Olá, {titulo.cliente}! O boleto {titulo.documento} ({valor}) "
                     f"está com {dias} dia(s) de atraso. Podemos te ajudar a regularizar?")
            try:
                self._whatsapp.enviar_texto(titulo.telefone, texto)
                return "texto", "janela de 24h aberta: mensagem personalizada"
            except JanelaExpiradaError:
                self._whatsapp.enviar_template(titulo.telefone, estagio.template, variaveis)
                return "template", "131047: janela expirou, reenviado como template"
        self._whatsapp.enviar_template(titulo.telefone, estagio.template, variaveis)
        return "template", f"template aprovado '{estagio.template}'"


def resumir(resultados: list[Resultado]) -> Resumo:
    enviadas = [r for r in resultados if r.situacao == ENVIADA]
    puladas = [r for r in resultados if r.situacao == PULADA]
    valor = sum((r.titulo.valor for r in enviadas), Decimal("0"))
    return Resumo(len(enviadas), len(puladas), valor)
