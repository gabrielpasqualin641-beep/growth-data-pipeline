-- sql/analytics_cac_roas.sql
-- Analytics layer: CAC, ROAS, and Lead→Won conversion rate per channel/month
-- Uses CTEs and window functions for clarity and performance.

WITH ads_monthly AS (
    SELECT
        date_trunc('month', ad_date)::date AS month,
        channel,
        SUM(spend) AS total_spend,
        SUM(impressions) AS total_impressions,
        SUM(clicks) AS total_clicks
    FROM staging.ads_performance
    GROUP BY 1, 2
),
crm_monthly AS (
    SELECT
        date_trunc('month', created_at)::date AS month,
        utm_source AS channel,
        COUNT(*) FILTER (WHERE funnel_stage = 'Won') AS won_leads,
        COUNT(*) AS total_leads,
        SUM(sale_value) FILTER (WHERE funnel_stage = 'Won') AS total_revenue
    FROM staging.crm_leads
    GROUP BY 1, 2
),
joined AS (
    SELECT
        a.month,
        a.channel,
        a.total_spend,
        a.total_impressions,
        a.total_clicks,
        COALESCE(c.won_leads, 0) AS won_leads,
        COALESCE(c.total_leads, 0) AS total_leads,
        COALESCE(c.total_revenue, 0) AS total_revenue
    FROM ads_monthly a
    LEFT JOIN crm_monthly c
        ON a.month = c.month AND a.channel = c.channel
)
SELECT
    month,
    channel,
    total_spend,
    total_revenue,
    won_leads,
    total_leads,
    -- Cost of Acquisition (CAC) = spend / number of won leads (guard against divide‑by‑zero)
    CASE WHEN won_leads = 0 THEN NULL ELSE total_spend / won_leads END AS cac,
    -- Return on Ad Spend (ROAS) = revenue / spend
    CASE WHEN total_spend = 0 THEN NULL ELSE total_revenue / total_spend END AS roas,
    -- Conversion rate Lead→Won = won_leads / total_leads
    CASE WHEN total_leads = 0 THEN NULL ELSE won_leads::numeric / total_leads END AS conversion_rate
FROM joined
ORDER BY month DESC, channel;
