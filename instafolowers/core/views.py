import json
import traceback
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt

from rest_framework.views import APIView
from rest_framework.response import Response

from .api_five import Api

from .services.order_service import OrderService
from .services.payment_service import PaymentService
from .services.webhook_service import WebhookService
from .services.helper_service import HelperService
from .services.api_five_service import ApiFiveService

import os

api = Api(
    api_key=os.getenv("API_FIVE_KEY")
)


class CreatePreferenceView(APIView):

    def post(self, request):

        result = PaymentService.create_preference(
            request.data
        )
        print(result)
        return Response(
                result["response"],
                status=result["status"]
            )


@csrf_exempt
def CreateOrder(request):

    if request.method != "POST":
        return JsonResponse(
            {"message": "Método não permitido"},
            status=405
        )

    try:

        data = json.loads(
            request.body.decode("utf-8")
        )

        order = OrderService.create_order(data)

        return JsonResponse(
            {
                "message": "Pedido salvo com sucesso",
                "orderId": order.id
            },
            status=201
        )

    except Exception as e:

        return JsonResponse(
            {
                "message": f"Erro ao salvar pedido: {str(e)}"
            },
            status=500
        )


@csrf_exempt
def emitir_ordem_api_five(request, order_id):

    if request.method not in ["POST", "GET"]:

        return JsonResponse(
            {"error": "Método não permitido"},
            status=405
        )

    try:

        result = ApiFiveService.send_order(
            order_id,
            api
        )

        return JsonResponse(
            result,
            status=201
        )

    except Exception as e:

        return JsonResponse(
            {
                "error": str(e)
            },
            status=500
        )


@csrf_exempt
def payment_webhook(request):
    print("WEBHOOK CHAMADO")
    if request.method not in ["GET", "POST"]:

        return JsonResponse(
            {"status": "invalid method"},
            status=405
        )

    try:

        (
            topic,
            payment_id,
            merchant_order_id,
            body
        ) = HelperService.parse_webhook_request(
            request
        )
        if topic != "payment":
            return JsonResponse(
                {
                    "status": "ignored",
                    "topic": topic
                },
                status=200
            )
        result = WebhookService.process(
            payment_id,
            api
        )

        return JsonResponse(
    {
        "status": "success",
        "order_id": result.id,
        "payment_status": result.payment_status
    },
    status=200
)
    except Exception as e:
        traceback.print_exc()
        print("ERRO:", repr(e))

        return JsonResponse({
            "status": "error",
            "detail": str(e)
        }, status=500)


@csrf_exempt
def verify_payment(request):

    if request.method != "POST":

        return JsonResponse(
            {"error": "Método não permitido"},
            status=405
        )

    try:

        payload = json.loads(
            request.body.decode("utf-8")
        )

        payment_id = (
            payload.get("paymentId")
            or payload.get("collection_id")
        )

        if not payment_id:

            return JsonResponse(
                {
                    "error": "paymentId required"
                },
                status=400
            )

        result = PaymentService.verify_payment(
            payment_id=payment_id,
            api=api
        )

        return JsonResponse(
            result,
            status=200
        )

    except Exception as e:

        return JsonResponse(
            {
                "error": "internal error",
                "detail": str(e)
            },
            status=500
        )


def success(request):
    return render(
        request,
        "success.html"
    )


def failure(request):
    return render(
        request,
        "failure.html"
    )


def pending(request):
    return render(
        request,
        "pending.html"
    )


def home(request):
    return render(
        request,
        "index.html"
    )