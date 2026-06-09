-- sql/create_schema.sql
-- Create staging schema and tables with constraints

CREATE SCHEMA IF NOT EXISTS staging;

-- Ads performance staging table
CREATE TABLE IF NOT EXISTS staging.ads_performance (
    ad_date DATE NOT NULL,
    channel TEXT NOT NULL,
    impressions BIGINT NOT NULL,
    clicks BIGINT NOT NULL,
    spend NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (ad_date, channel)
);

-- CRM leads staging table
CREATE TABLE IF NOT EXISTS staging.crm_leads (
    lead_id TEXT PRIMARY KEY,
    created_at DATE NOT NULL,
    funnel_stage TEXT NOT NULL,
    sale_value NUMERIC(12,2),
    utm_source TEXT NOT NULL
);
