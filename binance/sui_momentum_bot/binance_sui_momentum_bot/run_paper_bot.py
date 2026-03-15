from app.paper_trader import run_paper_bot
from app.daily_report import generate_daily_report
from datetime import datetime

if __name__ == "__main__":
    now = datetime.utcnow()

    if now.hour == 0 and now.minute < 5:
        generate_daily_report()

    run_paper_bot()
