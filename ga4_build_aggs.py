"""Constrói agregados do GA4 (3 dias: 2026-05-15..17) pra análise + PDF.

Salva _ga4_aggs.pkl com tudo pré-calculado.
"""
from __future__ import annotations

import pickle
import warnings
from pathlib import Path

import pandas as pd
from google.cloud import bigquery

warnings.filterwarnings("ignore")

BASE = Path(__file__).parent
OUT_PKL = BASE / "_ga4_aggs.pkl"

DATE_FROM = "20260515"
DATE_TO = "20260517"
TBL = f"`elevify-data-platform.analytics_417136445.events_*`"
WHERE_DATE = f"_TABLE_SUFFIX BETWEEN '{DATE_FROM}' AND '{DATE_TO}'"

client = bigquery.Client(project="elevify-data-platform")


def q(sql: str, name: str = "") -> pd.DataFrame:
    if name:
        print(f"  → {name}")
    df = client.query(sql).to_dataframe()
    for c in df.select_dtypes(include=["object"]).columns:
        df[c] = df[c].astype("string")
    return df


# ============================================================================
# 1. Volumetria global (replicar GA4 dashboard)
# ============================================================================
print("== 1. Volumetria global ==")
totals = q(f"""
WITH base AS (
  SELECT
    user_pseudo_id,
    CONCAT(IFNULL(user_pseudo_id,'_anon'), '_',
           CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key='ga_session_id') AS STRING)) AS session_id,
    event_name,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key='engagement_time_msec') AS eng_ms,
    (SELECT value.int_value FROM UNNEST(event_params) WHERE key='session_engaged') AS engaged
  FROM {TBL}
  WHERE {WHERE_DATE}
)
SELECT
  COUNT(*) AS total_events,
  COUNTIF(user_pseudo_id IS NULL) AS events_null_pseudo,
  COUNT(DISTINCT user_pseudo_id) AS active_users_known,
  COUNTIF(event_name='first_visit' AND user_pseudo_id IS NOT NULL) AS new_users_first_visit,
  COUNT(DISTINCT session_id) AS sessions_distinct,
  COUNTIF(event_name='session_start') AS sessions_event,
  ROUND(SUM(eng_ms)/1000.0/60, 0) AS total_engagement_min,
  ROUND(SUM(eng_ms)/1000.0 / NULLIF(COUNT(DISTINCT user_pseudo_id),0) / 60, 2) AS avg_eng_min_per_user
FROM base
""", "totals")

# ============================================================================
# 2. Eventos: tipos e contagem
# ============================================================================
print("== 2. Eventos ==")
events_df = q(f"""
SELECT
  event_name,
  COUNT(*) AS n,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNT(DISTINCT CONCAT(IFNULL(user_pseudo_id,'_anon'), '_',
        CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key='ga_session_id') AS STRING))) AS sessions
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1 ORDER BY 2 DESC
""", "events_df")

# ============================================================================
# 3. Source / Medium (session_traffic_source_last_click)
# ============================================================================
print("== 3. Source/Medium ==")
by_source = q(f"""
SELECT
  COALESCE(session_traffic_source_last_click.manual_campaign.source,'(direct)') AS source,
  COALESCE(session_traffic_source_last_click.manual_campaign.medium,'(none)') AS medium,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNT(DISTINCT CONCAT(IFNULL(user_pseudo_id,'_anon'), '_',
        CAST((SELECT value.int_value FROM UNNEST(event_params) WHERE key='ga_session_id') AS STRING))) AS sessions,
  COUNTIF(event_name='first_visit') AS new_users,
  COUNTIF(event_name='sign_up') AS sign_ups,
  COUNTIF(event_name='begin_checkout') AS checkouts,
  COUNTIF(event_name IN ('purchase_course','purchase_subscription')) AS purchases
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1,2
ORDER BY sessions DESC
""", "by_source")

# ============================================================================
# 4. Campaigns (google_ads campaign name)
# ============================================================================
print("== 4. Campaigns ==")
by_campaign = q(f"""
SELECT
  COALESCE(session_traffic_source_last_click.manual_campaign.campaign_name,'(none)') AS campaign,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNTIF(event_name='sign_up') AS sign_ups,
  COUNTIF(event_name='begin_checkout') AS checkouts,
  COUNTIF(event_name IN ('purchase_course','purchase_subscription')) AS purchases
FROM {TBL}
WHERE {WHERE_DATE}
  AND session_traffic_source_last_click.manual_campaign.campaign_name IS NOT NULL
GROUP BY 1
ORDER BY users DESC
LIMIT 30
""", "by_campaign")

# ============================================================================
# 5. Geo
# ============================================================================
print("== 5. Geo ==")
by_country = q(f"""
SELECT
  geo.country AS country,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNTIF(event_name='sign_up') AS sign_ups,
  COUNTIF(event_name IN ('purchase_course','purchase_subscription')) AS purchases,
  ROUND(SAFE_DIVIDE(COUNT(*), NULLIF(COUNT(DISTINCT user_pseudo_id),0)), 1) AS events_per_user
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1
ORDER BY events DESC
LIMIT 30
""", "by_country")

# ============================================================================
# 6. Device
# ============================================================================
print("== 6. Device ==")
by_device = q(f"""
SELECT
  device.category AS category,
  device.operating_system AS os,
  device.web_info.browser AS browser,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1,2,3
ORDER BY events DESC
LIMIT 30
""", "by_device")

# ============================================================================
# 7. Funil de conversão por source (excl. bots)
# ============================================================================
print("== 7. Funil por source ==")
funnel_by_source = q(f"""
WITH u AS (
  SELECT
    user_pseudo_id,
    COALESCE(session_traffic_source_last_click.manual_campaign.source,'(direct)') AS source,
    MAX(IF(event_name='first_visit', 1, 0)) AS new_user,
    MAX(IF(event_name='sign_up', 1, 0)) AS signed,
    MAX(IF(event_name='begin_checkout', 1, 0)) AS checked,
    MAX(IF(event_name IN ('purchase_course','purchase_subscription'), 1, 0)) AS paid
  FROM {TBL}
  WHERE {WHERE_DATE}
    AND geo.country != 'Singapore'
    AND user_pseudo_id IS NOT NULL
  GROUP BY 1,2
)
SELECT
  source,
  COUNT(*) AS users,
  SUM(new_user) AS new_users,
  SUM(signed) AS sign_ups,
  SUM(checked) AS checkouts,
  SUM(paid) AS purchases,
  ROUND(100*SUM(signed)/COUNT(*),2) AS user_to_signup_pct,
  ROUND(100*SUM(checked)/NULLIF(SUM(signed),0),2) AS signup_to_checkout_pct,
  ROUND(100*SUM(paid)/NULLIF(SUM(checked),0),2) AS checkout_to_paid_pct,
  ROUND(100*SUM(paid)/COUNT(*),3) AS user_to_paid_pct
FROM u
GROUP BY source
HAVING users >= 50
ORDER BY users DESC
LIMIT 15
""", "funnel_by_source")

# ============================================================================
# 8. Sign_up dimensões (auth_method, landing_course)
# ============================================================================
print("== 8. Sign_up dims ==")
signups_by_auth = q(f"""
SELECT
  (SELECT value.string_value FROM UNNEST(event_params) WHERE key='auth_method') AS auth_method,
  COUNT(*) AS sign_ups
FROM {TBL}
WHERE {WHERE_DATE}
  AND event_name = 'sign_up'
GROUP BY 1 ORDER BY 2 DESC
""", "signups_by_auth")

signups_by_course = q(f"""
SELECT
  COALESCE((SELECT value.string_value FROM UNNEST(event_params) WHERE key='landing_course_slug'),'(none)') AS course_slug,
  COUNT(*) AS sign_ups
FROM {TBL}
WHERE {WHERE_DATE}
  AND event_name = 'sign_up'
GROUP BY 1
ORDER BY 2 DESC LIMIT 25
""", "signups_by_course")

# ============================================================================
# 9. Pages (top page_locations)
# ============================================================================
print("== 9. Pages ==")
top_pages = q(f"""
SELECT
  REGEXP_REPLACE(
    REGEXP_EXTRACT(
      (SELECT value.string_value FROM UNNEST(event_params) WHERE key='page_location'),
      r'^https?://[^/]+(.*)'),
    r'\\?.*$', ''
  ) AS path,
  COUNT(*) AS views,
  COUNT(DISTINCT user_pseudo_id) AS users
FROM {TBL}
WHERE {WHERE_DATE}
  AND event_name = 'page_view'
GROUP BY 1
ORDER BY views DESC
LIMIT 20
""", "top_pages")

# ============================================================================
# 10. Hourly distribution (BRT)
# ============================================================================
print("== 10. Hourly ==")
hourly = q(f"""
SELECT
  EXTRACT(HOUR FROM DATETIME(TIMESTAMP_MICROS(event_timestamp), 'America/Sao_Paulo')) AS hour_brt,
  COUNT(*) AS events,
  COUNT(DISTINCT user_pseudo_id) AS users,
  COUNTIF(event_name='sign_up') AS sign_ups,
  COUNTIF(event_name IN ('purchase_course','purchase_subscription')) AS purchases
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1 ORDER BY 1
""", "hourly")

# ============================================================================
# 11. NULL pseudo_id breakdown (problema de tracking)
# ============================================================================
print("== 11. NULL pseudo ==")
null_pseudo = q(f"""
SELECT
  event_name,
  COUNT(*) AS n,
  ROUND(100*COUNTIF(user_pseudo_id IS NULL)/COUNT(*),1) AS pct_null
FROM {TBL}
WHERE {WHERE_DATE}
GROUP BY 1
ORDER BY n DESC
LIMIT 15
""", "null_pseudo")

# ============================================================================
# 12. Purchases detalhado (ecommerce items, valor)
# ============================================================================
print("== 12. Purchases ==")
purchases_detail = q(f"""
SELECT
  event_name,
  event_date,
  user_pseudo_id,
  DATETIME(TIMESTAMP_MICROS(event_timestamp), 'America/Sao_Paulo') AS dt_brt,
  COALESCE(session_traffic_source_last_click.manual_campaign.source,'(direct)') AS source,
  geo.country AS country,
  (SELECT value.string_value FROM UNNEST(event_params) WHERE key='currency') AS currency,
  (SELECT value.double_value FROM UNNEST(event_params) WHERE key='value') AS value,
  (SELECT value.string_value FROM UNNEST(event_params) WHERE key='item_name') AS item_name
FROM {TBL}
WHERE {WHERE_DATE}
  AND event_name IN ('purchase_course','purchase_subscription')
""", "purchases_detail")

# ============================================================================
# 13. Conversions per user (path summary)
# ============================================================================
print("== 13. User conversions ==")
user_conv = q(f"""
WITH per_user AS (
  SELECT
    user_pseudo_id,
    MIN(event_date) AS first_seen_date,
    MAX(event_date) AS last_seen_date,
    COALESCE(MAX(session_traffic_source_last_click.manual_campaign.source),'(direct)') AS source,
    MAX(geo.country) AS country,
    COUNTIF(event_name='page_view') AS page_views,
    COUNTIF(event_name='sign_up') AS sign_ups,
    COUNTIF(event_name='begin_checkout') AS checkouts,
    COUNTIF(event_name IN ('purchase_course','purchase_subscription')) AS purchases
  FROM {TBL}
  WHERE {WHERE_DATE}
    AND user_pseudo_id IS NOT NULL
  GROUP BY 1
)
SELECT
  CASE
    WHEN purchases > 0 THEN '04_paid'
    WHEN checkouts > 0 THEN '03_checkout'
    WHEN sign_ups > 0 THEN '02_signup'
    WHEN page_views >= 2 THEN '01_engaged'
    ELSE '00_visited'
  END AS stage,
  COUNT(*) AS users,
  ROUND(AVG(page_views), 1) AS avg_pv
FROM per_user
GROUP BY 1 ORDER BY 1
""", "user_conv")

paid_user_sources = q(f"""
SELECT
  COALESCE(session_traffic_source_last_click.manual_campaign.source,'(direct)') AS source,
  geo.country AS country,
  COUNT(DISTINCT user_pseudo_id) AS paid_users
FROM {TBL}
WHERE {WHERE_DATE}
  AND event_name IN ('purchase_course','purchase_subscription')
  AND user_pseudo_id IS NOT NULL
GROUP BY 1, 2
ORDER BY paid_users DESC LIMIT 20
""", "paid_user_sources_v2")

# ============================================================================
# Save
# ============================================================================
aggs = {
    "totals": totals,
    "events": events_df,
    "by_source": by_source,
    "by_campaign": by_campaign,
    "by_country": by_country,
    "by_device": by_device,
    "funnel_by_source": funnel_by_source,
    "signups_by_auth": signups_by_auth,
    "signups_by_course": signups_by_course,
    "top_pages": top_pages,
    "hourly": hourly,
    "null_pseudo": null_pseudo,
    "purchases_detail": purchases_detail,
    "user_conv": user_conv,
    "paid_user_sources": paid_user_sources,
    "date_from": DATE_FROM,
    "date_to": DATE_TO,
}

with open(OUT_PKL, "wb") as f:
    pickle.dump(aggs, f)

print(f"\n✓ Salvo em {OUT_PKL}")
print(f"  Tabelas: {len(aggs)-2}")
