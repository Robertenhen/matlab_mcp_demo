class ProductError(Exception):
    """Base error that callers can turn into a tool error."""


class InvalidInput(ProductError):
    pass


class NotFound(ProductError):
    pass


class InvalidTransition(ProductError):
    pass


class VerificationRequired(ProductError):
    pass


class BackendError(ProductError):
    pass


class BackendRejected(BackendError):
    pass
