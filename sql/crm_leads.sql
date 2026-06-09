-- sql/crm_leads.sql
-- Staging table for CRM leads data

CREATE TABLE IF NOT EXISTS staging.crm_leads (
    lead_id TEXT PRIMARY KEY,
    created_at DATE NOT NULL,
    funnel_stage TEXT NOT NULL,
    sale_value NUMERIC(12,2),
    utm_source TEXT NOT NULL
);
