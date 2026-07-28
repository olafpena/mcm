#!/usr/bin/env python3
"""Create the mcm-monitor table and load monitoring CSV snapshots."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.db import Base, SessionLocal, engine  # noqa: E402
from app.loader import drop_legacy_tables, reload_all_csvs  # noqa: E402
from app.models import CSV_FILES, TABLE_NAME  # noqa: E402


def default_csv_paths(data_dir: Path) -> list[Path]:
    return [data_dir / name for name in CSV_FILES]


def main() -> int:
    parser = argparse.ArgumentParser(
        description=f'Load monitoring CSV files into PostgreSQL table "{TABLE_NAME}"'
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=ROOT / "data",
        help="Directory containing the CSV snapshots",
    )
    parser.add_argument(
        "--csv",
        type=Path,
        action="append",
        default=None,
        help="Specific CSV path (can be repeated). Defaults to both known files.",
    )
    parser.add_argument(
        "--no-truncate",
        action="store_true",
        help="Append instead of truncating the target table",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=2000,
        help="Bulk insert batch size",
    )
    parser.add_argument(
        "--keep-legacy",
        action="store_true",
        help="Do not drop legacy split tables",
    )
    args = parser.parse_args()

    csv_paths = args.csv or default_csv_paths(args.data_dir)
    missing = [p for p in csv_paths if not p.exists()]
    if missing:
        print("Missing CSV files:", file=sys.stderr)
        for path in missing:
            print(f"  - {path}", file=sys.stderr)
        return 1

    print(f'Creating table "{TABLE_NAME}" and indexes...')
    Base.metadata.create_all(bind=engine)

    session = SessionLocal()
    try:
        if not args.keep_legacy:
            print("Dropping legacy split tables if present...")
            drop_legacy_tables(session)

        print(f'Loading CSVs into "{TABLE_NAME}" ...')
        counts = reload_all_csvs(
            session,
            csv_paths,
            batch_size=args.batch_size,
            truncate=not args.no_truncate,
        )
        for name, count in counts.items():
            print(f"  {name}: inserted {count:,} rows")
        print(f"  total: {sum(counts.values()):,} rows")
    finally:
        session.close()

    print("Done.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
