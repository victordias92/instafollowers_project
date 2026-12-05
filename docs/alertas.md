# Alertas no Telegram e reenvio automático

A API Five não tem ação para recarregar saldo nem avisos de saldo baixo. Por isso o InstaBoost monitora sozinho
e avisa a equipe pelo Telegram. A recarga continua sendo feita por você, no painel da Five.

## O que é avisado

| Aviso | Quando | Repetição |
|---|---|---|
| 💰 Saldo baixo | Saldo da API Five abaixo de `API_FIVE_LOW_BALANCE_ALERT` (padrão US$ 20). Traz a estimativa de quantos pedidos ainda cabem | A cada 6 h enquanto não resolver; ✅ quando normaliza |
| 🚫 Venda bloqueada | Um cliente tentou comprar e não havia saldo | No máximo 1 por hora |
| ⚠️ Pedido pago e NÃO enviado | Um pedido pago falhou no envio ao fornecedor (na hora da falha) | 1 por pedido; ✅ quando o reenvio funciona |
| 🛑 Reenvio desistiu | Pedido falhou por outro motivo que não saldo, `API_FIVE_MAX_FULFILLMENT_ATTEMPTS` vezes (padrão 5) | 1 por pedido |
| 🔑 Chave recusada / 📡 API Five fora do ar | A consulta de saldo falhou | 6 h / 1 h; ✅ quando volta |

## Reenvio automático

A tarefa agendada `instaboost-monitor` roda a cada 15 minutos (`python manage.py monitor_api_five`):

- **Falta de saldo:** o pedido é reenviado assim que o saldo cobrir o custo dele, ou seja, logo depois que você recarregar. Não há limite de tentativas.
- **Outros erros** (fornecedor fora do ar, serviço removido...): o pedido é reenviado até 5 vezes. Depois disso vem o aviso 🛑,
  e o pedido precisa de ação manual no admin (reenvio ou reembolso).
- **Pedido pago "pendente" há mais de 10 minutos** (webhook interrompido): é reenviado.

O envio é idempotente: um pedido já enviado nunca vai duas vezes ao fornecedor.

## Configurar (5 minutos)

1. **Crie o bot:** no Telegram, abra **@BotFather**, envie `/newbot`, escolha nome e usuário e copie o **token**.
2. **Mande uma mensagem para o bot**, ou adicione o bot a um grupo da equipe e mande uma mensagem no grupo.
3. **Descubra o chat ID:** rode com o token e **sem** chat ID:
   ```
   TELEGRAM_BOT_TOKEN=<token> python instafolowers/manage.py telegram_test
   ```
   O comando lista `TELEGRAM_CHAT_ID=...` de cada conversa. IDs de grupo começam com `-`.
4. **Preencha no Render**, no grupo de variáveis `instaboost-shared`: `TELEGRAM_BOT_TOKEN` e `TELEGRAM_CHAT_ID`.
5. **Teste:** rode `python instafolowers/manage.py telegram_test` (no Shell do Render ou localmente com as duas variáveis).
   Você deve receber "alertas do Telegram configurados com sucesso".

## Variáveis

| Variável | Padrão | Para que serve |
|---|---|---|
| `TELEGRAM_BOT_TOKEN` | — | Token do bot (segredo) |
| `TELEGRAM_CHAT_ID` | — | Pessoa ou grupo que recebe os avisos |
| `API_FIVE_LOW_BALANCE_ALERT` | `20` | Limite de saldo, na moeda da API Five (USD) |
| `API_FIVE_ALERT_REPEAT_HOURS` | `6` | Intervalo para repetir o aviso de saldo baixo |
| `API_FIVE_MAX_FULFILLMENT_ATTEMPTS` | `5` | Tentativas para erros que não são de saldo |
| `API_FIVE_STUCK_AFTER_MINUTES` | `10` | Quando um pedido pago pendente é considerado travado |

## Segurança e robustez

- **Um aviso nunca quebra uma venda, um webhook ou um envio:** se o Telegram estiver fora do ar, a falha só vai para o log.
- **O token não aparece nos logs.**
- **Mensagens escapadas:** os textos vindos de fora (nomes, erros) são escapados antes de montar a mensagem.
- **Controle de repetição:** os avisos ficam no banco (modelo `SystemAlert`, visível no admin), porque a tarefa agendada roda em
  outro processo.

## Custo

A tarefa agendada do Render é cobrada pelo tempo de execução. Cada rodada leva poucos segundos.
Confira o valor no painel antes de aplicar o Blueprint. O Telegram é gratuito.
