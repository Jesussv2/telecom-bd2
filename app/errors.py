"""Errores de dominio compartidos por las interfaces."""


class BusinessError(ValueError):
    pass


class ConcurrentChange(BusinessError):
    pass
