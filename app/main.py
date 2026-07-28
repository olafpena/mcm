from fastapi import FastAPI

from app.routers import stats

app = FastAPI(
    title="MCM Statistics",
    description=(
        "MCM Statistics API over monitoring CSV data loaded into the PostgreSQL "
        'table "mcm-monitor".'
    ),
    version="2.0.0",
)

app.include_router(stats.router, prefix="/api", tags=["MCM Statistics"])


@app.get("/")
def root():
    return {
        "service": "MCM Statistics",
        "table": "mcm-monitor",
        "docs": "/docs",
        "endpoints": [
            "/api/health",
            "/api/stats/analysis",
            "/api/stats/overview",
            "/api/stats/by-source",
            "/api/stats/value-profile",
            "/api/stats/categories",
            "/api/stats/sites",
            "/api/stats/top-metrics",
            "/api/stats/elements",
            "/api/stats/parameters",
            "/api/stats/reference/{dimension}",
            "/api/stats/timestamps",
        ],
        "reference_dimensions": [
            "source_file",
            "element_name",
            "element_id",
            "parameter_id",
            "parameter_description",
            "sub_id",
            "table_index",
        ],
    }
