"""Domain errors. Each one knows how it should be reported over HTTP."""


class AppError(Exception):
    status_code = 500
    detail = "Erro interno."


class CityNotFound(AppError):
    status_code = 404
    detail = "Cidade não encontrada."


class UpstreamError(AppError):
    status_code = 502
    detail = "Falha ao consultar a OpenWeather."


class UpstreamTimeout(AppError):
    status_code = 504
    detail = "A OpenWeather não respondeu a tempo."


class UpstreamRateLimited(AppError):
    status_code = 503
    detail = "Limite de chamadas da OpenWeather atingido."


class DatabaseUnavailable(AppError):
    status_code = 503
    detail = "Banco de dados indisponível."
