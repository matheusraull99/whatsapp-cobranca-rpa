# whatsapp-cobranca-rpa

Régua de cobrança de boletos vencidos via **WhatsApp Cloud API (Meta)** — Python puro
(stdlib), 100% simulável, idempotente e com respeito real a opt-out, horário comercial
e à janela de 24h da API.

## O problema de negócio

Toda empresa que vende a prazo conhece a rotina: uma planilha de contas a receber com
dezenas de boletos vencidos e alguém do financeiro mandando mensagem manual, um por um,
no WhatsApp. Quando o volume cresce, a cobrança atrasa — e boleto que ninguém lembra
vira inadimplência de 60, 90 dias, cada vez mais difícil de recuperar.

Automatizar isso parece simples ("é só mandar mensagem"), mas cobrança automática tem
armadilhas que dão prejuízo real: cobrar quem pediu para não ser contatado, mandar
mensagem às 23h, e — a pior de todas — cobrar a mesma pessoa duas vezes porque o
agendador disparou o robô em dobro. Uma cobrança duplicada não é só constrangimento:
é o cliente respondendo "já paguei, isso é golpe?" e o financeiro gastando a manhã
apagando incêndio.

Este projeto implementa a régua completa com todas essas barreiras, usando a Cloud API
oficial da Meta — e roda de ponta a ponta **sem nenhuma credencial e sem tocar a rede**,
porque o modo simulado é o padrão.

## Como funciona

1. **Carteira** (`dados/contas_receber.csv`): boletos fictícios gerados por script com
   seed fixa (`dados/gerar_dados.py`).
2. **Régua** (`cobranca/regua.py`): D+1 lembrete amigável, D+7 aviso de atraso,
   D+15 proposta de negociação, D+30 último aviso — cada estágio amarrado a um
   template pré-aprovado na Meta.
3. **Barreiras** (`cobranca/motor.py`), na ordem: estágio alcançado → opt-out →
   horário comercial (seg–sex, 08h–18h) → livro-razão (idempotência).
4. **Envio** (`cobranca/whatsapp.py`): se o cliente mandou mensagem nas últimas 24h
   (janela de atendimento aberta), o robô manda texto personalizado; fora da janela,
   só template aprovado passa. Se a Meta devolver o erro **131047** (janela expirou
   entre a leitura e o envio), o robô cai para o template — nunca perde a cobrança.
5. **Livro-razão** (`cobranca/livro_razao.py`): SQLite com UNIQUE em
   `(telefone, documento, estágio)`. Rodou duas vezes? A segunda execução pula tudo.

O cliente HTTP da Cloud API é `urllib` puro, mas atrás da interface `Transporte`:
os testes e o demo usam `TransporteSimulado`, que imita as respostas da Meta
(inclusive o 131047). O envio real só liga com `--enviar` **e** as variáveis de
ambiente `WHATSAPP_TOKEN` e `WHATSAPP_PHONE_NUMBER_ID`.

## Como rodar

```bash
# demo completo (modo simulado, determinístico, zero rede)
python demo.py

# testes (25, incluindo um que roda o demo com o socket sabotado
# para provar que o modo simulado não faz nenhuma chamada de rede)
python -m unittest discover -s tests -v

# regenerar os dados fictícios (seed fixa — sai sempre igual)
python dados/gerar_dados.py
```

Requisito: Python 3.11+. Nenhuma dependência externa.

## Decisões de projeto

- **Simulação é o padrão, envio real é opt-in**: `--enviar` sem as variáveis de
  ambiente falha na hora, e um teste roda o pipeline inteiro com `socket` e
  `urllib` sabotados para provar que o modo simulado não toca a rede.
- **Idempotência no banco, não na memória**: a chave UNIQUE do SQLite segura até
  duas instâncias do robô rodando ao mesmo tempo — a segunda perde a corrida do
  INSERT e desiste em silêncio.
- **Opt-out é a segunda barreira, antes de qualquer lógica de envio**: quem se
  descadastrou não recebe nem o "último aviso" de D+30. Custa uma linha de código
  e evita denúncia na Meta (que derruba o número).
- **O 131047 é tratado como fluxo, não como erro**: a janela de 24h pode expirar
  entre o robô ler a sessão e enviar — o fallback para template é automático.
- **Estágio atual, não estágios acumulados**: boleto que entrou com 20 dias de
  atraso recebe só a mensagem de D+15; a régua não "recupera" degraus pulados.

## Limitações

- A carteira é um CSV fictício; em produção viria do ERP ou do banco do financeiro.
- O `TransporteSimulado` imita o contrato da Cloud API (payload, wamid, erro 131047),
  mas não a totalidade dos erros possíveis (rate limit, template pausado, número banido).
- A régua usa dias corridos; feriados e dias úteis ficariam num próximo passo.
- Não há leitura de respostas do cliente (webhook) — só envio.

## Por que isso importa numa vaga de RPA

Integração com WhatsApp aparece direto em vaga de automação, e a diferença entre
"fiz um bot de WhatsApp" e "integrei a Cloud API" está nos detalhes deste repo:
saber que fora da janela de 24h só template aprovado passa (e o que fazer com o
131047), que cobrança sem opt-out e horário comercial derruba o número oficial da
empresa, e que robô de cobrança sem idempotência é incidente esperando o agendador
falhar. São essas barreiras que transformam um script de disparo num processo que
o financeiro confia.

## Licença

MIT — dados 100% fictícios; nenhum nome, telefone ou boleto aqui existe de verdade.
