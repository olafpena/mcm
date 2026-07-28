from datetime import datetime

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    status: str
    database: str


class TableOverview(BaseModel):
    table: str
    row_count: int
    distinct_sources: int
    distinct_elements: int
    distinct_parameters: int
    distinct_element_names: int
    distinct_parameter_descriptions: int
    min_timestamp: datetime | None
    max_timestamp: datetime | None
    avg_value: float | None
    min_value: float | None
    max_value: float | None


class SourceOverview(BaseModel):
    source_file: str
    row_count: int
    distinct_element_names: int
    distinct_parameters: int
    avg_value: float | None
    min_value: float | None
    max_value: float | None
    min_timestamp: datetime | None
    max_timestamp: datetime | None


class ElementStat(BaseModel):
    element_id: int
    element_name: str | None
    row_count: int
    avg_value: float | None
    min_value: float | None
    max_value: float | None
    parameter_count: int


class ParameterStat(BaseModel):
    parameter_id: int
    parameter_description: str | None
    row_count: int
    avg_value: float | None
    min_value: float | None
    max_value: float | None
    element_count: int


class ReferenceValueStat(BaseModel):
    key: str
    label: str | None = None
    row_count: int
    avg_value: float | None = None
    min_value: float | None = None
    max_value: float | None = None


class ReferenceStatsResponse(BaseModel):
    table: str
    dimension: str
    total_groups: int
    items: list[ReferenceValueStat]


class TimestampBucket(BaseModel):
    timestamp: datetime
    row_count: int
    avg_value: float | None


class ValueProfile(BaseModel):
    table: str
    numeric_rows: int
    null_or_nan_rows: int
    negative_count: int
    zero_count: int
    positive_count: int
    constant_reading_count: int
    constant_reading_pct: float | None
    sentinel_neg_30000: int
    avg_value: float | None
    median_value: float | None
    p95_value: float | None
    min_value: float | None
    max_value: float | None


class CategoryStat(BaseModel):
    category: str
    row_count: int
    distinct_elements: int
    avg_value: float | None
    min_value: float | None
    max_value: float | None


class SiteStat(BaseModel):
    site_prefix: str
    row_count: int
    distinct_elements: int
    avg_value: float | None
    min_value: float | None
    max_value: float | None


class TopMetric(BaseModel):
    element_name: str | None
    parameter_description: str | None
    row_count: int
    avg_value: float | None
    max_value: float | None


class AnalysisSummary(BaseModel):
    """High-level findings for MCM monitoring data."""

    title: str = "MCM Statistics"
    overview: TableOverview
    value_profile: ValueProfile
    by_source: list[SourceOverview]
    top_categories: list[CategoryStat]
    sites: list[SiteStat]
    insights: list[str]
