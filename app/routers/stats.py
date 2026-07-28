from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import text
from sqlalchemy.orm import Session

from app import services
from app.db import get_db
from app.schemas import (
    AnalysisSummary,
    CategoryStat,
    ElementStat,
    HealthResponse,
    ParameterStat,
    ReferenceStatsResponse,
    SiteStat,
    SourceOverview,
    TableOverview,
    TimestampBucket,
    TopMetric,
    ValueProfile,
)

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health(db: Session = Depends(get_db)) -> HealthResponse:
    db.execute(text("SELECT 1"))
    return HealthResponse(status="ok", database="connected")


@router.get("/stats/analysis", response_model=AnalysisSummary, summary="MCM Statistics")
def stats_analysis(db: Session = Depends(get_db)) -> AnalysisSummary:
    """MCM Statistics — full analysis summary with insights."""
    return services.analysis_summary(db)


@router.get("/stats/overview", response_model=TableOverview, summary="MCM Statistics overview")
def stats_overview(db: Session = Depends(get_db)) -> TableOverview:
    return services.table_overview(db)


@router.get("/stats/by-source", response_model=list[SourceOverview], summary="MCM Statistics by source")
def stats_by_source(db: Session = Depends(get_db)) -> list[SourceOverview]:
    return services.source_overview(db)


@router.get("/stats/value-profile", response_model=ValueProfile, summary="MCM Statistics value profile")
def stats_value_profile(db: Session = Depends(get_db)) -> ValueProfile:
    return services.value_profile(db)


@router.get("/stats/categories", response_model=list[CategoryStat], summary="MCM Statistics categories")
def stats_categories(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[CategoryStat]:
    return services.category_stats(db, limit=limit)


@router.get("/stats/sites", response_model=list[SiteStat], summary="MCM Statistics sites")
def stats_sites(
    limit: int = Query(default=20, ge=1, le=100),
    db: Session = Depends(get_db),
) -> list[SiteStat]:
    return services.site_stats(db, limit=limit)


@router.get("/stats/top-metrics", response_model=list[TopMetric], summary="MCM Statistics top metrics")
def stats_top_metrics(
    limit: int = Query(default=20, ge=1, le=100),
    order_by: str = Query(default="avg", pattern="^(avg|max)$"),
    db: Session = Depends(get_db),
) -> list[TopMetric]:
    return services.top_metrics(db, limit=limit, order_by=order_by)


@router.get("/stats/elements", response_model=list[ElementStat], summary="MCM Statistics elements")
def stats_elements(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ElementStat]:
    return services.element_stats(db, limit=limit)


@router.get("/stats/parameters", response_model=list[ParameterStat], summary="MCM Statistics parameters")
def stats_parameters(
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> list[ParameterStat]:
    return services.parameter_stats(db, limit=limit)


@router.get(
    "/stats/reference/{dimension}",
    response_model=ReferenceStatsResponse,
    summary="MCM Statistics reference data",
)
def stats_reference(
    dimension: str,
    limit: int = Query(default=50, ge=1, le=500),
    db: Session = Depends(get_db),
) -> ReferenceStatsResponse:
    try:
        return services.reference_stats(db, dimension, limit=limit)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/stats/timestamps", response_model=list[TimestampBucket], summary="MCM Statistics timestamps")
def stats_timestamps(
    limit: int = Query(default=100, ge=1, le=1000),
    db: Session = Depends(get_db),
) -> list[TimestampBucket]:
    return services.timestamp_stats(db, limit=limit)
