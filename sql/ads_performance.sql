-- sql/ads_performance.sql
-- Staging table for Ads performance data

CREATE TABLE IF NOT EXISTS staging.ads_performance (
    ad_date DATE NOT NULL,
    channel TEXT NOT NULL,
    impressions BIGINT NOT NULL,
    clicks BIGINT NOT NULL,
    spend NUMERIC(12,2) NOT NULL,
    PRIMARY KEY (ad_date, channel)
);
