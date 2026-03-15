import json
from pathlib import Path
from datetime import datetime, UTC


JOURNAL_FILE = Path("trade_journal.jsonl")


def append_trade_event(event: dict) -> None:
    enriched = {
        "ts": datetime.now(UTC).isoformat(),
        **event,
    }

    with JOURNAL_FILE.open("a", encoding="utf-8") as f:
        f.write(json.dumps(enriched) + "\n")
