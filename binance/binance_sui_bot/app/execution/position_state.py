from dataclasses import dataclass


@dataclass
class PaperPosition:
    entry_price: float
    quantity: float
    stop_price: float
    tp_price: float
    is_open: bool = True

    def check_exit(self, candle: dict) -> str | None:
        low = float(candle["low"])
        high = float(candle["high"])

        if low <= self.stop_price:
            self.is_open = False
            return "stop_loss"

        if high >= self.tp_price:
            self.is_open = False
            return "take_profit"

        return None
