# Precificação — margem por nível de qualidade

O preço de venda é calculado **somente no backend**, a partir do custo informado pela API Five.
O frontend nunca envia nem calcula preço. Código: `instafolowers/core/services/pricing.py`.

## Fórmula

```
1. custo no fornecedor = (rate / 1000) × quantidade          → moeda do saldo da API Five
2. custo em reais      = custo no fornecedor × fx_rate        → câmbio (1 se o saldo já for em BRL)
3. preço com margem    = custo em reais × (1 + markup% / 100) → markup do nível de qualidade
4. preço mínimo        = maior entre o preço e min_order_price
5. final ",90"         = arredonda PARA CIMA até terminar em price_ending
```

Os passos 4 e 5 só aumentam o preço. A margem do passo 3 é sempre garantida.
Todos os arredondamentos são para cima, ou seja, a favor da loja.

### Exemplo (pacote de 1.000, rate 7,45, saldo em BRL)

| Nível | Custo | Margem | Com margem | Final |
|---|---|---|---|---|
| Padrão (75%) | R$ 7,45 | + R$ 5,59 | R$ 13,04 | **R$ 13,90** |
| Premium (100%) | R$ 7,45 | + R$ 7,45 | R$ 14,90 | **R$ 14,90** |

## Níveis de qualidade

| Nível | Margem padrão | Quando se aplica |
|---|---|---|
| `premium` | 100% | O nome ou a categoria do serviço contém uma palavra de qualidade (premium, vip, hq, high quality, real, brazil, organic, targeted, non drop, lifetime, guaranteed…) **ou** o serviço tem reposição (`refill = true` na API Five). |
| `standard` | 75% | Todos os demais serviços. |

Os níveis são avaliados **em ordem**, e vale o primeiro que casar. As palavras precisam aparecer
inteiras: "real" casa com "Real Users", mas não com "Really".

O nível e a margem são deduzidos dos dados que a própria API Five devolve. Não há Service ID fixo.

## Configuração

Fica em `settings.py` → `API_FIVE_PRICING`. Os valores que mais mudam vêm de variáveis de ambiente:

| Variável | Padrão | Para que serve |
|---|---|---|
| `API_FIVE_MARKUP_PREMIUM` | `100` | Margem (%) do nível premium |
| `API_FIVE_MARKUP_STANDARD` | `75` | Margem (%) do nível padrão |
| `API_FIVE_FX_RATE` | `1` | Câmbio da moeda do saldo da API Five para reais. Ex.: saldo em USD e dólar a R$ 5,40 → `5.40` |
| `API_FIVE_MIN_ORDER_PRICE` | `4.90` | Valor mínimo de qualquer pedido (R$) |
| `API_FIVE_PRICE_ENDING` | `0.90` | Final dos preços. Vazio desliga |

Margem negativa, câmbio zero ou final fora de 0–0,99 impedem o cálculo com erro.
Isso evita vender abaixo do custo por engano de configuração.

## Tarefas comuns

**Mudar uma margem.** Altere a variável de ambiente (ex.: `API_FIVE_MARKUP_STANDARD=80`) e reinicie o servidor.
Os serviços ficam em cache por até 5 minutos (`API_FIVE_SERVICES_CACHE_SECONDS`).

**Criar um nível novo** (ex.: "econômico" com 50%). Acrescente um item em `tiers`, na posição de prioridade desejada:

```python
{
    "key": "economico",
    "label": "Econômico",
    "markup_percent": os.getenv("API_FIVE_MARKUP_ECONOMICO", "50"),
    "keywords": ["cheap", "budget", "bot"],
},
```

Coloque-o **antes** de `premium` se essas palavras devem vencer as de qualidade. Coloque-o depois se não.

**Ensinar uma nova palavra de qualidade.** Acrescente-a em `keywords` do nível.

**Conferir quanto foi cobrado e qual margem foi usada.** Cada pedido guarda `pricing_tier`, `markup_percent`,
`provider_cost`, `cost_brl` e `price`. No admin do Django dá para filtrar por nível.

## Testes

`python manage.py test core` (classe `PricingPolicyTests`) cobre:
- as duas margens;
- o nível por palavra e por reposição;
- palavra inteira;
- o câmbio;
- o mínimo e o final ",90";
- que o preço nunca fica abaixo da margem.
