from decimal import Decimal, ROUND_DOWN


def round_down_to_step(value: float, step: float) -> float:
    value_dec = Decimal(str(value))
    step_dec = Decimal(str(step))

    if step_dec <= 0:
        raise ValueError("step must be > 0")

    rounded = (value_dec // step_dec) * step_dec
    return float(rounded.quantize(step_dec, rounding=ROUND_DOWN))
