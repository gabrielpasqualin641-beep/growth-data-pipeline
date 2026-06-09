# README.md

## Data Pipeline for Marketing Ads & CRM

This repository contains a **containerized, idempotent, end‑to‑end (E2E) data pipeline** that ingests simulated marketing ads data (Meta/Google) and CRM leads (HubSpot/RD Station) into a PostgreSQL data warehouse, then materialises analytical views using advanced SQL (CTEs, window functions).

### Repository layout
```
Growth/
├── data/                       # (optional) static CSVs for local testing
├── dags_or_scripts/            # Python ingestion script(s)
│   └── ingest.py               # Pulls data, cleans, upserts to Postgres
├── sql/                        # DDL + analytics queries (dbt‑style)
│   ├── create_schema.sql
│   ├── ads_performance.sql
│   ├── crm_leads.sql
│   └── analytics_cac_roas.sql
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

### Quick start
1. **Build and start containers**
   ```bash
   docker compose up --build -d   # -d runs in background
   ```
   The PostgreSQL service is exposed on `localhost:5432`.

2. **Run the ingestion**
   ```bash
   docker compose exec app python dags_or_scripts/ingest.py
   ```
   The script creates the `staging` schema, the two staging tables and upserts the simulated data.

3. **Run the analytics queries**
   ```bash
   docker compose exec db psql -U postgres -d postgres -f /sql/analytics_cac_roas.sql
   ```
   You will see CAC, ROAS and conversion‑rate results per channel/month.

### Environment variables
Create a `.env` file at the repository root (it is ignored by git) with:
```
POSTGRES_USER=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_DB=postgres
POSTGRES_HOST=db
POSTGRES_PORT=5432
```
The Dockerfile reads this file via `python-dotenv`.

### Idempotency
* The script uses **`ON CONFLICT … DO UPDATE`** so re‑running it will not duplicate rows.
* The staging tables have primary/unique constraints (`lead_id` for CRM and `(date, channel)` for Ads).
* The Docker Compose health‑check ensures the app only starts after the DB is ready.

### Extensibility
* Add a scheduler (Airflow, Prefect…) to run `ingest.py` on a schedule.
* Extend the `sql/` folder with more dbt‑style models.

---
*Built with Python 3.11‑slim, PostgreSQL 15 and Docker.*
