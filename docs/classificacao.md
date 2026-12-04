# Classificação automática de qualidade (nota 0–100)

Para cada plataforma e cada tipo de serviço (Seguidores, Curtidas, Visualizações...), a loja mostra
**só os 4 melhores serviços**, **do melhor para o pior**. Cada um recebe uma nota de 0 a 100, e a nota
define o **plano** e o **preço**.

Código: `instafolowers/core/services/quality.py`. Configuração: `settings.API_FIVE_QUALITY`.

## De onde vem a nota

A API Five informa apenas nome, categoria, tipo, preço, mínimo, máximo, reposição (refill) e cancelamento.
**Ela não fornece avaliações de clientes, tempo de entrega nem dados de suporte.** Por isso cada critério
é medido por sinais objetivos:

| Critério | Como é medido |
|---|---|
| Qualidade | Palavras de qualidade no nome ou categoria (premium, hq, real, brazil, organic...) menos palavras de baixa qualidade (bot, cheap, fake...) |
| Performance | Palavras de velocidade (instant, fast...) menos "slow" |
| Estabilidade | Reposição (refill), "non drop" ou "lifetime"; "no refill" derruba a nota |
| Recursos | Reposição, cancelamento e capacidade máxima do serviço |
| Suporte | Pós-venda oferecido pelo fornecedor: reposição e cancelamento |
| Segurança | Perfis reais e estáveis aumentam; bots diminuem (risco para a conta do cliente) |
| Avaliações | **Histórico real dos nossos pedidos**: % enviados com sucesso ao fornecedor. Fica neutro (80) até o serviço ter 5 pedidos |
| Custo-benefício | Qualidade média, ajustada em até ±10 pontos pelo preço comparado aos outros serviços do mesmo grupo |

A nota final é a média ponderada dos 8 critérios. Os pesos ficam em `API_FIVE_QUALITY["weights"]` e hoje são todos iguais.

> A nota e as estrelas são uma **classificação interna da InstaBoost**, e a loja avisa isso ao cliente
> logo abaixo dos cards. Não as apresente como avaliações de clientes: isso seria propaganda enganosa.

## Planos e preços

O plano vem da faixa da nota, e o preço por 1.000 depende do **tipo de serviço**
(pesquisa de mercado no Brasil, dezembro de 2026):

| Nota | Plano | Seguidores e demais tipos | Curtidas | Visualizações (e de Stories) |
|---|---|---|---|---|
| 90–100 | 💎 Premium Elite | R$ 59,90 | R$ 39,90 | R$ 9,90 |
| 75–89 | ⚡ Profissional | R$ 49,90 | R$ 29,90 | R$ 7,90 |
| 60–74 | ✅ Standard | R$ 39,90 | R$ 19,90 | R$ 5,90 |
| 0–59 | 🟢 Essencial | R$ 29,90 | R$ 12,90 | R$ 3,90 |

**Referências de mercado usadas:**
- **Seguidores brasileiros no Instagram:** R$ 30 a R$ 80 por mil.
- **Curtidas:** de cerca de R$ 13 por mil (pacotes grandes, perfis mundiais) a R$ 55–70 por mil (brasileiras).
- **Visualizações de Reels e TikTok:** de R$ 2 a R$ 10 por mil.

Os preços dos seguidores (coluna padrão) mudam por variável de ambiente (`API_FIVE_PLAN_*_PRICE`). Os de curtidas e
visualizações ficam em `API_FIVE_QUALITY["kind_prices"]` no `settings.py`. Para dar uma tabela própria a outro tipo
(ex.: `comments`, `shares`), acrescente-o ali.

**Desconto por volume** (`API_FIVE_PRICING["volume_discounts"]`), aplicado ao preço do plano, como fazem os concorrentes:

| A partir de | Desconto |
|---|---|
| 5.000 | 15% |
| 10.000 | 25% |
| 50.000 | 35% |
| 100.000 | 45% |

**Pacotes por tipo** (`API_FIVE_KIND_PACKAGE_TIERS`):
- **Visualizações:** de 1.000 a 100.000.
- **Curtidas:** de 100 a 5.000.
- **Demais tipos:** de 100 a 10.000.

**Piso de margem:** depois do desconto, se o custo do serviço (US$ convertido para R$) mais a margem mínima
(`API_FIVE_MIN_MARGIN_PERCENT`, padrão 50%) passar do preço, vale o piso. A loja nunca vende no prejuízo.

Veja `docs/precificacao.md`.

## Destaque e exibição

- **1º lugar:** o card ganha a faixa "👑 RECOMENDADO · 🏆 MELHOR QUALIDADE", com "💎 PLANO PREMIUM" acrescentado
  só quando ele de fato alcançou o Premium Elite. Se o melhor do grupo tiver nota 72, ele aparece em 1º, mas no plano Standard.
- **Quantidade exibida:** `API_FIVE_QUALITY_TOP_N` (padrão 4).
- **Só vende o que aparece:** a vitrine tem os 4 melhores, e um pedido para um serviço fora dela é recusado.

## Plataformas "Em breve"

`API_FIVE_DISABLED_PLATFORMS=youtube,linkedin` (padrão). Uma plataforma desligada:
- aparece na loja com o selo "Em breve";
- não exibe serviços;
- tem os pedidos recusados.

Para liberar o YouTube, remova-o da lista e reinicie.

## Tarefas comuns

- **Ajustar um preço de plano:** mude a variável correspondente.
- **Dar mais peso a um critério:** ex.: `"avaliacoes": 2` em `weights`.
- **Ensinar uma palavra nova:** acrescente em `API_FIVE_QUALITY["keywords"]`.
- **Ver a nota de um pedido:** o campo `quality_score` mostra a nota no momento da compra (admin do Django).

## Testes

`python manage.py test core` (classe `QualityRankingTests`) cobre:
- o top 4 em ordem;
- o pior fora da vitrine;
- as faixas de plano;
- o histórico real alterando a nota;
- a venda só do que está na vitrine;
- YouTube e LinkedIn "Em breve".
