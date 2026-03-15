from app.exchange.symbol_context import SymbolContext

ctx = SymbolContext()

print(ctx)
print("symbol:", ctx.symbol)
print("step_size:", ctx.step_size)
print("tick_size:", ctx.tick_size)
print("min_notional:", ctx.min_notional)
