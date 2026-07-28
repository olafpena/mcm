# MCM Statistics

Loads monitoring CSV snapshots into PostgreSQL table `mcm-monitor` and exposes a FastAPI **MCM Statistics** API.

## Project structure

```
├── app/
│   ├── config.py
│   ├── db.py
│   ├── models.py          # table "mcm-monitor"
│   ├── loader.py          # CSV mapping + bulk insert + indexes
│   ├── services.py        # Statistics queries
│   ├── schemas.py
│   ├── main.py            # FastAPI app (title: MCM Statistics)
│   └── routers/stats.py
├── scripts/load_csv.py
├── data/
├── requirements.txt
└── .env
```

## CSV mapping

Both CSV files share the same schema (tab-separated) and are merged into one table. Data rows start with a leading tab; the loader drops that empty field.

| CSV column | DB column | Type |
|---|---|---|
| *(filename)* | source_file | varchar |
| Element_ID | element_id | integer |
| Parameter_ID | parameter_id | integer |
| Table_Index | table_index | integer |
| Value | value | float |
| MaxValue | max_value | float |
| MinValue | min_value | float |
| Timestamp | timestamp | timestamp |
| Interval | interval | integer |
| Sub_ID | sub_id | varchar |
| Element_Name | element_name | varchar |
| Parameter_Description | parameter_description | text |

Table: **`mcm-monitor`** — every data column has a btree index.

## Setup

```bash
cd /home/ariel/repo/mcm
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Load data

```bash
python scripts/load_csv.py
```

This creates `mcm-monitor`, loads both CSVs, and drops legacy split tables.

## Run API

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Docs: http://localhost:8000/docs

### Endpoints (MCM Statistics)

| Method | Path | Description |
|---|---|---|
| GET | `/api/health` | DB connectivity check |
| GET | `/api/stats/analysis` | Full MCM Statistics summary |
| GET | `/api/stats/overview` | Merged table overview |
| GET | `/api/stats/by-source` | Per source-file breakdown |
| GET | `/api/stats/value-profile` | Sign / percentile profile |
| GET | `/api/stats/categories` | Metric family aggregates |
| GET | `/api/stats/sites` | Site-prefix aggregates |
| GET | `/api/stats/top-metrics` | Top element+parameter pairs |
| GET | `/api/stats/elements` | Per-element aggregates |
| GET | `/api/stats/parameters` | Per-parameter aggregates |
| GET | `/api/stats/reference/{dimension}` | Reference-data stats |
| GET | `/api/stats/timestamps` | Counts by timestamp |

```bash
curl http://localhost:8000/api/stats/analysis
curl 'http://localhost:8000/api/stats/reference/element_name?limit=20'
```
