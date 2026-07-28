"""CSV parsing and bulk load into PostgreSQL."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import Any

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.models import COLUMNS, CSV_FILES, INDEX_PREFIX, TABLE_NAME, McmMonitor

EXPECTED_HEADERS = [
    "Element_ID",
    "Parameter_ID",
    "Table_Index",
    "Value",
    "MaxValue",
    "MinValue",
    "Timestamp",
    "Interval",
    "Sub_ID",
    "Element_Name",
    "Parameter_Description",
]


def _parse_int(raw: str | None) -> int | None:
    if raw is None or raw.strip() == "":
        return None
    return int(float(raw.strip()))


def _parse_float(raw: str | None) -> float | None:
    if raw is None or raw.strip() == "":
        return None
    value = float(raw.strip())
    if value != value:  # NaN
        return None
    return value


def _parse_timestamp(raw: str | None) -> datetime:
    if raw is None or raw.strip() == "":
        raise ValueError("missing timestamp")
    return datetime.strptime(raw.strip(), "%Y-%m-%d %H:%M:%S")


def _normalize_row(fields: list[str]) -> list[str]:
    """Drop leading empty field caused by a leading tab on data rows."""
    if len(fields) == len(EXPECTED_HEADERS) + 1 and fields[0] == "":
        return fields[1:]
    if len(fields) == len(EXPECTED_HEADERS):
        return fields
    raise ValueError(f"unexpected column count: {len(fields)} -> {fields[:4]!r}")


def map_csv_row(fields: list[str], source_file: str) -> dict[str, Any]:
    values = _normalize_row(fields)
    raw = dict(zip(EXPECTED_HEADERS, values, strict=True))
    return {
        "source_file": source_file,
        "element_id": _parse_int(raw["Element_ID"]),
        "parameter_id": _parse_int(raw["Parameter_ID"]),
        "table_index": _parse_int(raw["Table_Index"]),
        "value": _parse_float(raw["Value"]),
        "max_value": _parse_float(raw["MaxValue"]),
        "min_value": _parse_float(raw["MinValue"]),
        "timestamp": _parse_timestamp(raw["Timestamp"]),
        "interval": _parse_int(raw["Interval"]),
        "sub_id": (raw["Sub_ID"] or None),
        "element_name": (raw["Element_Name"] or None),
        "parameter_description": (raw["Parameter_Description"] or None),
    }


def iter_mapped_rows(csv_path: Path):
    with csv_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.reader(handle, delimiter="\t")
        header = next(reader)
        if header != EXPECTED_HEADERS:
            raise ValueError(f"unexpected header in {csv_path.name}: {header}")
        for line_no, fields in enumerate(reader, start=2):
            if not fields or all(not f.strip() for f in fields):
                continue
            try:
                yield map_csv_row(fields, csv_path.name)
            except Exception as exc:  # noqa: BLE001
                raise ValueError(f"{csv_path.name}:{line_no}: {exc}") from exc


def ensure_indexes(session: Session) -> None:
    """Create btree indexes for every data column (idempotent)."""
    for column in COLUMNS:
        index_name = f"ix_{INDEX_PREFIX}_{column}"
        session.execute(
            text(
                f'CREATE INDEX IF NOT EXISTS "{index_name}" '
                f'ON "{TABLE_NAME}" ("{column}")'
            )
        )


def drop_legacy_tables(session: Session) -> None:
    """Remove previous split snapshot tables if they still exist."""
    for legacy in ("olan_metrics_8689", "olan_metrics_8692"):
        session.execute(text(f'DROP TABLE IF EXISTS "{legacy}" CASCADE'))
    session.commit()


def load_csv_into_table(
    session: Session,
    csv_path: Path,
    *,
    batch_size: int = 2000,
) -> int:
    if csv_path.name not in CSV_FILES:
        raise KeyError(f"unexpected CSV file: {csv_path.name}")

    batch: list[dict[str, Any]] = []
    total = 0
    for row in iter_mapped_rows(csv_path):
        batch.append(row)
        if len(batch) >= batch_size:
            session.bulk_insert_mappings(McmMonitor, batch)
            session.commit()
            total += len(batch)
            batch.clear()

    if batch:
        session.bulk_insert_mappings(McmMonitor, batch)
        session.commit()
        total += len(batch)

    return total


def reload_all_csvs(
    session: Session,
    csv_paths: list[Path],
    *,
    batch_size: int = 2000,
    truncate: bool = True,
) -> dict[str, int]:
    if truncate:
        session.execute(text(f'TRUNCATE TABLE "{TABLE_NAME}" RESTART IDENTITY'))
        session.commit()

    counts: dict[str, int] = {}
    for csv_path in csv_paths:
        counts[csv_path.name] = load_csv_into_table(
            session, csv_path, batch_size=batch_size
        )

    ensure_indexes(session)
    session.commit()
    return counts
