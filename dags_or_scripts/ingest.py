# dags_or_scripts/ingest.py
"""Data ingestion script for Marketing Ads & CRM.

- Simulates two APIs (Ads and CRM) with generated pandas DataFrames.
- Cleans data (null handling, date parsing, duplicate removal).
- Connects to PostgreSQL via SQLAlchemy using credentials from .env.
- Creates the `staging` schema and tables if they do not exist.
- Performs idempotent upserts using PostgreSQL ON CONFLICT.
"""

import os
import random
import string
from datetime import datetime, timedelta

import pandas as pd
import requests
from sqlalchemy import create_engine, text
from sqlalchemy.exc import OperationalError
from dotenv import load_dotenv

# Load environment variables (Docker will mount .env)
load_dotenv()

POSTGRES_USER = os.getenv("POSTGRES_USER", "postgres")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "postgres")
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "db")
POSTGRES_PORT = os.getenv("POSTGRES_PORT", "5432")
POSTGRES_DB = os.getenv("POSTGRES_DB", "postgres")

DATABASE_URL = f"postgresql://{POSTGRES_USER}:{POSTGRES_PASSWORD}@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
engine = create_engine(DATABASE_URL, echo=False)


def simulate_ads_api(days: int = 30) -> pd.DataFrame:
    """Generate mock Ads data for the last *days* days.
    Columns: ad_date, channel, impressions, clicks, spend.
    """
    end_date = datetime.utcnow().date()
    dates = [end_date - timedelta(days=i) for i in range(days)]
    channels = ["google", "facebook", "instagram", "linkedin"]
    rows = []
    for d in dates:
        for ch in channels:
            impressions = random.randint(1_000, 100_000)
            clicks = max(0, int(impressions * random.uniform(0.005, 0.02)))
            spend = round(clicks * random.uniform(0.5, 2.0), 2)
            rows.append({
                "ad_date": d,
                "channel": ch,
                "impressions": impressions,
                "clicks": clicks,
                "spend": spend,
            })
    return pd.DataFrame(rows)


def simulate_crm_api(num_leads: int = 200) -> pd.DataFrame:
    """Generate mock CRM leads.
    Columns: lead_id, created_at, funnel_stage, sale_value, utm_source.
    """
    stages = ["Lead", "MQL", "SQL", "Won"]
    sources = ["google", "facebook", "instagram", "linkedin", "email"]
    rows = []
    for _ in range(num_leads):
        lead_id = "".join(random.choices(string.ascii_uppercase + string.digits, k=10))
        created_at = datetime.utcnow().date() - timedelta(days=random.randint(0, 60))
        stage = random.choices(stages, weights=[0.4, 0.3, 0.2, 0.1])[0]
        sale_value = round(random.uniform(100, 5000), 2) if stage == "Won" else None
        source = random.choice(sources)
        rows.append({
            "lead_id": lead_id,
            "created_at": created_at,
            "funnel_stage": stage,
            "sale_value": sale_value,
            "utm_source": source,
        })
    return pd.DataFrame(rows)


def clean_ads(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["ad_date"] = pd.to_datetime(df["ad_date"]).dt.date
    df = df.dropna(subset=["ad_date", "channel", "impressions", "clicks", "spend"])
    df = df.drop_duplicates(subset=["ad_date", "channel"], keep="last")
    return df


def clean_crm(df: pd.DataFrame) -> pd.DataFrame:
    df = df.copy()
    df["created_at"] = pd.to_datetime(df["created_at"]).dt.date
    df = df.dropna(subset=["lead_id", "created_at", "funnel_stage", "utm_source"])
    df = df.drop_duplicates(subset=["lead_id"], keep="last")
    return df


def upsert_ads(conn, df: pd.DataFrame):
    insert_stmt = text(
        """
        INSERT INTO staging.ads_performance (ad_date, channel, impressions, clicks, spend)
        VALUES (:ad_date, :channel, :impressions, :clicks, :spend)
        ON CONFLICT (ad_date, channel) DO UPDATE SET
            impressions = EXCLUDED.impressions,
            clicks = EXCLUDED.clicks,
            spend = EXCLUDED.spend;
        """
    )
    for _, row in df.iterrows():
        # SQLAlchemy 2.0 expects parameters as a single dict, not **kwargs
        conn.execute(insert_stmt, row.to_dict())


def upsert_crm(conn, df: pd.DataFrame):
    insert_stmt = text(
        """
        INSERT INTO staging.crm_leads (lead_id, created_at, funnel_stage, sale_value, utm_source)
        VALUES (:lead_id, :created_at, :funnel_stage, :sale_value, :utm_source)
        ON CONFLICT (lead_id) DO UPDATE SET
            created_at = EXCLUDED.created_at,
            funnel_stage = EXCLUDED.funnel_stage,
            sale_value = EXCLUDED.sale_value,
            utm_source = EXCLUDED.utm_source;
        """
    )
    for _, row in df.iterrows():
        conn.execute(insert_stmt, row.to_dict())


def ensure_schema_and_tables():
    # The Docker entrypoint runs the *.sql files in /docker-entrypoint-initdb.d, but we also guard here.
    with engine.begin() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS staging;"))
        # ads table
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS staging.ads_performance (
                    ad_date DATE NOT NULL,
                    channel TEXT NOT NULL,
                    impressions BIGINT NOT NULL,
                    clicks BIGINT NOT NULL,
                    spend NUMERIC(12,2) NOT NULL,
                    PRIMARY KEY (ad_date, channel)
                );
                """
            )
        )
        # crm table
        conn.execute(
            text(
                """
                CREATE TABLE IF NOT EXISTS staging.crm_leads (
                    lead_id TEXT PRIMARY KEY,
                    created_at DATE NOT NULL,
                    funnel_stage TEXT NOT NULL,
                    sale_value NUMERIC(12,2),
                    utm_source TEXT NOT NULL
                );
                """
            )
        )


def main():
    # Wait for DB to be ready (simple retry loop)
    attempts = 0
    while attempts < 10:
        try:
            with engine.connect() as conn:
                conn.execute(text("SELECT 1"))
            break
        except OperationalError:
            attempts += 1
            print(f"Waiting for DB... attempt {attempts}/10")
            import time
            time.sleep(3)
    else:
        raise RuntimeError("Unable to connect to PostgreSQL after multiple attempts")

    ensure_schema_and_tables()

    # Simulate API calls (could be replaced with real HTTP calls)
    ads_raw = simulate_ads_api()
    crm_raw = simulate_crm_api()

    ads_clean = clean_ads(ads_raw)
    crm_clean = clean_crm(crm_raw)

    with engine.begin() as conn:
        upsert_ads(conn, ads_clean)
        upsert_crm(conn, crm_clean)

    print("✅ Ingestion complete. Rows inserted/updated:")
    print(f"Ads: {len(ads_clean)} rows")
    print(f"CRM: {len(crm_clean)} rows")

if __name__ == "__main__":
    main()
