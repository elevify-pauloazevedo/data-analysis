"""Constrói o dataset central da análise de funil de vendas.

Cohort = 1 row por enrollment, vindo de marts.enrollment_summary (BQ),
enriquecido com UTMs de enrollment.metric_course_enrollment (MySQL local).

Output:
  analysis/enrollment_cohort.parquet — base pra todas as análises
"""
import os
from pathlib import Path

import pandas as pd
import pymysql
from dotenv import load_dotenv
from google.cloud import bigquery

load_dotenv()

OUT = Path(__file__).parent / "enrollment_cohort.parquet"


def fetch_utm_from_mysql() -> pd.DataFrame:
    """Pula metric_course_enrollment do MySQL local."""
    conn = pymysql.connect(
        host=os.environ["MYSQL_ENROLLMENT_HOST"],
        port=int(os.environ.get("MYSQL_ENROLLMENT_PORT", "3306")),
        user=os.environ["MYSQL_ENROLLMENT_USER"],
        password=os.environ["MYSQL_ENROLLMENT_PASSWORD"],
        database=os.environ["MYSQL_ENROLLMENT_DB"],
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
        connect_timeout=20,
        read_timeout=600,
    )
    print("MySQL: lendo metric_course_enrollment…")
    rows = []
    with conn.cursor() as cur:
        cur.execute("""
            SELECT course_enrollment_id,
                   NULLIF(TRIM(utm_source), '')   AS utm_source,
                   NULLIF(TRIM(utm_medium), '')   AS utm_medium,
                   NULLIF(TRIM(utm_campaign), '') AS utm_campaign,
                   created_at AS metric_created_at
            FROM metric_course_enrollment
        """)
        while True:
            chunk = cur.fetchmany(50_000)
            if not chunk:
                break
            rows.extend(chunk)
            print(f"  …{len(rows):,} rows")
    conn.close()
    df = pd.DataFrame(rows)
    # dedup: 1 row por enrollment (último por metric_created_at)
    df = df.sort_values("metric_created_at").drop_duplicates("course_enrollment_id", keep="last")
    print(f"MySQL: {len(df):,} matrículas com UTM tracking")
    return df


def fetch_enrollment_summary_from_bq() -> pd.DataFrame:
    """Lê marts.enrollment_summary do BQ."""
    print("BQ: lendo marts.enrollment_summary…")
    client = bigquery.Client(project="elevify-data-platform")
    df = client.query("""
        SELECT
          enrollment_id, student_id, course_id, course_title, region, language,
          created_at AS enrollment_created_at,
          access_status, archived, script_selected,
          country_name, continent, continent_code, subregion,
          primary_language, primary_language_code, language_family,
          income_tier, currency, fx_volatility_tier, market_tier,
          is_paid, is_attempt_paid, is_checkout
        FROM `elevify-data-platform.marts.enrollment_summary`
    """).to_dataframe()
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].astype("string")
    df["enrollment_created_at"] = pd.to_datetime(df["enrollment_created_at"], utc=True).dt.tz_localize(None)
    print(f"BQ: {len(df):,} enrollments")
    return df


def fetch_payment_provider_info() -> pd.DataFrame:
    """Pega último provider/método tentado por (student_id, course_id) — pra análise por provider."""
    print("BQ: lendo provider/method por user×course…")
    client = bigquery.Client(project="elevify-data-platform")
    df = client.query("""
        WITH p AS (
          SELECT
            es.student_id,
            es.course_id,
            ap.provider_type,
            ap.payment_method,
            ap.is_paid AS pay_paid,
            ap.amount_paid_usd,
            ap.dt_column,
            ROW_NUMBER() OVER (PARTITION BY es.student_id, es.course_id ORDER BY ap.dt_column DESC) AS rn_last,
            ROW_NUMBER() OVER (PARTITION BY es.student_id, es.course_id, ap.is_paid ORDER BY ap.dt_column DESC) AS rn_paid
          FROM `elevify-data-platform.marts.all_payments_base` ap
          JOIN `elevify-data-platform.marts.enrollment_summary_base` es
            ON es.enrollment_id = ap.course_enrollment_id
          WHERE ap.course_enrollment_id IS NOT NULL
        )
        SELECT
          student_id, course_id,
          MAX(IF(rn_last = 1, provider_type, NULL))      AS last_provider,
          MAX(IF(rn_last = 1, payment_method, NULL))     AS last_method,
          MAX(IF(rn_paid = 1 AND pay_paid, provider_type, NULL))  AS paid_provider,
          MAX(IF(rn_paid = 1 AND pay_paid, payment_method, NULL)) AS paid_method,
          SUM(IF(pay_paid, amount_paid_usd, 0))          AS total_paid_usd,
          COUNT(*)                                       AS n_payment_attempts
        FROM p
        GROUP BY student_id, course_id
    """).to_dataframe()
    for col in df.select_dtypes(include=["object"]).columns:
        df[col] = df[col].astype("string")
    df["total_paid_usd"] = pd.to_numeric(df["total_paid_usd"], errors="coerce").fillna(0.0)
    print(f"BQ: {len(df):,} pares (user, course) com payment")
    return df


def main():
    utm = fetch_utm_from_mysql()
    enr = fetch_enrollment_summary_from_bq()
    pay = fetch_payment_provider_info()

    # merge UTM no enrollment
    df = enr.merge(
        utm[["course_enrollment_id", "utm_source", "utm_medium", "utm_campaign"]],
        left_on="enrollment_id",
        right_on="course_enrollment_id",
        how="left",
    ).drop(columns=["course_enrollment_id"])

    # merge provider info
    df = df.merge(pay, on=["student_id", "course_id"], how="left")
    df["last_provider"] = df["last_provider"].astype("string")
    df["last_method"] = df["last_method"].astype("string")
    df["paid_provider"] = df["paid_provider"].astype("string")
    df["paid_method"] = df["paid_method"].astype("string")
    df["total_paid_usd"] = df["total_paid_usd"].fillna(0.0)
    df["n_payment_attempts"] = df["n_payment_attempts"].fillna(0).astype(int)

    # normaliza UTM (uppercase, vazio→UNKNOWN)
    for c in ("utm_source", "utm_medium", "utm_campaign"):
        df[c] = df[c].astype("string").str.upper().fillna("UNKNOWN")
        df[c] = df[c].mask(df[c] == "", "UNKNOWN")

    print(f"\nFinal cohort: {len(df):,} enrollments")
    print(f"  com UTM source != UNKNOWN: {(df['utm_source'] != 'UNKNOWN').sum():,}")
    print(f"  checkout: {df['is_checkout'].sum():,}")
    print(f"  tentou pagar: {df['is_attempt_paid'].sum():,}")
    print(f"  pagou: {df['is_paid'].sum():,}")
    print(f"  revenue total: ${df['total_paid_usd'].sum():,.0f}")

    df.to_parquet(OUT)
    print(f"\nsalvo em: {OUT}")


if __name__ == "__main__":
    main()
