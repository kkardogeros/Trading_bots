import json
from pathlib import Path

JOURNAL_FILE = Path("trade_journal.jsonl")


def load_events():
    if not JOURNAL_FILE.exists():
        return []

    events = []
    with JOURNAL_FILE.open() as f:
        for line in f:
            events.append(json.loads(line))

    return events


def main():
    events = load_events()

    opens = [e for e in events if e.get("type") == "open"]
    closes = [e for e in events if e.get("type") == "close"]

    open_position = len(opens) > len(closes)
    last_event = events[-1] if events else None

    print("Open position:", open_position)
    print("Open events:", len(opens))
    print("Close events:", len(closes))
    print("Total events:", len(events))
    print("Last event:", last_event)


if __name__ == "__main__":
    main()
