import json
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.conf import settings
from django.test import TestCase, override_settings

from .exceptions import InsufficientBalanceError, OrderValidationError
from .models import Order
from .services.api_five_service import ApiFiveService

# Cotação fixa usada nos testes (API Five devolve preços em USD).
TEST_FX = {"mode": "fixed", "usd_brl": "5.65", "min": "2", "max": "15"}

# Política de preço previsível para os testes (sem mínimo e sem final ",90").
TEST_PRICING = {"min_margin_percent": "50", "min_order_price": "", "price_ending": ""}

# Um único plano com preço fixo deixa os valores dos testes previsíveis.
TEST_QUALITY = {
    **settings.API_FIVE_QUALITY,
    "plans": [{"key": "standard", "label": "Standard", "min_score": 0, "price_per_1000": "40.00", "stars": 3}],
}

# Resposta simulada de `action=services` (formato real da API Five).
FAKE_SERVICES = [
    {"service": 101, "name": "Instagram Followers [Real]", "category": "Instagram Followers",
     "type": "Default", "rate": "2.50", "min": "50", "max": "10000", "refill": True, "cancel": False},
    {"service": 202, "name": "TikTok Views", "category": "TikTok Views",
     "type": "Default", "rate": "0.10", "min": "100", "max": "1000000", "refill": False, "cancel": True},
    {"service": 303, "name": "YouTube Subscribers", "category": "YouTube",
     "type": "Default", "rate": "30", "min": "100", "max": "5000"},
    {"service": 404, "name": "LinkedIn Followers", "category": "LinkedIn",
     "type": "Default", "rate": "12", "min": "100", "max": "2000"},
    {"service": 505, "name": "Twitter Followers", "category": "Twitter",  # plataforma não suportada
     "type": "Default", "rate": "1", "min": "10", "max": "100"},
    {"service": 606, "name": "Instagram Custom Comments", "category": "Instagram Comments",
     "type": "Custom Comments", "rate": "20", "min": "10", "max": "100"},  # tipo não suportado
    {"service": "x", "name": "quebrado"},  # item inválido
]


class FakeClient:
    balance_value = "10.00"
    orders = []

    def services(self):
        return FAKE_SERVICES

    def balance(self):
        return {"balance": self.balance_value, "currency": "USD"}

    def order(self, data):
        FakeClient.orders.append(data)
        return {"order": 98765}


@override_settings(API_FIVE_FX=TEST_FX, API_FIVE_PRICING=TEST_PRICING, API_FIVE_QUALITY=TEST_QUALITY, API_FIVE_EXPOSE_BALANCE=True)
class ApiFiveServiceTests(TestCase):
    def setUp(self):
        cache.clear()
        FakeClient.balance_value = "10.00"
        FakeClient.orders = []
        patcher = mock.patch.object(ApiFiveService, "client_class", FakeClient)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_filters_only_supported_platforms_and_types(self):
        services = ApiFiveService.list_services()
        self.assertEqual({s.service_id for s in services}, {101, 202, 303, 404})
        self.assertEqual({s.platform for s in services}, {"instagram", "tiktok", "youtube", "linkedin"})

    def test_price_formula(self):
        item = ApiFiveService.get_ranked(101)
        # custo US$ 2,50 x 5,65 = R$ 14,125; piso 50% = R$ 21,19; plano = R$ 40,00 -> vale o plano
        self.assertEqual(ApiFiveService.price_breakdown(item, 1000).price, Decimal("40.00"))
        service = item.service
        self.assertEqual(ApiFiveService.calculate_cost(service, 50), Decimal("0.1250"))

    def test_quote_reports_balance_after(self):
        quote = ApiFiveService.quote(101, 2000)
        self.assertEqual(quote.amount, Decimal("80.00"))
        self.assertEqual(quote.balance_after, Decimal("5.0000"))
        self.assertTrue(quote.sufficient)

    def test_quantity_out_of_range(self):
        with self.assertRaises(OrderValidationError):
            ApiFiveService.quote(101, 10)

    def test_insufficient_balance_blocks(self):
        FakeClient.balance_value = "1.00"
        with self.assertRaises(InsufficientBalanceError):
            ApiFiveService.ensure_balance(Decimal("2"))


@override_settings(API_FIVE_FX=TEST_FX, API_FIVE_PRICING=TEST_PRICING, API_FIVE_QUALITY=TEST_QUALITY)
class CreateOrderViewTests(TestCase):
    def setUp(self):
        cache.clear()
        FakeClient.balance_value = "10.00"
        FakeClient.orders = []
        patcher = mock.patch.object(ApiFiveService, "client_class", FakeClient)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _post(self, **overrides):
        payload = {
            "service_id": 101, "quantity": 1000, "link": "https://www.instagram.com/perfil",
            "buyer_name": "Ana <b>Silva</b>", "buyer_email": "ANA@exemplo.com", "payment_method": "pix",
        }
        payload.update(overrides)
        return self.client.post("/api/order", data=json.dumps(payload), content_type="application/json")

    def test_creates_order_with_service_from_api_and_backend_price(self):
        response = self._post(price="0.01")  # preço enviado pelo cliente é ignorado
        self.assertEqual(response.status_code, 201)
        order = Order.objects.get(id=response.json()["orderId"])
        self.assertEqual(order.service_id, 101)
        self.assertEqual(order.price, Decimal("40.00"))
        self.assertEqual(order.fx_rate, Decimal("5.65"))
        self.assertEqual(order.pricing_tier, "standard")
        self.assertIsNotNone(order.quality_score)
        self.assertEqual(order.buyer_name, "Ana bSilva/b")
        self.assertEqual(order.buyer_email, "ana@exemplo.com")

    def test_rejects_link_from_other_platform(self):
        response = self._post(link="https://www.tiktok.com/@perfil")
        self.assertEqual(response.status_code, 400)
        self.assertIn("link", response.json()["errors"])

    def test_rejects_unknown_service(self):
        self.assertEqual(self._post(service_id=505).status_code, 404)

    def test_blocks_when_balance_is_insufficient(self):
        FakeClient.balance_value = "0.10"
        response = self._post()
        self.assertEqual(response.status_code, 409)
        self.assertFalse(Order.objects.exists())

    def test_fulfillment_uses_saved_service_id(self):
        from .fulfillment import dispatch_order_to_api_five

        order_id = self._post().json()["orderId"]
        Order.objects.filter(id=order_id).update(payment_status="paid")
        order = dispatch_order_to_api_five(order_id)
        self.assertEqual(order.fulfillment_status, Order.FULFILLMENT_SENT)
        self.assertEqual(FakeClient.orders[-1]["service"], 101)
        self.assertEqual(order.provider_order_id, "98765")

    def test_manual_dispatch_requires_staff(self):
        self.assertEqual(self.client.post("/api/emitir_ordem_api_five/1/").status_code, 403)


class ServiceNamingTests(TestCase):
    def test_examples(self):
        from .services.service_naming import humanize

        cases = {
            ("Instagram Followers [Fast] / 1000", "Instagram"): "Seguidores para Instagram - Entrega Rápida",
            ("YouTube Subscribers | Premium", "YouTube"): "Inscritos para YouTube - Premium",
            ("TikTok Followers / Real Users", "TikTok"): "Seguidores para TikTok - Usuários Reais",
            ("LinkedIn Followers [HQ]", "LinkedIn"): "Seguidores para LinkedIn - Alta Qualidade",
        }
        for (raw, platform), expected in cases.items():
            self.assertEqual(humanize(raw, platform)["display_name"], expected)


@override_settings(API_FIVE_FX=TEST_FX, API_FIVE_PRICING=TEST_PRICING, API_FIVE_QUALITY=TEST_QUALITY, API_FIVE_PACKAGE_TIERS=[100, 500, 1000, 2500, 5000, 10000])
class StoreOutputTests(TestCase):
    def setUp(self):
        cache.clear()
        patcher = mock.patch.object(ApiFiveService, "client_class", FakeClient)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_services_endpoint_hides_technical_fields(self):
        data = self.client.get("/api/five/services?platform=instagram").json()["services"]
        self.assertEqual(len(data), 1)
        item = data[0]
        for field in ("rate", "min", "max", "category", "type", "name", "criteria"):
            self.assertNotIn(field, item)
        self.assertTrue(item["display_name"].startswith("Seguidores para Instagram"))
        self.assertIn({"quantity": 1000, "price": "40.00"}, item["packages"])
        self.assertEqual((item["rank"], item["plan"]["label"]), (1, "Standard"))
        self.assertNotIn("criteria", item)

    def test_order_rejects_quantity_outside_packages(self):
        payload = {
            "service_id": 101, "quantity": 1234, "link": "https://www.instagram.com/perfil",
            "buyer_name": "Ana", "buyer_email": "ana@exemplo.com", "payment_method": "pix",
        }
        response = self.client.post("/api/order", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("quantity", response.json()["errors"])


class PricingPolicyTests(TestCase):
    """USD -> BRL primeiro; preço do plano; piso de margem; arredondamento a 2 casas."""

    def _service(self, rate="7.00"):
        from .dtos import FiveServiceDTO

        return FiveServiceDTO(
            service_id=1, name="Instagram Followers", category="Instagram", type="Default", rate=Decimal(rate),
            min=10, max=100000, refill=False, cancel=False, platform="instagram",
        )

    def _plan(self, price="59.90"):
        from .services.quality import QualityPlan

        return QualityPlan("premium_elite", "Premium Elite", "💎", 90, Decimal(price), "", 5, "")

    def _policy(self, fx="5.65", **pricing):
        from .services.pricing import PricingPolicy

        with self.settings(API_FIVE_PRICING={**TEST_PRICING, **pricing}):
            return PricingPolicy.from_settings(fx_rate=fx)

    def test_plan_price_when_above_floor(self):
        result = self._policy().price(self._service(rate="2.00"), 1000, self._plan())  # custo R$ 11,30
        self.assertEqual((result.cost_brl, result.price, result.tier), (Decimal("11.30"), Decimal("59.90"), "premium_elite"))

    def test_floor_protects_expensive_services(self):
        # US$ 7,00 x 5,65 = R$ 39,55; piso 50% = R$ 59,33 > plano R$ 29,90
        result = self._policy().price(self._service(), 1000, self._plan("29.90"))
        self.assertEqual((result.cost_brl, result.price), (Decimal("39.55"), Decimal("59.33")))

    def test_plan_price_is_proportional(self):
        self.assertEqual(self._policy().price(self._service(rate="1"), 500, self._plan("29.90")).price, Decimal("14.95"))

    def test_optional_min_and_ending_only_increase(self):
        policy = self._policy(min_order_price="9.90", price_ending="0.90")
        self.assertEqual(policy.price(self._service(rate="1"), 100, self._plan("29.90")).price, Decimal("9.90"))
        self.assertEqual(policy.price(self._service(rate="1"), 500, self._plan("29.90")).price, Decimal("15.90"))  # 14,95 -> 15,90

    def test_volume_discount_applies_to_plan_price(self):
        policy = self._policy(volume_discounts=[[5000, 15], [10000, 25]])
        self.assertEqual(policy.price(self._service(rate="0.01"), 5000, self._plan("29.90")).price, Decimal("127.08"))
        self.assertEqual(policy.price(self._service(rate="0.01"), 10000, self._plan("29.90")).price, Decimal("224.25"))

    def test_rejects_negative_margin(self):
        with self.assertRaises(ValueError):
            self._policy(min_margin_percent="-10")


class QualityRankingTests(TestCase):
    """Nota 0-100, top 4 por tipo, ordem do melhor ao pior, faixas de plano e plataformas em breve."""

    SERVICES = [
        {"service": 1, "name": "Instagram Followers [Real] [Brazil] [Non Drop] [Fast]", "category": "Instagram Followers",
         "type": "Default", "rate": "3.00", "min": "100", "max": "500000", "refill": True, "cancel": True},
        {"service": 2, "name": "Instagram Followers [HQ] [30 Days Refill]", "category": "Instagram Followers",
         "type": "Default", "rate": "2.00", "min": "100", "max": "100000", "refill": True},
        {"service": 3, "name": "Instagram Followers [Mixed]", "category": "Instagram Followers",
         "type": "Default", "rate": "1.00", "min": "100", "max": "50000"},
        {"service": 4, "name": "Instagram Followers [Bots] [Cheap] [No Refill]", "category": "Instagram Followers",
         "type": "Default", "rate": "0.30", "min": "100", "max": "10000"},
        {"service": 5, "name": "Instagram Followers [Slow] [Bots]", "category": "Instagram Followers",
         "type": "Default", "rate": "0.20", "min": "100", "max": "5000"},
        {"service": 8, "name": "YouTube Subscribers [Real]", "category": "YouTube",
         "type": "Default", "rate": "7.00", "min": "100", "max": "5000", "refill": True},
    ]

    def setUp(self):
        cache.clear()

        class Client(FakeClient):
            def services(inner):
                return self.SERVICES

        patcher = mock.patch.object(ApiFiveService, "client_class", Client)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_top4_sorted_best_first(self):
        ranked = [r for r in ApiFiveService.ranked_services("instagram") if r.naming["kind"] == "followers"]
        self.assertEqual([r.rank for r in ranked], [1, 2, 3, 4])
        scores = [r.quality.score for r in ranked]
        self.assertEqual(scores, sorted(scores, reverse=True))
        self.assertEqual(ranked[0].service.service_id, 1)
        self.assertNotIn(4, [r.service.service_id for r in ranked])  # pior fica fora da vitrine
        self.assertEqual(ranked[0].quality.plan.key, "premium_elite")

    def test_likes_and_views_use_their_own_price_table(self):
        from .services.quality import plan_for, plan_for_kind

        essencial = plan_for(10)
        self.assertEqual(plan_for_kind(essencial, "likes").price_per_1000, Decimal("12.90"))
        self.assertEqual(plan_for_kind(essencial, "views").price_per_1000, Decimal("3.90"))
        self.assertEqual(plan_for_kind(essencial, "followers").price_per_1000, Decimal("29.90"))

    def test_plan_bands(self):
        from .services.quality import plan_for

        self.assertEqual([plan_for(s).key for s in (95, 80, 65, 10)], ["premium_elite", "profissional", "standard", "essencial"])

    def test_real_order_history_changes_rating(self):
        with mock.patch.object(ApiFiveService, "_history", staticmethod(lambda: {2: {"sent": 2, "total": 10}})):
            item = next(r for r in ApiFiveService.ranked_services("instagram") if r.service.service_id == 2)
        self.assertEqual(item.quality.criteria["avaliacoes"], 20)

    def test_only_showcased_services_are_sold(self):
        from .exceptions import ServiceNotFoundError

        with self.assertRaises(ServiceNotFoundError):
            ApiFiveService.get_ranked(4)

    def test_youtube_and_linkedin_are_coming_soon(self):
        platforms = {p["key"]: p["available"] for p in self.client.get("/api/five/platforms").json()["platforms"]}
        self.assertEqual((platforms["youtube"], platforms["linkedin"], platforms["instagram"]), (False, False, True))
        response = self.client.get("/api/five/services?platform=youtube").json()
        self.assertEqual((response["available"], response["services"]), (False, []))
        payload = {
            "service_id": 8, "quantity": 1000, "link": "https://www.youtube.com/@canal",
            "buyer_name": "Ana", "buyer_email": "ana@exemplo.com", "payment_method": "pix",
        }
        with self.settings(API_FIVE_FX=TEST_FX):
            r = self.client.post("/api/order", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(r.status_code, 404)


class ExchangeRateTests(TestCase):
    def setUp(self):
        cache.clear()

    def _rate(self, **fx):
        from .services.exchange_rate import get_usd_brl

        with self.settings(API_FIVE_FX={**TEST_FX, **fx}):
            return get_usd_brl()

    def test_fixed_rate(self):
        self.assertEqual(self._rate().rate, Decimal("5.65"))

    def test_missing_rate_blocks_prices(self):
        from .exceptions import ExchangeRateUnavailableError

        with self.assertRaises(ExchangeRateUnavailableError):
            self._rate(usd_brl="")

    def test_out_of_range_rate_is_rejected(self):
        from .exceptions import ExchangeRateUnavailableError

        for bad in ("1", "565", "abc"):
            with self.assertRaises(ExchangeRateUnavailableError):
                self._rate(usd_brl=bad)

    def test_auto_mode_uses_current_quote_and_falls_back(self):
        import requests

        ok = mock.Mock(status_code=200)
        ok.json.return_value = {"USDBRL": {"bid": "5.7123"}}
        with mock.patch("core.services.exchange_rate.requests.get", return_value=ok):
            self.assertEqual(self._rate(mode="auto").rate, Decimal("5.7123"))

        cache.delete("fx:usd_brl:v1")  # expira o cache curto; a última cotação boa continua
        with mock.patch("core.services.exchange_rate.requests.get", side_effect=requests.Timeout()):
            result = self._rate(mode="auto")
        self.assertEqual((result.rate, result.source), (Decimal("5.7123"), "auto-fallback"))

    def test_services_endpoint_returns_503_without_rate(self):
        with mock.patch.object(ApiFiveService, "client_class", FakeClient), self.settings(
            API_FIVE_FX={**TEST_FX, "usd_brl": ""}
        ):
            response = self.client.get("/api/five/services?platform=instagram")
        self.assertEqual(response.status_code, 503)


@override_settings(FRONTEND_URL="https://instaboost.vercel.app", BACKEND_PUBLIC_URL="https://instaboost-api.onrender.com")
class PaymentPreferenceTests(TestCase):
    def test_preference_has_return_pages_and_webhook(self):
        from .services.payment_service import PaymentService

        order = Order.objects.create(
            buyer_name="Ana", buyer_email="ana@exemplo.com", payment_method="pix",
            service_name="Seguidores", quantity=1000, price=Decimal("39.90"),
        )
        with mock.patch("core.services.payment_service.MercadoPagoService.create_preference") as create:
            create.return_value = {"status": 201, "response": {}}
            PaymentService.create_preference({"orderId": order.id})
        data = create.call_args.args[0]
        self.assertEqual(data["back_urls"]["success"], "https://instaboost.vercel.app/success")
        self.assertEqual(data["auto_return"], "approved")
        self.assertEqual(data["notification_url"], "https://instaboost-api.onrender.com/api/payment/webhook/")
        self.assertEqual(data["items"][0]["currency_id"], "BRL")

    def test_healthz(self):
        self.assertEqual(self.client.get("/healthz").json(), {"status": "ok"})


@override_settings(
    TELEGRAM_BOT_TOKEN="123:abc", TELEGRAM_CHAT_ID="42",
    API_FIVE_FX=TEST_FX, API_FIVE_PRICING=TEST_PRICING, API_FIVE_QUALITY=TEST_QUALITY,
    API_FIVE_ALERTS={"low_balance_threshold": "20", "repeat_hours": 6, "max_attempts": 2, "stuck_after_minutes": 10},
)
class AlertsAndRetryTests(TestCase):
    """Telegram: saldo baixo, venda bloqueada, pedido sem envio e reenvio automático."""

    def setUp(self):
        cache.clear()
        FakeClient.balance_value = "10.00"
        FakeClient.orders = []
        patcher = mock.patch.object(ApiFiveService, "client_class", FakeClient)
        patcher.start()
        self.addCleanup(patcher.stop)
        sender = mock.patch("core.services.notifier.requests.post")
        self.post = sender.start()
        self.post.return_value = mock.Mock(status_code=200, json=lambda: {"ok": True})
        self.addCleanup(sender.stop)

    def messages(self):
        return [c.kwargs["data"]["text"] for c in self.post.call_args_list]

    def _paid_order(self, **extra):
        return Order.objects.create(
            buyer_name="Ana", buyer_email="ana@exemplo.com", payment_method="pix", link="https://instagram.com/a",
            service_id=101, service_name="Seguidores", quantity=1000, price=Decimal("40.00"),
            provider_cost=Decimal("2.50"), payment_status="paid", **extra,
        )

    def test_low_balance_alert_is_sent_once_and_cleared(self):
        from .services import monitor

        monitor.run()
        monitor.run()
        low = [m for m in self.messages() if "Saldo baixo" in m]
        self.assertEqual(len(low), 1)  # não repete antes de repeat_hours

        FakeClient.balance_value = "100.00"
        cache.clear()
        monitor.run()
        self.assertTrue(any("normalizado" in m for m in self.messages()))

    def test_failed_order_alerts_and_is_retried_after_recharge(self):
        from .fulfillment import dispatch_order_to_api_five
        from .services import monitor

        order = self._paid_order()
        FakeClient.balance_value = "1.00"
        dispatch_order_to_api_five(order.id)
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, Order.FULFILLMENT_FAILED)
        self.assertTrue(any("NÃO enviado" in m and f"#{order.id}" in m for m in self.messages()))

        monitor.run()  # ainda sem saldo: não tenta de novo
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_attempts, 1)

        FakeClient.balance_value = "100.00"
        cache.clear()
        monitor.run()  # recarregou: reenvia sozinho
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_status, Order.FULFILLMENT_SENT)
        self.assertTrue(any("enviado</b> ao fornecedor" in m for m in self.messages()))

    def test_gives_up_after_max_attempts_for_other_errors(self):
        from .fulfillment import dispatch_order_to_api_five
        from .services import monitor

        order = self._paid_order(service_id=999999)  # serviço que não existe mais na API
        FakeClient.balance_value = "100.00"
        dispatch_order_to_api_five(order.id)
        monitor.run()
        monitor.run()  # já atingiu max_attempts=2: não tenta mais
        order.refresh_from_db()
        self.assertEqual(order.fulfillment_attempts, 2)
        self.assertTrue(any("desistiu" in m for m in self.messages()))

    def test_blocked_sale_alert(self):
        FakeClient.balance_value = "0.10"
        payload = {
            "service_id": 101, "quantity": 1000, "link": "https://www.instagram.com/perfil",
            "buyer_name": "Ana", "buyer_email": "ana@exemplo.com", "payment_method": "pix",
        }
        response = self.client.post("/api/order", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 409)
        self.assertTrue(any("Venda bloqueada" in m for m in self.messages()))

    def test_telegram_failure_never_breaks_the_flow(self):
        import requests

        from .fulfillment import dispatch_order_to_api_five

        self.post.side_effect = requests.ConnectionError()
        FakeClient.balance_value = "1.00"  # falha no envio + Telegram fora do ar
        failed = dispatch_order_to_api_five(self._paid_order().id)
        self.assertEqual(failed.fulfillment_status, Order.FULFILLMENT_FAILED)
        FakeClient.balance_value = "100.00"
        cache.clear()
        sent = dispatch_order_to_api_five(self._paid_order().id)
        self.assertEqual(sent.fulfillment_status, Order.FULFILLMENT_SENT)

    def test_messages_escape_html(self):
        from .services import notifier

        self.assertEqual(notifier.escape("<b>x</b> & y"), "&lt;b&gt;x&lt;/b&gt; &amp; y")
