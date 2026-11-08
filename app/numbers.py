"""Decimales BSON sin conversión intermedia a punto flotante binario."""
from decimal import Decimal, localcontext
from bson.decimal128 import Decimal128


def decimal_value(value):
    if isinstance(value, Decimal128):
        return value.to_decimal()
    if isinstance(value, dict) and set(value) == {'$numberDecimal'}:
        value = value['$numberDecimal']
    return value if isinstance(value, Decimal) else Decimal(str(value))


def bson_decimal(value):
    number = decimal_value(value)
    if not number.is_finite():
        raise ValueError('El número debe ser finito.')
    # El constructor rechaza precisión/exponente que exijan redondeo o desborden.
    return Decimal128(number)


def exact_total(values):
    numbers = [decimal_value(value) for value in values]
    if any(not value.is_finite() for value in numbers):
        raise ValueError('El conjunto contiene valores no finitos.')
    if not numbers:
        return Decimal(0)
    lowest = min(value.as_tuple().exponent for value in numbers)
    highest = max(value.adjusted() for value in numbers)
    with localcontext() as context:
        context.prec = max(34, highest - lowest + len(str(len(numbers))) + 2)
        return sum(numbers, Decimal(0))
