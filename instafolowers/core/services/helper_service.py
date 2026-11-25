import json

class HelperService:

    @staticmethod
    def parse_webhook_request(request):

        body = {}

        try:
            if request.body:
                body = json.loads(
                    request.body.decode("utf-8")
                )
        except:
            pass

        topic = (
            request.GET.get("topic")
            or body.get("type")
            or body.get("topic")
        )

        payment_id = (
            request.GET.get("id")
            or request.GET.get("data.id")
            or body.get("data", {}).get("id")
            or body.get("id")
            or body.get("collection_id")
        )

        merchant_order_id = None

        if topic == "merchant_order":
            merchant_order_id = payment_id

        return (
            topic,
            payment_id,
            merchant_order_id,
            body
        )

    @staticmethod
    def resolve_back_urls(base):

        base = base.rstrip("/")

        return {
            "success": f"{base}/success/",
            "failure": f"{base}/failure/",
            "pending": f"{base}/pending/"
        }