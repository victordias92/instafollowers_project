import logging

# Atributos padrão de LogRecord; tudo que não estiver aqui veio de `extra=`.
_STANDARD_ATTRS = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "extra_fields"}
# Nunca escrever estes campos em log, mesmo se alguém passar por engano.
_REDACTED = {"key", "api_key", "token", "access_token", "password", "secret"}


class ExtraFieldsFilter(logging.Filter):
    """Transforma os campos de `extra=` em pares key=value no fim da linha de log."""

    def filter(self, record):
        pairs = []
        for name, value in vars(record).items():
            if name in _STANDARD_ATTRS:
                continue
            if name.lower() in _REDACTED:
                value = "***"
            pairs.append(f"{name}={value}")
        record.extra_fields = " ".join(sorted(pairs))
        return True
