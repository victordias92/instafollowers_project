# Precificação — câmbio USD → BRL, preço do plano e piso de margem

Os preços da API Five chegam **sempre em dólar (USD)**. O preço de venda é calculado **somente no backend**.
O frontend só exibe o valor final em R$.

Código:
- `instafolowers/core/services/exchange_rate.py`: cotação.
- `instafolowers/core/services/quality.py`: nota e plano.
- `instafolowers/core/services/pricing.py`: cálculo do preço.

## Fórmula

```
1. custo em USD    = (rate / 1000) × quantidade             rate = preço da API Five por 1000
2. custo em BRL    = custo em USD × cotação USD/BRL         conversão SEMPRE primeiro
3. preço do plano  = preço do plano por 1000 (do tipo de serviço) × quantidade / 1000
                     − desconto por volume (5 mil: 15%, 10 mil: 25%, 50 mil: 35%, 100 mil: 45%)
                     (o plano vem da nota de qualidade: ver docs/classificacao.md)
4. piso de margem  = custo em BRL × (1 + margem mínima%)    nunca vende no prejuízo
5. preço           = o MAIOR entre 3 e 4, com 2 casas decimais (meio para cima)
```

### Exemplos (cotação R$ 5,65, pacote de 1.000, margem mínima de 50%)

| API Five | Custo em R$ | Piso (+50%) | Plano | Preço |
|---|---|---|---|---|
| US$ 2,00 | R$ 11,30 | R$ 16,95 | Premium Elite R$ 59,90 | **R$ 59,90** |
| US$ 2,00 | R$ 11,30 | R$ 16,95 | Essencial R$ 29,90 | **R$ 29,90** |
| US$ 7,00 | R$ 39,55 | R$ 59,33 | Essencial R$ 29,90 | **R$ 59,33** (vale o piso) |

## Variáveis

| Variável | Padrão | Para que serve |
|---|---|---|
| `API_FIVE_PLAN_PREMIUM_ELITE_PRICE` | `59.90` | Preço por 1.000 do plano Premium Elite (nota 90–100) para seguidores e tipos sem tabela própria. Curtidas e visualizações têm tabela própria em `API_FIVE_QUALITY["kind_prices"]` |
| `API_FIVE_PLAN_PROFISSIONAL_PRICE` | `49.90` | Plano Profissional (75–89) |
| `API_FIVE_PLAN_STANDARD_PRICE` | `39.90` | Plano Standard (60–74) |
| `API_FIVE_PLAN_ESSENCIAL_PRICE` | `29.90` | Plano Essencial (0–59) |
| `API_FIVE_MIN_MARGIN_PERCENT` | `50` | Margem mínima sobre o custo em R$ (piso) |
| `API_FIVE_MIN_ORDER_PRICE` | *(vazio)* | Opcional: valor mínimo de qualquer pedido, ex.: `9.90` |
| `API_FIVE_PRICE_ENDING` | *(vazio)* | Opcional: preços terminando em ,90 (arredonda para cima) |

As antigas `API_FIVE_MARKUP_PREMIUM` e `API_FIVE_MARKUP_STANDARD` **não são mais usadas**. O preço agora
vem do plano, e a margem fixa por nível foi substituída pelo piso de margem.

## Cotação USD/BRL

| Variável | Padrão | Para que serve |
|---|---|---|
| `API_FIVE_FX_MODE` | `fixed` | `fixed` usa a cotação abaixo. `auto` busca a cotação atual na AwesomeAPI. |
| `API_FIVE_USD_BRL_RATE` | *(vazio)* | Cotação fixa, ex.: `5.65`. No modo `auto` serve de reserva. |
| `API_FIVE_FX_CACHE_SECONDS` | `3600` | No modo `auto`, por quanto tempo a cotação buscada é reutilizada. |
| `API_FIVE_FX_MIN` / `API_FIVE_FX_MAX` | `2` / `15` | Faixa aceitável. Valores fora dela são recusados. |

### Proteções

- **Sem cotação válida, a loja não exibe preços nem vende** (responde 503). Dólar nunca é tratado como real.
- **Valor fora da faixa é recusado.** Isso pega erros de digitação, como `1` ou `565`.
- **No modo `auto`:** se a busca falhar, usa a última cotação boa conhecida e, por fim, a cotação fixa.
- **Uma cotação por listagem:** todos os serviços de uma mesma resposta usam a mesma cotação.
- **Cache sempre em dólar:** a lista de serviços fica em cache em USD e a conversão é feita a cada resposta.
- **Saldo em dólar:** o saldo da API Five também é em USD, e a checagem de saldo compara dólar com dólar.

## Auditoria

Cada pedido guarda:
- `provider_cost` (USD) e `fx_rate`;
- `cost_brl`;
- `pricing_tier` (plano) e `quality_score` (nota);
- `markup_percent` (margem efetiva);
- `price` (R$ cobrado).

Tudo isso aparece no admin do Django.

## Testes

`python manage.py test core` cobre:
- **`PricingPolicyTests`:** o preço do plano, o piso de margem, a proporcionalidade e os opcionais.
- **`ExchangeRateTests`:** a cotação ausente ou fora da faixa, o modo automático e a resposta 503.
- **`QualityRankingTests`:** o ranking e os planos.
