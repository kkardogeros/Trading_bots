import asyncio

from app.config import settings
from app.exchange.symbol_context import SymbolContext
from app.execution.reconciliation import reconcile_state
from app.logger import setup_logger
from app.market.binance_ws import BinanceMarketWS
from app.market.candle_store import CandleStore
from app.execution.executor import build_trade_plan
from app.execution.paper_engine import log_paper_trade
from app.strategy.entry_logic import evaluate_entry
from app.strategy.regime import evaluate_regime
from app.execution.position_state import PaperPosition
from app.exchange.exchange_info import fetch_latest_closed_kline
from app.exchange.exchange_info import fetch_historical_klines
from app.execution.trade_journal import append_trade_event
from app.notifications import send_telegram_message
from pathlib import Path
import json
from datetime import datetime, UTC

class TradingBot:

    def __init__(self):
        self.logger = setup_logger(settings.LOG_LEVEL)
        self.symbol_context = SymbolContext()
        self.candle_store = CandleStore()
        self.reconciliation = None
        self.has_open_position = False
        self.paper_position = None
        self.last_stop_time = None
        self.trades_today = 0
        self.trades_day = None
        self.last_processed_open_time = {
            "15m": None,
            "1h": None,
        }    
        self.last_heartbeat_ts = None

    def startup(self):
        self.logger.info("Bot startup initiated")

        self.reconciliation = reconcile_state()

        self.logger.info(f"Reconciliation result: {self.reconciliation}")
        self.logger.info(f"Loaded symbol context: {self.symbol_context}")

        self.logger.info("Bot startup completed")
        send_telegram_message(
            f"🤖 BOT STARTED\n"
            f"Symbol: {settings.SYMBOL}\n"
            f"Mode: PAPER\n"
            f"Host: VPS\n"
            f"Status: running"
        )

    async def on_candle(self, candle: dict):
        try:
        
            timeframe = candle["timeframe"]

            open_time = candle.get("open_time")

            if open_time is not None:
                last = self.last_processed_open_time.get(timeframe)

                if last is not None and open_time <= last:
                    return

            self.last_processed_open_time[timeframe] = open_time

            if not candle["is_closed"]:
                return

            self.candle_store.append(timeframe, candle)
            # check open paper position
            if self.paper_position and self.paper_position.is_open:
                exit_reason = self.paper_position.check_exit(candle)

                if exit_reason:
                    self.logger.info(
                        f"PAPER POSITION CLOSED reason={exit_reason} "
                        f"entry={self.paper_position.entry_price}"
                    )
                    send_telegram_message(
                        f"📉 PAPER POSITION CLOSED\n"
                        f"Symbol: {settings.SYMBOL}\n"
                        f"Reason: {exit_reason}\n"
                        f"Entry: {self.paper_position.entry_price}\n"
                        f"Close: {float(candle['close'])}\n"
                        f"TP: {self.paper_position.tp_price}\n"
                        f"SL: {self.paper_position.stop_price}"
                    )

                    if exit_reason == "stop_loss":
                        realized_close_price = self.paper_position.stop_price
                    elif exit_reason == "take_profit":
                        realized_close_price = self.paper_position.tp_price
                    else:
                        realized_close_price = float(candle["close"])

                    append_trade_event({
                        "type": "close",
                        "symbol": settings.SYMBOL,
                        "reason": exit_reason,
                        "entry_price": self.paper_position.entry_price,
                        "tp_price": self.paper_position.tp_price,
                        "sl_price": self.paper_position.stop_price,
                        "close_price": realized_close_price,
                    })

                    if exit_reason == "stop_loss":
                        import time
                        self.last_stop_time = time.time()

                    self.paper_position = None
                    self.has_open_position = False

            self.logger.info(
                f"Candle closed {timeframe} close={candle['close']}"
            )
            if timeframe != "15m":
                return

            candles_15m = self.candle_store.get_candles("15m")
            candles_1h = self.candle_store.get_candles("1h")

            if len(candles_1h) >= settings.EMA_SLOW_1H:
                regime = evaluate_regime(candles_1h)

                self.logger.info(
                  f"Regime status | bullish={regime.is_bullish} "
                    f"ema_fast={regime.ema_fast} "
                    f"ema_slow={regime.ema_slow} "
                    f"slope={regime.slope_value} "
                    f"last_close={regime.last_close}"
                )

                signal = evaluate_entry(candles_15m, regime)

                if not signal.is_valid:
                   self.logger.info(
                       f"Entry rejected | reason={signal.reason} "
                       f"breakout_level={signal.breakout_level} "
                       f"confirmation={signal.confirmation_close} "
                       f"pullback_low={signal.pullback_low}"
                   )
                   return

            else:
                self.logger.info("FORCED TEST SIGNAL ACTIVATED - warmup bypass")

                class ForcedSignal:
                    is_valid = True
                    confirmation_close = float(candle["close"])
                    pullback_low = float(candle["close"]) * 0.998

                signal = ForcedSignal()

            if self.has_open_position:
                self.logger.info("Signal ignored — position already open")
                return
        
            # cooldown after stop loss
            if self.last_stop_time is not None:
                import time
                elapsed = time.time() - self.last_stop_time
                cooldown_seconds = settings.COOLDOWN_AFTER_STOP_MIN * 60

                if elapsed < cooldown_seconds:
                    self.logger.info("Signal ignored — cooldown active")
                    return
        
        except Exception as e:
            self.logger.error(f"on_candle failed: {e}")
    
    # max trades per day guard
        import datetime

        today = datetime.date.today()

        if self.trades_day != today:
            self.trades_day = today
            self.trades_today = 0

        if self.trades_today >= settings.MAX_TRADES_PER_DAY:
            self.logger.info("Signal ignored — max trades per day reached")
            return

        plan = build_trade_plan(
            capital_usdc=650,
            entry_price=signal.confirmation_close,
            pullback_low=signal.pullback_low,
            risk_per_trade_pct=settings.RISK_PER_TRADE_PCT,
            sl_hard_cap_pct=settings.SL_HARD_CAP_PCT,
            stop_buffer_pct=0.001,
            tp_pct=settings.TP_PCT,
            tick_size=self.symbol_context.tick_size,
            step_size=self.symbol_context.step_size,
            min_qty=self.symbol_context.min_qty,
        )

        log_paper_trade(self.logger, plan)

        self.paper_position = PaperPosition(
            entry_price=plan["entry_order"]["price"],
            quantity=plan["entry_order"]["quantity"],
            stop_price=plan["oco_prices"]["stop_trigger"],
            tp_price=plan["oco_prices"]["tp_price"],
        )
        append_trade_event({
            "type": "open",
            "symbol": settings.SYMBOL,
            "entry_price": self.paper_position.entry_price,
            "quantity": self.paper_position.quantity,
            "tp_price": self.paper_position.tp_price,
            "sl_price": self.paper_position.stop_price,
        })
        self.logger.info(
            f"PAPER POSITION OPENED entry={self.paper_position.entry_price} "
            f"qty={self.paper_position.quantity} "
            f"tp={self.paper_position.tp_price} "
            f"sl={self.paper_position.stop_price}"
        )
        send_telegram_message(
            f"📈 PAPER POSITION OPENED\n"
            f"Symbol: {settings.SYMBOL}\n"
            f"Entry: {self.paper_position.entry_price}\n"
            f"Qty: {self.paper_position.quantity}\n"
            f"TP: {self.paper_position.tp_price}\n"
            f"SL: {self.paper_position.stop_price}"
        )

        self.has_open_position = True

        import datetime

        today = datetime.date.today()

        if self.trades_day != today:
            self.trades_day = today
            self.trades_today = 0

            self.trades_today += 1

    async def on_reconnect(self):
        self.logger.info("Running reconnect recovery")

        try:
            k15 = fetch_latest_closed_kline(settings.SYMBOL, "15m")
            k1h = fetch_latest_closed_kline(settings.SYMBOL, "1h")

            self.candle_store.append("15m", k15)
            self.candle_store.append("1h", k1h)

            self.logger.info("Reconnect recovery completed")

        except Exception as e:
            self.logger.warning(f"Reconnect recovery failed: {e}")

    async def heartbeat_loop(self):
        import asyncio
        import time

        while True:
            self.last_heartbeat_ts = time.time()
            self.logger.info(
                f"BOT HEARTBEAT OK | open_position={self.has_open_position} | "
                f"trades_today={self.trades_today}"
            )
            self.write_status_snapshot()
            await asyncio.sleep(settings.HEARTBEAT_INTERVAL_SEC)

    def write_status_snapshot(self) -> None:
        snapshot_file = Path("/root/trading_bots/binance/binance_sui_bot/bot_status.json")

        data = {
            "ts": datetime.now(UTC).isoformat(),
            "symbol": settings.SYMBOL,
            "open_position": self.has_open_position,
            "trades_today": self.trades_today,
            "paper_position": {
                "entry_price": self.paper_position.entry_price,
                "quantity": self.paper_position.quantity,
                "tp_price": self.paper_position.tp_price,
                "sl_price": self.paper_position.stop_price,
            } if self.paper_position else None,
        }

        snapshot_file.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    async def run(self):

        self.startup()

        # Historical preload for indicators
        try:
            h15 = fetch_historical_klines(settings.SYMBOL, "15m", 200)
            h1 = fetch_historical_klines(settings.SYMBOL, "1h", 200)

            for c in h15:
                self.candle_store.append("15m", c)

            for c in h1:
                self.candle_store.append("1h", c)

            self.logger.info("Historical candles preloaded")

        except Exception as e:
            self.logger.warning(f"Historical preload failed: {e}")

        # REST backfill for last closed candles
        try:
            k15 = fetch_latest_closed_kline(settings.SYMBOL, "15m")
            k1h = fetch_latest_closed_kline(settings.SYMBOL, "1h")

            self.candle_store.append("15m", k15)
            self.candle_store.append("1h", k1h)

            self.logger.info("Backfilled latest closed candles via REST")

        except Exception as e:
            self.logger.warning(f"Candle backfill failed: {e}")

        ws = BinanceMarketWS(
            symbol=settings.SYMBOL,
            on_candle=self.on_candle,
            on_reconnect=self.on_reconnect,
        )

        await asyncio.gather(
            ws.connect(),
            self.heartbeat_loop(),
        )


def run_bot():
    bot = TradingBot()
    asyncio.run(bot.run())
