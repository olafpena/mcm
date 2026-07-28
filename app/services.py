from datetime import datetime

from sqlalchemy import Float, cast, func, select
from sqlalchemy.orm import Session

from app.models import McmMonitor
from app.schemas import (
    AnalysisSummary,
    CategoryStat,
    ElementStat,
    ParameterStat,
    ReferenceStatsResponse,
    ReferenceValueStat,
    SiteStat,
    SourceOverview,
    TableOverview,
    TimestampBucket,
    TopMetric,
    ValueProfile,
)

Model = McmMonitor


def _finite_value():
    return Model.value.is_not(None) & (Model.value == Model.value)


def _f(value) -> float | None:
    return float(value) if value is not None else None


def table_overview(session: Session) -> TableOverview:
    finite = _finite_value()
    row = session.execute(
        select(
            func.count().label("row_count"),
            func.count(func.distinct(Model.source_file)).label("distinct_sources"),
            func.count(func.distinct(Model.element_id)).label("distinct_elements"),
            func.count(func.distinct(Model.parameter_id)).label("distinct_parameters"),
            func.count(func.distinct(Model.element_name)).label("distinct_element_names"),
            func.count(func.distinct(Model.parameter_description)).label(
                "distinct_parameter_descriptions"
            ),
            func.min(Model.timestamp).label("min_timestamp"),
            func.max(Model.timestamp).label("max_timestamp"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
        )
    ).one()

    return TableOverview(
        table="mcm-monitor",
        row_count=row.row_count or 0,
        distinct_sources=row.distinct_sources or 0,
        distinct_elements=row.distinct_elements or 0,
        distinct_parameters=row.distinct_parameters or 0,
        distinct_element_names=row.distinct_element_names or 0,
        distinct_parameter_descriptions=row.distinct_parameter_descriptions or 0,
        min_timestamp=row.min_timestamp,
        max_timestamp=row.max_timestamp,
        avg_value=_f(row.avg_value),
        min_value=_f(row.min_value),
        max_value=_f(row.max_value),
    )


def source_overview(session: Session) -> list[SourceOverview]:
    finite = _finite_value()
    rows = session.execute(
        select(
            Model.source_file,
            func.count().label("row_count"),
            func.count(func.distinct(Model.element_name)).label("distinct_element_names"),
            func.count(func.distinct(Model.parameter_id)).label("distinct_parameters"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
            func.min(Model.timestamp).label("min_timestamp"),
            func.max(Model.timestamp).label("max_timestamp"),
        )
        .group_by(Model.source_file)
        .order_by(Model.source_file)
    ).all()

    return [
        SourceOverview(
            source_file=r.source_file,
            row_count=r.row_count,
            distinct_element_names=r.distinct_element_names,
            distinct_parameters=r.distinct_parameters,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
            min_timestamp=r.min_timestamp,
            max_timestamp=r.max_timestamp,
        )
        for r in rows
    ]


def element_stats(session: Session, limit: int = 50) -> list[ElementStat]:
    finite = _finite_value()
    rows = session.execute(
        select(
            Model.element_id,
            func.max(Model.element_name).label("element_name"),
            func.count().label("row_count"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
            func.count(func.distinct(Model.parameter_id)).label("parameter_count"),
        )
        .group_by(Model.element_id)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    return [
        ElementStat(
            element_id=r.element_id,
            element_name=r.element_name,
            row_count=r.row_count,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
            parameter_count=r.parameter_count,
        )
        for r in rows
    ]


def parameter_stats(session: Session, limit: int = 50) -> list[ParameterStat]:
    finite = _finite_value()
    rows = session.execute(
        select(
            Model.parameter_id,
            func.max(Model.parameter_description).label("parameter_description"),
            func.count().label("row_count"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
            func.count(func.distinct(Model.element_id)).label("element_count"),
        )
        .group_by(Model.parameter_id)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    return [
        ParameterStat(
            parameter_id=r.parameter_id,
            parameter_description=r.parameter_description,
            row_count=r.row_count,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
            element_count=r.element_count,
        )
        for r in rows
    ]


def reference_stats(
    session: Session,
    dimension: str,
    limit: int = 50,
) -> ReferenceStatsResponse:
    dimension = dimension.lower().strip()
    mapping = {
        "source_file": (Model.source_file, Model.source_file),
        "element_name": (Model.element_name, Model.element_name),
        "element_id": (Model.element_id, Model.element_name),
        "parameter_id": (Model.parameter_id, Model.parameter_description),
        "parameter_description": (Model.parameter_description, Model.parameter_description),
        "sub_id": (Model.sub_id, Model.sub_id),
        "table_index": (Model.table_index, Model.table_index),
    }
    if dimension not in mapping:
        raise KeyError(
            f"unknown dimension '{dimension}', expected one of: {', '.join(mapping)}"
        )

    key_col, label_col = mapping[dimension]
    finite = _finite_value()
    total_groups = session.execute(
        select(func.count(func.distinct(key_col)))
    ).scalar_one()

    rows = session.execute(
        select(
            key_col.label("key"),
            func.max(label_col).label("label"),
            func.count().label("row_count"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
        )
        .group_by(key_col)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    items = [
        ReferenceValueStat(
            key=str(r.key) if r.key is not None else "",
            label=str(r.label) if r.label is not None else None,
            row_count=r.row_count,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
        )
        for r in rows
    ]

    return ReferenceStatsResponse(
        table="mcm-monitor",
        dimension=dimension,
        total_groups=int(total_groups or 0),
        items=items,
    )


def timestamp_stats(session: Session, limit: int = 100) -> list[TimestampBucket]:
    finite = _finite_value()
    rows = session.execute(
        select(
            Model.timestamp,
            func.count().label("row_count"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
        )
        .group_by(Model.timestamp)
        .order_by(Model.timestamp.desc())
        .limit(limit)
    ).all()

    return [
        TimestampBucket(
            timestamp=r.timestamp if isinstance(r.timestamp, datetime) else r.timestamp,
            row_count=r.row_count,
            avg_value=_f(r.avg_value),
        )
        for r in rows
    ]


def value_profile(session: Session) -> ValueProfile:
    finite = _finite_value()
    constant = finite & (Model.value == Model.max_value) & (Model.value == Model.min_value)

    row = session.execute(
        select(
            func.count().filter(finite).label("numeric_rows"),
            (func.count() - func.count().filter(finite)).label("null_or_nan_rows"),
            func.count().filter(finite & (Model.value < 0)).label("negative_count"),
            func.count().filter(finite & (Model.value == 0)).label("zero_count"),
            func.count().filter(finite & (Model.value > 0)).label("positive_count"),
            func.count().filter(constant).label("constant_reading_count"),
            func.count().filter(finite & (Model.value == -30000)).label("sentinel_neg_30000"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
        )
    ).one()

    percentiles = session.execute(
        select(
            cast(func.percentile_cont(0.5).within_group(Model.value), Float).label(
                "median_value"
            ),
            cast(func.percentile_cont(0.95).within_group(Model.value), Float).label(
                "p95_value"
            ),
        ).where(finite)
    ).one()

    numeric = int(row.numeric_rows or 0)
    constant_count = int(row.constant_reading_count or 0)
    return ValueProfile(
        table="mcm-monitor",
        numeric_rows=numeric,
        null_or_nan_rows=int(row.null_or_nan_rows or 0),
        negative_count=int(row.negative_count or 0),
        zero_count=int(row.zero_count or 0),
        positive_count=int(row.positive_count or 0),
        constant_reading_count=constant_count,
        constant_reading_pct=(100.0 * constant_count / numeric) if numeric else None,
        sentinel_neg_30000=int(row.sentinel_neg_30000 or 0),
        avg_value=_f(row.avg_value),
        median_value=_f(percentiles.median_value),
        p95_value=_f(percentiles.p95_value),
        min_value=_f(row.min_value),
        max_value=_f(row.max_value),
    )


def category_stats(session: Session, limit: int = 20) -> list[CategoryStat]:
    finite = _finite_value()
    category = func.trim(
        func.regexp_replace(Model.parameter_description, r"\s*\(.*$", "", "g")
    ).label("category")

    rows = session.execute(
        select(
            category,
            func.count().label("row_count"),
            func.count(func.distinct(Model.element_name)).label("distinct_elements"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
        )
        .group_by(category)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    return [
        CategoryStat(
            category=r.category or "unknown",
            row_count=r.row_count,
            distinct_elements=r.distinct_elements,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
        )
        for r in rows
    ]


def site_stats(session: Session, limit: int = 20) -> list[SiteStat]:
    finite = _finite_value()
    site = func.split_part(Model.element_name, "_", 1).label("site_prefix")

    rows = session.execute(
        select(
            site,
            func.count().label("row_count"),
            func.count(func.distinct(Model.element_name)).label("distinct_elements"),
            cast(func.avg(Model.value).filter(finite), Float).label("avg_value"),
            func.min(Model.value).filter(finite).label("min_value"),
            func.max(Model.value).filter(finite).label("max_value"),
        )
        .group_by(site)
        .order_by(func.count().desc())
        .limit(limit)
    ).all()

    return [
        SiteStat(
            site_prefix=r.site_prefix or "unknown",
            row_count=r.row_count,
            distinct_elements=r.distinct_elements,
            avg_value=_f(r.avg_value),
            min_value=_f(r.min_value),
            max_value=_f(r.max_value),
        )
        for r in rows
    ]


def top_metrics(
    session: Session, limit: int = 20, order_by: str = "avg"
) -> list[TopMetric]:
    finite = _finite_value()
    avg_col = cast(func.avg(Model.value).filter(finite), Float).label("avg_value")
    max_col = func.max(Model.value).filter(finite).label("max_value")
    ordering = avg_col.desc() if order_by == "avg" else max_col.desc()

    rows = session.execute(
        select(
            Model.element_name,
            Model.parameter_description,
            func.count().label("row_count"),
            avg_col,
            max_col,
        )
        .where(finite)
        .group_by(Model.element_name, Model.parameter_description)
        .order_by(ordering)
        .limit(limit)
    ).all()

    return [
        TopMetric(
            element_name=r.element_name,
            parameter_description=r.parameter_description,
            row_count=r.row_count,
            avg_value=_f(r.avg_value),
            max_value=_f(r.max_value),
        )
        for r in rows
    ]


def analysis_summary(session: Session) -> AnalysisSummary:
    overview = table_overview(session)
    profile = value_profile(session)
    by_source = source_overview(session)
    cats = category_stats(session, limit=8)
    sites = site_stats(session)

    insights: list[str] = []
    if profile.numeric_rows:
        insights.append(
            f"Merged table has {overview.row_count:,} rows from "
            f"{overview.distinct_sources} source file(s); "
            f"{profile.zero_count:,} zeros "
            f"({100 * profile.zero_count / profile.numeric_rows:.1f}%), "
            f"{profile.negative_count:,} negatives, "
            f"{profile.constant_reading_pct:.1f}% constant readings."
        )
    if cats:
        insights.append(
            f"Dominant metric family is '{cats[0].category}' "
            f"({cats[0].row_count:,} rows)."
        )
    if sites:
        insights.append(
            f"Most samples come from site prefix '{sites[0].site_prefix}' "
            f"({sites[0].row_count:,} rows across {sites[0].distinct_elements} devices)."
        )
    for src in by_source:
        insights.append(
            f"Source {src.source_file}: {src.row_count:,} rows, "
            f"{src.distinct_element_names} devices, avg={src.avg_value}."
        )

    return AnalysisSummary(
        title="MCM Statistics",
        overview=overview,
        value_profile=profile,
        by_source=by_source,
        top_categories=cats,
        sites=sites,
        insights=insights,
    )
