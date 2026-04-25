class AppError(Exception):
    """Базовая ошибка приложения."""


class ConflictError(AppError):
    """Конфликт состояния (например, email уже занят)."""


class UnauthorizedError(AppError):
    """Неверные учётные данные или невалидный токен."""


class ForbiddenError(AppError):
    """Действие запрещено для текущего пользователя."""


class NotFoundError(AppError):
    """Запрашиваемый объект не найден."""


class ExternalServiceError(AppError):
    """Ошибка внешнего сервиса (OpenRouter и т.п.)."""
