"""Exceções de domínio da integração com a API Five e do fluxo de compra.

Cada exceção carrega uma mensagem amigável (`user_message`), que pode ser exibida
ao cliente, separada do detalhe técnico, que fica só nos logs.
"""


class ApiFiveError(Exception):
    """Erro genérico retornado pela API Five ou na comunicação com ela."""

    http_status = 502
    user_message = "Não foi possível falar com o fornecedor agora. Tente novamente em instantes."

    def __init__(self, detail: str = "", *, user_message: str | None = None):
        super().__init__(detail or self.user_message)
        self.detail = detail
        if user_message:
            self.user_message = user_message


class ApiFiveTimeoutError(ApiFiveError):
    http_status = 504
    user_message = "O fornecedor demorou para responder. Tente novamente em instantes."


class ApiFiveAuthError(ApiFiveError):
    # Falha de credencial é problema nosso, não do cliente: não revelamos o motivo.
    http_status = 503
    user_message = "Serviço temporariamente indisponível. Nossa equipe já foi avisada."


class ApiFiveNotConfiguredError(ApiFiveAuthError):
    pass


class ExchangeRateUnavailableError(ApiFiveError):
    """Sem cotação USD/BRL válida: preferimos não vender a cobrar em dólar como se fosse real."""

    http_status = 503
    user_message = "Preços temporariamente indisponíveis. Tente novamente em instantes."


class BalanceUnavailableError(ApiFiveError):
    http_status = 503
    user_message = "Não conseguimos confirmar a disponibilidade agora. Tente novamente em instantes."


class InsufficientBalanceError(Exception):
    http_status = 409
    user_message = (
        "No momento não temos capacidade para atender essa quantidade. "
        "Tente uma quantidade menor ou volte mais tarde."
    )


class ServiceNotFoundError(Exception):
    http_status = 404
    user_message = "Serviço não encontrado ou indisponível no momento."


class OrderValidationError(Exception):
    """Falha de validação de dados do pedido. `errors` é um dict campo -> mensagem."""

    http_status = 400
    user_message = "Verifique os dados do pedido."

    def __init__(self, errors: dict):
        super().__init__(str(errors))
        self.errors = errors
