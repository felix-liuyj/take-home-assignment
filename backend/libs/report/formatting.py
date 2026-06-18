from __future__ import annotations

from decimal import Decimal


def decimal_text(value: Decimal, places: int = 1) -> str:
    quant = Decimal("1") if places == 0 else Decimal("1").scaleb(-places)
    text = str(value.quantize(quant))
    if "." in text:
        text = text.rstrip("0").rstrip(".")
    return text


def money_text(value: Decimal) -> str:
    return decimal_text(value, 1)


def percent_text(value: Decimal) -> str:
    return f"{decimal_text(value, 1)}%"
