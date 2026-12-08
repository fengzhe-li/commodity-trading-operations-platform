"""Run the PostgreSQL-owned incremental trade fact ETL in bounded transactions."""
import argparse
import json
import os
from datetime import datetime, timezone

import psycopg


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch-size", type=int, default=10_000)
    parser.add_argument("--max-rows", type=int, required=True)
    args = parser.parse_args()
    if args.batch_size < 1 or args.max_rows < 0:
        parser.error("batch-size must be positive and max-rows cannot be negative")

    url = os.environ["DATABASE_URL"].replace("postgresql+psycopg://", "postgresql://", 1)
    started = datetime.now(timezone.utc)
    processed = 0
    batches = []
    while processed < args.max_rows:
        size = min(args.batch_size, args.max_rows - processed)
        with psycopg.connect(url) as conn:
            row = conn.execute(
                "select run_id,loaded_rows,last_trade_id,control_quantity,control_value "
                "from warehouse.load_trade_batch(%s)",
                (size,),
            ).fetchone()
        run_id, loaded, cursor, quantity, value = row
        batches.append({"run_id": run_id, "rows": loaded, "last_trade_id": cursor,
                        "quantity": str(quantity), "value": str(value)})
        processed += loaded
        if loaded < size:
            break

    print(json.dumps({"started_at": started.isoformat(),
                      "finished_at": datetime.now(timezone.utc).isoformat(),
                      "requested_rows": args.max_rows, "processed_rows": processed,
                      "batch_size": args.batch_size, "batches": batches}, indent=2))


if __name__ == "__main__":
    main()
