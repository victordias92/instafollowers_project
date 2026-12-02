import json
from decimal import Decimal
from unittest import mock

from django.core.cache import cache
from django.test import TestCase, override_settings

from .exceptions import InsufficientBalanceError, OrderValidationError
from .models import Order
from .services.api_five_service import ApiFiveService

# Política de preço previsível para os testes (sem mínimo e sem final ",90").
TEST_PRICING = {
    "fx_rate": "1",
    "min_order_price": "0",
    "price_ending": "",
    "default_tier": "standard",
    "tiers": [
        {"key": "premium", "markup_percent": "100", "keywords": ["premium", "hq", "real"], "match_refill": True},
        {"key": "standard", "markup_percent": "75", "keywords": []},
    ],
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


@override_settings(API_FIVE_PRICING=TEST_PRICING, API_FIVE_EXPOSE_BALANCE=True)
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
        service = ApiFiveService.get_service(101)
        # Serviço 101 tem refill -> nível premium (100%): custo 2,50 -> preço 5,00
        self.assertEqual(ApiFiveService.calculate_amount(service, 1000), Decimal("5.00"))
        self.assertEqual(ApiFiveService.calculate_cost(service, 50), Decimal("0.1250"))

    def test_quote_reports_balance_after(self):
        quote = ApiFiveService.quote(101, 2000)
        self.assertEqual(quote.amount, Decimal("10.00"))
        self.assertEqual(quote.balance_after, Decimal("5.0000"))
        self.assertTrue(quote.sufficient)

    def test_quantity_out_of_range(self):
        with self.assertRaises(OrderValidationError):
            ApiFiveService.quote(101, 10)

    def test_insufficient_balance_blocks(self):
        FakeClient.balance_value = "1.00"
        with self.assertRaises(InsufficientBalanceError):
            ApiFiveService.ensure_balance(Decimal("2"))


@override_settings(API_FIVE_PRICING=TEST_PRICING)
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
        self.assertEqual(order.price, Decimal("5.00"))
        self.assertEqual(order.pricing_tier, "premium")
        self.assertEqual(order.markup_percent, Decimal("100"))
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


@override_settings(API_FIVE_PRICING=TEST_PRICING, API_FIVE_PACKAGE_TIERS=[100, 500, 1000, 2500, 5000, 10000])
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
        for field in ("rate", "min", "max", "category", "type", "name"):
            self.assertNotIn(field, item)
        self.assertTrue(item["display_name"].startswith("Seguidores para Instagram"))
        self.assertIn({"quantity": 1000, "price": "5.00"}, item["packages"])

    def test_order_rejects_quantity_outside_packages(self):
        payload = {
            "service_id": 101, "quantity": 1234, "link": "https://www.instagram.com/perfil",
            "buyer_name": "Ana", "buyer_email": "ana@exemplo.com", "payment_method": "pix",
        }
        response = self.client.post("/api/order", data=json.dumps(payload), content_type="application/json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("quantity", response.json()["errors"])


class PricingPolicyTests(TestCase):
    """Regras de margem: premium 100%, padrão 75%, mínimo e final ",90"."""

    def _service(self, name="Instagram Followers", refill=False, rate="10"):
        from .dtos import FiveServiceDTO

        return FiveServiceDTO(
            service_id=1, name=name, category="Instagram", type="Default", rate=Decimal(rate),
            min=10, max=100000, refill=refill, cancel=False, platform="instagram",
        )

    def _policy(self, **overrides):
        from .services.pricing import PricingPolicy

        with self.settings(API_FIVE_PRICING={**TEST_PRICING, **overrides}):
            return PricingPolicy.from_settings()

    def test_standard_tier_applies_75_percent(self):
        result = self._policy().price(self._service(), 1000)  # custo 10,00
        self.assertEqual((result.tier, result.price), ("standard", Decimal("17.50")))

    def test_quality_keyword_applies_premium(self):
        result = self._policy().price(self._service(name="Instagram Followers [HQ]"), 1000)
        self.assertEqual((result.tier, result.price), ("premium", Decimal("20.00")))

    def test_refill_applies_premium(self):
        self.assertEqual(self._policy().price(self._service(refill=True), 1000).tier, "premium")

    def test_keyword_must_be_whole_word(self):
        # "really" não deve casar com a palavra-chave "real"
        self.assertEqual(self._policy().price(self._service(name="Really fast followers"), 1000).tier, "standard")

    def test_fx_rate_converts_before_markup(self):
        result = self._policy(fx_rate="5").price(self._service(), 1000)  # 10 USD -> 50 BRL -> +75%
        self.assertEqual((result.cost_brl, result.price), (Decimal("50.00"), Decimal("87.50")))

    def test_min_price_and_ending(self):
        policy = self._policy(min_order_price="4.90", price_ending="0.90")
        self.assertEqual(policy.price(self._service(), 10).price, Decimal("4.90"))  # custo 0,10
        self.assertEqual(policy.price(self._service(), 1000).price, Decimal("17.90"))  # 17,50 -> 17,90
        self.assertEqual(policy.price(self._service(rate="10.53"), 1000).price, Decimal("18.90"))  # 18,43 -> 18,90

    def test_price_never_below_cost(self):
        policy = self._policy(min_order_price="4.90", price_ending="0.90")
        for qty in (10, 99, 1000, 3333, 100000):
            result = policy.price(self._service(rate="7.77"), qty)
            self.assertGreaterEqual(result.price, result.cost_brl * Decimal("1.75"))

    def test_rejects_negative_markup(self):
        with self.assertRaises(ValueError):
            self._policy(tiers=[{"key": "standard", "markup_percent": "-10"}])
