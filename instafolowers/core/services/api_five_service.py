from ..fulfillment import dispatch_order_to_api_five


class ApiFiveService:

    @staticmethod
    def send_order(order_id, api):

        return dispatch_order_to_api_five(
            order_id,
            api
        )