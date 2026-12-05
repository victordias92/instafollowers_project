# Deploy — backend no Render, frontend na Vercel

```
Cliente ──► Vercel (React, instafont/) ──► Render (Django, instafolowers/) ──► Render Postgres
                                               │  ▲
                                   API Five ◄──┘  └── webhook do Mercado Pago
```

- **Dados:** ficam no **Render Postgres**, um serviço separado e permanente. Os deploys do backend não apagam nada.
- **Backend:** o serviço web do Render é recriado a cada deploy, por isso não guarda arquivos (nada de SQLite em produção).
- **Arquivos de configuração:** `render.yaml` (Render) e `instafont/vercel.json` (Vercel).

## 1. Backend + banco no Render

1. **Antes de tudo:** gere chaves novas da API Five e do Mercado Pago. As antigas estão no histórico público do Git.
2. **Crie o Blueprint:** no painel do Render, vá em **New → Blueprint**, escolha o repositório e a branch. O Render lê o `render.yaml` e cria:
   - `instaboost-db`: PostgreSQL `basic-256mb`, região Virginia, acessível só pela rede interna do Render;
   - `instaboost-api`: Django no plano `starter`;
   - `instaboost-monitor`: tarefa agendada a cada 15 min, com alertas no Telegram e reenvio automático (veja `docs/alertas.md`);
   - grupo de variáveis `instaboost-shared`, com os segredos usados pelo backend e pelo monitor.
3. **Preencha os segredos** que o Render pedir (campos `sync: false`):

   | Variável | Valor |
   |---|---|
   | `FRONTEND_URL` | URL da Vercel, ex.: `https://instaboost.vercel.app`. Se ainda não existir, use um valor provisório e troque depois do passo 2.4 |
   | `API_FIVE_KEY` | chave **nova** da API Five |
   | `MP_ACCESS_TOKEN` | token **novo** de produção do Mercado Pago |
   | `API_FIVE_USD_BRL_RATE` | cotação do dólar, ex.: `5.65` |
   | `TELEGRAM_BOT_TOKEN` / `TELEGRAM_CHAT_ID` | bot dos alertas (`docs/alertas.md`) |

   O `DJANGO_SECRET_KEY` é gerado pelo Render, e o `DATABASE_URL` é ligado ao banco automaticamente.
4. **Primeiro deploy:**
   - **Build:** instala o `requirements.txt` e roda o `collectstatic`.
   - **Pre-deploy:** roda `migrate`.
   - **Start:** sobe o `gunicorn`.
   - **Verificação:** `GET /healthz` precisa responder `{"status": "ok"}`.
5. **Crie o usuário do admin** pelo **Shell** do serviço no painel:
   ```
   cd instafolowers && python manage.py createsuperuser
   ```
   O admin fica em `https://<seu-backend>.onrender.com/admin/`.

**Opcionais** (definidos no painel, aba Environment):
- **Preços e regras:** `API_FIVE_MIN_ORDER_PRICE`, `API_FIVE_PLAN_*_PRICE`, `API_FIVE_MIN_MARGIN_PERCENT`, `API_FIVE_FX_MODE=auto` etc. (ver `.env.example`).
- **Previews da Vercel:** `CORS_ALLOWED_ORIGIN_REGEXES` para liberar os endereços de preview.

## 2. Frontend na Vercel

1. **Importe o projeto:** **Add New → Project**, escolha o repositório e, em **Root Directory**, selecione `instafont`.
   A Vercel lê o `instafont/vercel.json`: Vite, `npm ci`, `npm run build`, saída em `dist` e todas as rotas apontando para
   o `index.html`, para `/success`, `/pending` e `/failure` funcionarem ao recarregar a página.
2. **Variável de ambiente** (Production):

   | Variável | Valor |
   |---|---|
   | `VITE_API_BASE` | URL do backend no Render, ex.: `https://instaboost-api.onrender.com` (sem barra no final) |

3. **Deploy.**
4. **Volte ao Render** e acerte `FRONTEND_URL` com a URL final da Vercel ou do seu domínio. Isso vale para o CORS e para as páginas de retorno do pagamento.

## 3. Mercado Pago

O backend envia em cada pagamento:
- **`back_urls`:** `FRONTEND_URL/success`, `/pending` e `/failure`. Com HTTPS, também `auto_return: approved`.
- **`notification_url`:** `https://<backend>/api/payment/webhook/`. O Render informa a própria URL em `RENDER_EXTERNAL_URL`.

Não é preciso configurar o webhook no painel do Mercado Pago. O webhook consulta o pagamento direto na API do
Mercado Pago antes de liberar o pedido, então uma notificação falsa não libera nada.

## 4. Conferência depois do deploy

- [ ] `https://<backend>/healthz` responde `ok`
- [ ] O site na Vercel lista os serviços do Instagram e do TikTok (se der erro de CORS, confira o `FRONTEND_URL`)
- [ ] YouTube e LinkedIn aparecem como "Em breve"
- [ ] Um pedido de teste chega ao checkout do Mercado Pago e volta para `/success`
- [ ] No admin, o pedido aparece como `paid` e o envio como `sent`

## Segurança aplicada em produção (`DJANGO_DEBUG=False`)

- Sem `DATABASE_URL`, o Django **recusa iniciar**: não roda com SQLite em produção.
- O CORS e o CSRF aceitam só o `FRONTEND_URL`.
- HTTPS é obrigatório: há redirecionamento, cookies seguros e HSTS.
- O `ALLOWED_HOSTS` aceita o domínio do Render automaticamente, mais os que estiverem em `DJANGO_ALLOWED_HOSTS`.
- O banco não aceita conexões de fora do Render.

## Custos

O `render.yaml` usa planos pagos:
- **Web `starter`:** o plano gratuito "dorme" sem uso e atrasa o webhook do pagamento.
- **Postgres `basic-256mb`:** o gratuito expira.

Confira os preços atuais no painel antes de aplicar.
