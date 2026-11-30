"""Сервісний шар: бізнес-логіка автопарку (GRASP: Controller, Information Expert)."""


class ServiceError(Exception):
    """Помилка бізнес-логіки, яку можна показати користувачу."""


class NotFoundError(ServiceError):
    pass
