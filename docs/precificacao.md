# Precificação — câmbio USD → BRL e margem por qualidade

Os preços da API Five chegam **sempre em dólar (USD)**. O preço de venda é calculado **somente no backend**:
primeiro em reais, depois com a margem. O frontend só exibe o valor final em R$.

Código:
- `instafolowers/core/services/exchange_rate.py`: cotação.
- `instafolowers/core/services/pricing.py`: cálculo do preço.

## Fórmula

```
1. custo em USD   = (rate / 1000) × quantidade          rate = preço da API Five por 1000
2. custo em BRL   = custo em USD × cotação USD/BRL      conversão SEMPRE antes da margem
3. preço final    = custo em BRL × (1 + margem% / 100)  margem aplicada só depois da conversão
4. arredondamento = 2 casas decimais (meio para cima), uma única vez, no final
```

### Exemplos (cotação R$ 5,65)

| API Five (pacote de 1.000) | Convertido | Padrão (+75%) | Premium (+100%) |
|---|---|---|---|
| US$ 7,00 | R$ 39,55 | **R$ 69,21** | **R$ 79,10** |
| US$ 2,50 | R$ 14,13 | **R$ 24,72** | **R$ 28,25** |

Na segunda linha os valores convertidos e finais aparecem arredondados. O cálculo usa o valor exato
(14,125) e arredonda só no fim.

Sem margem (as duas em 0), US$ 7,00 vira exatamente **R$ 39,55**.

## Cotação USD/BRL

| Variável | Padrão | Para que serve |
|---|---|---|
| `API_FIVE_FX_MODE` | `fixed` | `fixed` usa a cotação abaixo. `auto` busca a cotação atual na AwesomeAPI. |
| `API_FIVE_USD_BRL_RATE` | *(vazio)* | Cotação fixa, ex.: `5.65`. No modo `auto` serve de reserva. |
| `API_FIVE_FX_CACHE_SECONDS` | `3600` | No modo `auto`, por quanto tempo a cotação buscada é reutilizada. |
| `API_FIVE_FX_MIN` / `API_FIVE_FX_MAX` | `2` / `15` | Faixa aceitável. Valores fora dela são recusados. |

### Proteções

- **Sem cotação válida, a loja não exibe preços nem vende.** O servidor responde 503 com
  "Preços temporariamente indisponíveis". Nunca existe a opção de tratar dólar como real.
- **Valor fora da faixa é recusado.** Isso pega erros de digitação, como `1` ou `565` no lugar de `5.65`.
- **No modo `auto`:** se a busca falhar, usa a última cotação boa conhecida. Se não houver uma, usa `API_FIVE_USD_BRL_RATE`.
- **Uma cotação por listagem:** todos os serviços de uma mesma resposta usam a mesma cotação.
- **Cache sempre em dólar:** a lista de serviços fica em cache em USD e a conversão é feita a cada resposta.
  Mudar a cotação vale na próxima consulta, sem esperar o cache.
- **Saldo em dólar:** o saldo da API Five também é em USD, e a checagem de saldo compara dólar com dólar.

## Margem por nível de qualidade

| Nível | Margem padrão | Quando se aplica |
|---|---|---|
| `premium` | 100% | O nome ou a categoria tem uma palavra de qualidade (premium, vip, hq, high quality, real, brazil, organic, targeted, non drop, lifetime, guaranteed…) **ou** o serviço tem reposição (`refill`). |
| `standard` | 75% | Todos os demais. |

Variáveis: `API_FIVE_MARKUP_PREMIUM` e `API_FIVE_MARKUP_STANDARD`.

Os níveis são avaliados em ordem e vale o primeiro que casar. As palavras precisam aparecer inteiras:
"real" casa com "Real Users", mas não com "Really".

### Opcionais (desligados por padrão)

| Variável | Exemplo | Efeito |
|---|---|---|
| `API_FIVE_MIN_ORDER_PRICE` | `4.90` | Nenhum pedido sai abaixo desse valor. |
| `API_FIVE_PRICE_ENDING` | `0.90` | Arredonda para cima até terminar em ,90 (39,55 → 39,90). |

Os dois só aumentam o preço. Com eles desligados, vale exatamente a fórmula acima.

## Tarefas comuns

**Atualizar a cotação.** Mude `API_FIVE_USD_BRL_RATE` e reinicie. Para não fazer isso à mão, use `API_FIVE_FX_MODE=auto`.

**Mudar uma margem.** Altere `API_FIVE_MARKUP_PREMIUM` ou `API_FIVE_MARKUP_STANDARD`.

**Criar um nível novo** (ex.: econômico com 50%). Acrescente um item em `API_FIVE_PRICING["tiers"]` no `settings.py`:

```python
{"key": "economico", "label": "Econômico",
 "markup_percent": os.getenv("API_FIVE_MARKUP_ECONOMICO", "50"),
 "keywords": ["cheap", "budget"]},
```

**Auditar um pedido.** Cada pedido guarda:
- `provider_cost` (USD);
- `fx_rate` (cotação usada);
- `cost_brl`;
- `pricing_tier` e `markup_percent`;
- `price` (R$ cobrado).

Tudo isso aparece no admin do Django.

## Testes

`python manage.py test core` cobre:
- **`PricingPolicyTests`:** o exemplo US$ 7,00 → R$ 39,55, a margem aplicada depois da conversão,
  o arredondamento único e os opcionais.
- **`ExchangeRateTests`:** a cotação ausente ou fora da faixa, o modo automático com reserva e a resposta 503 sem cotação.
