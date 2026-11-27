"""Runs the whole pipeline: fake inventory -> SQLite -> metrics -> AI summary -> dashboard data."""
from pathlib import Path

from src.ai_summary import summarize
from src.analysis import build_metrics, save_json
from src.generate_data import REF_DATE, generate_inventory, write_db

ROOT = Path(__file__).resolve().parent
DB_PATH = ROOT / "data" / "inventario.db"
DOCS = ROOT / "docs"


def main() -> None:
    df = generate_inventory(ref=REF_DATE)
    write_db(df, DB_PATH)
    print(f"Inventory: {len(df)} assets -> {DB_PATH.relative_to(ROOT)}")

    metrics = build_metrics(DB_PATH, REF_DATE)
    save_json(metrics, DOCS / "data.json")
    print("Metrics -> docs/data.json")

    try:
        summary = summarize(metrics)
    except Exception as exc:  # network, quota or bad response: keep the last good summary
        print(f"AI summary failed ({exc}) - keeping existing docs/summary.json")
        return
    if summary is None:
        print("GEMINI_API_KEY not set - keeping existing docs/summary.json")
        return
    save_json(summary, DOCS / "summary.json")
    print(f"AI summary ({summary['model']}) -> docs/summary.json")


if __name__ == "__main__":
    main()
