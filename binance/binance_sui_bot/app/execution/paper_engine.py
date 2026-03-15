def log_paper_trade(logger, plan: dict) -> None:
    logger.info("PAPER TRADE GENERATED")
    logger.info(f"entry_order={plan['entry_order']}")
    logger.info(f"stop_price={plan['stop_price']} stop_type={plan['stop_type']}")
    logger.info(f"oco_prices={plan['oco_prices']}")
