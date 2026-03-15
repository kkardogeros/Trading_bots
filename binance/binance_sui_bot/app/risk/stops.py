def compute_stop_price(
    entry_price: float,
    pullback_low: float,
    sl_hard_cap_pct: float,
    stop_buffer_pct: float,
) -> tuple[float, str]:
    structural_stop = pullback_low * (1 - stop_buffer_pct)
    hard_cap_stop = entry_price * (1 - sl_hard_cap_pct)

    if structural_stop >= hard_cap_stop:
        return structural_stop, "structural"

    return hard_cap_stop, "hard_cap"
