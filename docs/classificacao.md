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

| Nota | Plano | Preço padrão por 1.000 | Selos | Variável |
|---|---|---|---|---|
| 90–100 | 💎 Premium Elite | R$ 59,90 | 👑🏆💎 ★★★★★ | `API_FIVE_PLAN_PREMIUM_ELITE_PRICE` |
| 75–89 | ⚡ Profissional | R$ 49,90 | ⚡✅ ★★★★ | `API_FIVE_PLAN_PROFISSIONAL_PRICE` |
| 60–74 | ✅ Standard | R$ 39,90 | ✅ ★★★ | `API_FIVE_PLAN_STANDARD_PRICE` |
| 0–59 | 🟢 Essencial | R$ 29,90 | 🟢 ★★ | `API_FIVE_PLAN_ESSENCIAL_PRICE` |

**Como o preço do plano é aplicado:**
- **Proporcional à quantidade:** 500 unidades no Essencial custam R$ 14,95.
- **Piso de margem:** se o custo do serviço (em US$ convertido para R$) mais a margem mínima
  (`API_FIVE_MIN_MARGIN_PERCENT`, padrão 50%) passar do preço do plano, vale o piso. A loja nunca vende no prejuízo.

Veja `docs/precificacao.md`.

**A mesma tabela vale para todos os tipos de serviço.** Isso inclui serviços muito baratos no fornecedor,
como visualizações e curtidas, que nos concorrentes costumam custar bem menos que R$ 29,90 por mil.
Revise esses preços para não ficar acima do mercado.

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
