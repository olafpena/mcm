"""SQLAlchemy model for MCM monitoring metrics."""

from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Float, Index, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base

TABLE_NAME = "mcm-monitor"
INDEX_PREFIX = "mcm_monitor"

COLUMNS = (
    "source_file",
    "element_id",
    "parameter_id",
    "table_index",
    "value",
    "max_value",
    "min_value",
    "timestamp",
    "interval",
    "sub_id",
    "element_name",
    "parameter_description",
)


def _metric_indexes() -> tuple[Index, ...]:
    return tuple(Index(f"ix_{INDEX_PREFIX}_{col}", col) for col in COLUMNS)


class McmMonitor(Base):
    __tablename__ = TABLE_NAME
    __table_args__ = _metric_indexes()

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    source_file: Mapped[str] = mapped_column(String(255), nullable=False)
    element_id: Mapped[int] = mapped_column(Integer, nullable=False)
    parameter_id: Mapped[int] = mapped_column(Integer, nullable=False)
    table_index: Mapped[int] = mapped_column(Integer, nullable=False)
    value: Mapped[float | None] = mapped_column(Float, nullable=True)
    max_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    min_value: Mapped[float | None] = mapped_column(Float, nullable=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime, nullable=False)
    interval: Mapped[int | None] = mapped_column(Integer, nullable=True)
    sub_id: Mapped[str | None] = mapped_column(String(255), nullable=True)
    element_name: Mapped[str | None] = mapped_column(String(512), nullable=True)
    parameter_description: Mapped[str | None] = mapped_column(Text, nullable=True)


CSV_FILES = (
    "2026_07_23_16_42_25_8689.csv",
    "2026_07_23_16_46_25_8692.csv",
)
