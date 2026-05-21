"""Gera TODOS os gráficos + agrega métricas. Roda primeiro, antes do PDF.

Cohort: 1 row por enrollment, com UTM real e flags de funil.
Funil: Enrollment → Checkout → Payment Attempt → Paid.

Output:
  charts/*.png — gráficos PNG
  _aggs.pkl    — DataFrames pré-computados pra reuso no PDF
"""
from __future__ import annotations

import pickle
import warnings
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from matplotlib.patches import Patch

warnings.filterwarnings("ignore")

BASE = Path(__file__).parent
DATA = BASE / "enrollment_cohort.parquet"
CHARTS = BASE / "charts"
CHARTS.mkdir(exist_ok=True)

# Style
sns.set_theme(style="whitegrid", palette="deep")
plt.rcParams.update({
    "figure.figsize": (10, 5.5),
    "figure.dpi": 130,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "axes.spines.top": False,
    "axes.spines.right": False,
})

C_ENROLL = "#6366f1"   # indigo
C_CHECK = "#3b82f6"    # blue
C_ATTEMPT = "#f59e0b"  # amber
C_PAID = "#10b981"     # green
PALETTE = [C_ENROLL, C_CHECK, C_ATTEMPT, C_PAID]

df = pd.read_parquet(DATA)
df["enrollment_created_at"] = pd.to_datetime(df["enrollment_created_at"])
df["event_date"] = df["enrollment_created_at"].dt.date

# fill NaN dims
for c in ("country_name", "continent", "subregion", "market_tier",
          "income_tier", "language_family", "primary_language",
          "fx_volatility_tier", "currency"):
    df[c] = df[c].fillna("Unknown").astype("string")

print(f"Cohort: {len(df):,} enrollments")


# =========================================================================
# Helpers
# =========================================================================
def funnel_agg(d: pd.DataFrame, by, min_enrolls: int = 0) -> pd.DataFrame:
    if isinstance(by, str):
        by = [by]
    g = (
        d.groupby(by, dropna=False)
        .agg(
            enrollments=("enrollment_id", "count"),
            checkouts=("is_checkout", "sum"),
            attempts=("is_attempt_paid", "sum"),
            paid=("is_paid", "sum"),
            revenue_usd=("total_paid_usd", "sum"),
        )
        .reset_index()
    )
    g["checkout_rate"] = g["checkouts"] / g["enrollments"]
    g["attempt_rate"] = g["attempts"] / g["enrollments"]
    g["paid_rate"] = g["paid"] / g["enrollments"]
    g["check_to_pay"] = np.where(g["checkouts"] > 0, g["paid"] / g["checkouts"], 0)
    g["attempt_to_pay"] = np.where(g["attempts"] > 0, g["paid"] / g["attempts"], 0)
    g["arpu_usd"] = np.where(g["enrollments"] > 0, g["revenue_usd"] / g["enrollments"], 0)
    g = g[g["enrollments"] >= min_enrolls].copy()
    return g.sort_values("enrollments", ascending=False)


def save_fig(name: str, fig=None):
    path = CHARTS / f"{name}.png"
    if fig is None:
        fig = plt.gcf()
    fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return path


def fmt_int(v):
    return f"{int(v):,}".replace(",", ".")


def fmt_pct(v):
    return f"{v*100:.1f}%"


def fmt_usd(v):
    return f"${v:,.0f}".replace(",", ".")


# =========================================================================
# 1. Funil global
# =========================================================================
total = len(df)
checkouts = int(df["is_checkout"].sum())
attempts = int(df["is_attempt_paid"].sum())
paid = int(df["is_paid"].sum())
revenue = float(df["total_paid_usd"].sum())

print(f"\nFunnel: {total:,} → {checkouts:,} → {attempts:,} → {paid:,}")
print(f"Revenue: {fmt_usd(revenue)}")

fig, ax = plt.subplots(figsize=(10, 5.5))
stages = ["Matrícula", "Checkout", "Tentou pagar", "Pagou"]
counts = [total, checkouts, attempts, paid]
rates = [c / counts[0] for c in counts]
bars = ax.barh(stages, counts, color=PALETTE, edgecolor="white", linewidth=1.5)
for i, (b, c, r) in enumerate(zip(bars, counts, rates)):
    ax.text(c + total * 0.01, b.get_y() + b.get_height() / 2,
            f"{fmt_int(c)}  ({fmt_pct(r)})", va="center", fontsize=11, fontweight="bold")
ax.set_xlim(0, total * 1.2)
ax.set_xlabel("Enrollments")
ax.set_title("Funil global — matrícula → checkout → tentou → pagou", fontsize=14, pad=15)
ax.invert_yaxis()
save_fig("01_funnel_global")

# Stage→Stage conversion
fig, ax = plt.subplots(figsize=(10, 4))
labels = ["Matrícula → Checkout", "Checkout → Tentou", "Tentou → Pagou", "Matrícula → Pagou"]
vals = [checkouts / total, attempts / checkouts if checkouts else 0,
        paid / attempts if attempts else 0, paid / total]
ax.barh(labels, [v * 100 for v in vals], color=["#a5b4fc", "#93c5fd", "#fcd34d", "#6ee7b7"])
for i, v in enumerate(vals):
    ax.text(v * 100 + 0.3, i, f"{v*100:.2f}%", va="center", fontsize=11, fontweight="bold")
ax.set_xlabel("Conversão %")
ax.set_title("Conversões por estágio", fontsize=13)
ax.invert_yaxis()
save_fig("01b_stage_conversion")


# =========================================================================
# 2. UTM source
# =========================================================================
by_src = funnel_agg(df, "utm_source", min_enrolls=500)
by_src_known = by_src[by_src["utm_source"] != "UNKNOWN"].head(15).copy()

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
axes[0].barh(by_src_known["utm_source"], by_src_known["enrollments"], color=C_ENROLL)
axes[0].set_xlabel("Enrollments")
axes[0].set_title("Volume de matrículas por UTM source (top 15)", fontsize=12)
axes[0].invert_yaxis()
axes[0].set_xscale("log")
for i, v in enumerate(by_src_known["enrollments"]):
    axes[0].text(v * 1.05, i, fmt_int(v), va="center", fontsize=8)

axes[1].barh(by_src_known["utm_source"], by_src_known["paid_rate"] * 100, color=C_PAID)
axes[1].set_xlabel("Taxa de pagamento (matr → pago) %")
axes[1].set_title("Conversão por UTM source (top 15)", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(by_src_known["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=8)
save_fig("02_utm_source")

# Funil stacked por source (top 10)
top10_src = by_src_known.head(10).copy()
fig, ax = plt.subplots(figsize=(11, 5.5))
x = np.arange(len(top10_src))
w = 0.2
ax.bar(x - 1.5 * w, top10_src["enrollments"], w, label="Matrícula", color=C_ENROLL)
ax.bar(x - 0.5 * w, top10_src["checkouts"], w, label="Checkout", color=C_CHECK)
ax.bar(x + 0.5 * w, top10_src["attempts"], w, label="Tentou", color=C_ATTEMPT)
ax.bar(x + 1.5 * w, top10_src["paid"], w, label="Pagou", color=C_PAID)
ax.set_xticks(x)
ax.set_xticklabels(top10_src["utm_source"], rotation=30, ha="right", fontsize=9)
ax.set_yscale("log")
ax.set_ylabel("Eventos (log)")
ax.set_title("Funil completo por UTM source (top 10)", fontsize=12)
ax.legend(loc="upper right")
save_fig("02b_utm_source_funnel")

# Taxas (checkout + paid) lado a lado
fig, ax = plt.subplots(figsize=(11, 5))
x = np.arange(len(top10_src))
w = 0.3
ax.bar(x - w/2, top10_src["checkout_rate"] * 100, w, label="Checkout rate", color=C_CHECK)
ax.bar(x + w/2, top10_src["paid_rate"] * 100, w, label="Paid rate", color=C_PAID)
ax.set_xticks(x)
ax.set_xticklabels(top10_src["utm_source"], rotation=30, ha="right", fontsize=9)
ax.set_ylabel("Conversão %")
ax.set_title("UTM source × taxas (checkout e pagamento) — top 10", fontsize=12)
ax.legend()
save_fig("02c_utm_source_rates")


# =========================================================================
# 3. UTM medium
# =========================================================================
by_med = funnel_agg(df, "utm_medium", min_enrolls=500)
by_med_known = by_med[by_med["utm_medium"] != "UNKNOWN"].head(15).copy()

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
axes[0].barh(by_med_known["utm_medium"], by_med_known["enrollments"], color=C_ENROLL)
axes[0].set_title("Volume por UTM medium (top 15)", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")

axes[1].barh(by_med_known["utm_medium"], by_med_known["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Conversão por UTM medium", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
for i, v in enumerate(by_med_known["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=7)
save_fig("03_utm_medium")


# =========================================================================
# 4. UTM campaign
# =========================================================================
by_camp = funnel_agg(df, "utm_campaign", min_enrolls=300)
by_camp_known = by_camp[by_camp["utm_campaign"] != "UNKNOWN"].head(20).copy()

if len(by_camp_known) > 0:
    fig, axes = plt.subplots(1, 2, figsize=(14, 7))
    axes[0].barh(by_camp_known["utm_campaign"], by_camp_known["enrollments"], color=C_ENROLL)
    axes[0].set_title("Volume por campaign (top 20)", fontsize=12)
    axes[0].set_xlabel("Enrollments")
    axes[0].invert_yaxis()
    axes[0].set_xscale("log")
    axes[0].tick_params(axis="y", labelsize=8)

    axes[1].barh(by_camp_known["utm_campaign"], by_camp_known["paid_rate"] * 100, color=C_PAID)
    axes[1].set_title("Conversão por campaign", fontsize=12)
    axes[1].set_xlabel("Paid rate %")
    axes[1].invert_yaxis()
    axes[1].tick_params(axis="y", labelsize=8)
    for i, v in enumerate(by_camp_known["paid_rate"]):
        axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=7)
    save_fig("04_utm_campaign")


# =========================================================================
# 5. Source × Medium combinations
# =========================================================================
sm = funnel_agg(df, ["utm_source", "utm_medium"], min_enrolls=500)
sm_known = sm[(sm["utm_source"] != "UNKNOWN") & (sm["utm_medium"] != "UNKNOWN")].head(20).copy()
sm_known["combo"] = sm_known["utm_source"] + " · " + sm_known["utm_medium"]

fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(sm_known["combo"], sm_known["paid_rate"] * 100, color=C_PAID)
for i, (v, n) in enumerate(zip(sm_known["paid_rate"], sm_known["enrollments"])):
    ax.text(v * 100 + 0.05, i, f"{v*100:.2f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Paid rate %")
ax.set_title("Top 20 combinações source × medium por conversão (min 500 matrículas)", fontsize=12)
ax.invert_yaxis()
save_fig("05_source_medium_combos")


# =========================================================================
# 6. Curso (top N)
# =========================================================================
by_course = funnel_agg(df, ["course_id", "course_title"], min_enrolls=100)
by_course = by_course.dropna(subset=["course_title"])
top20_c = by_course.head(20).copy()
top20_c["title_short"] = top20_c["course_title"].astype(str).str.slice(0, 45)

fig, axes = plt.subplots(1, 2, figsize=(15, 8))
axes[0].barh(top20_c["title_short"], top20_c["enrollments"], color=C_ENROLL)
axes[0].set_title("Top 20 cursos por volume de matrícula", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].tick_params(axis="y", labelsize=8)

axes[1].barh(top20_c["title_short"], top20_c["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Paid rate dos top 20 cursos", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
axes[1].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top20_c["paid_rate"]):
    axes[1].text(v * 100 + 0.03, i, f"{v*100:.2f}%", va="center", fontsize=7)
save_fig("06_course_top20")

# Top 20 cursos por checkout rate
top20_c_chk = by_course.sort_values("checkout_rate", ascending=False).head(20).copy()
top20_c_chk["title_short"] = top20_c_chk["course_title"].astype(str).str.slice(0, 45)
fig, axes = plt.subplots(1, 2, figsize=(15, 8))
axes[0].barh(top20_c_chk["title_short"], top20_c_chk["checkout_rate"] * 100, color=C_CHECK)
axes[0].set_title("Top 20 cursos por taxa de CHECKOUT", fontsize=12)
axes[0].set_xlabel("Checkout rate %")
axes[0].invert_yaxis()
axes[0].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top20_c_chk["checkout_rate"]):
    axes[0].text(v * 100 + 0.05, i, f"{v*100:.1f}%", va="center", fontsize=7)

# Top por paid rate
top20_c_paid = by_course.sort_values("paid_rate", ascending=False).head(20).copy()
top20_c_paid["title_short"] = top20_c_paid["course_title"].astype(str).str.slice(0, 45)
axes[1].barh(top20_c_paid["title_short"], top20_c_paid["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Top 20 cursos por taxa de PAGAMENTO", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
axes[1].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top20_c_paid["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.1f}%", va="center", fontsize=7)
save_fig("06b_course_top_rates")

# Scatter volume × paid rate
fig, ax = plt.subplots(figsize=(11, 7))
ax.scatter(by_course["enrollments"], by_course["paid_rate"] * 100,
           alpha=0.5, s=35, color=C_PAID, edgecolor="white")
ax.set_xscale("log")
ax.set_xlabel("Matrículas (log)")
ax.set_ylabel("Paid rate %")
ax.set_title("Volume × Conversão por curso", fontsize=13)
median_paid = by_course["paid_rate"].median() * 100
median_vol = by_course["enrollments"].median()
ax.axhline(median_paid, color="grey", linestyle="--", alpha=0.5)
ax.axvline(median_vol, color="grey", linestyle="--", alpha=0.5)
ax.text(median_vol * 1.5, median_paid * 2, "ESCALAR\n(alta conv, baixo vol)",
        fontsize=10, color="#0a7d23", fontweight="bold", alpha=0.7)
ax.text(median_vol * 30, median_paid * 0.3, "CORRIGIR\n(alta vol, baixa conv)",
        fontsize=10, color="#c62828", fontweight="bold", alpha=0.7)
save_fig("06c_course_scatter")


# =========================================================================
# 7. País (top + checkout rate vs paid rate)
# =========================================================================
by_country = funnel_agg(df, "country_name", min_enrolls=500)
top_c = by_country.head(20).copy()

fig, axes = plt.subplots(1, 3, figsize=(16, 7))
axes[0].barh(top_c["country_name"], top_c["enrollments"], color=C_ENROLL)
axes[0].set_title("Top 20 países por matrículas", fontsize=11)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")
axes[0].tick_params(axis="y", labelsize=8)

axes[1].barh(top_c["country_name"], top_c["checkout_rate"] * 100, color=C_CHECK)
axes[1].set_title("Checkout rate (top 20 países)", fontsize=11)
axes[1].set_xlabel("Checkout rate %")
axes[1].invert_yaxis()
axes[1].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top_c["checkout_rate"]):
    axes[1].text(v * 100 + 0.1, i, f"{v*100:.1f}%", va="center", fontsize=7)

axes[2].barh(top_c["country_name"], top_c["paid_rate"] * 100, color=C_PAID)
axes[2].set_title("Paid rate (top 20 países)", fontsize=11)
axes[2].set_xlabel("Paid rate %")
axes[2].invert_yaxis()
axes[2].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top_c["paid_rate"]):
    axes[2].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=7)
save_fig("07_country_top20")


# =========================================================================
# 8. Continente
# =========================================================================
by_cont = funnel_agg(df, "continent", min_enrolls=10)
by_cont = by_cont[by_cont["continent"] != "Unknown"]

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
axes[0].bar(by_cont["continent"], by_cont["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por continente", fontsize=12)
axes[0].set_ylabel("Enrollments")
axes[0].set_yscale("log")
axes[0].tick_params(axis="x", rotation=20, labelsize=9)
for i, v in enumerate(by_cont["enrollments"]):
    axes[0].text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=8)

x = np.arange(len(by_cont))
w = 0.35
axes[1].bar(x - w/2, by_cont["checkout_rate"] * 100, w, label="Checkout %", color=C_CHECK)
axes[1].bar(x + w/2, by_cont["paid_rate"] * 100, w, label="Paid %", color=C_PAID)
axes[1].set_xticks(x)
axes[1].set_xticklabels(by_cont["continent"], rotation=20, fontsize=9)
axes[1].set_title("Checkout e Paid rate por continente", fontsize=12)
axes[1].set_ylabel("Conversão %")
axes[1].legend()
save_fig("08_continent")


# =========================================================================
# 9. Subregion (sub-região da ONU M49)
# =========================================================================
by_sub = funnel_agg(df, "subregion", min_enrolls=200)
by_sub_known = by_sub[by_sub["subregion"] != "Unknown"].copy()

fig, axes = plt.subplots(1, 2, figsize=(15, 7))
axes[0].barh(by_sub_known["subregion"], by_sub_known["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por sub-região", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")
axes[0].tick_params(axis="y", labelsize=8)

axes[1].barh(by_sub_known["subregion"], by_sub_known["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Paid rate por sub-região", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
axes[1].tick_params(axis="y", labelsize=8)
for i, v in enumerate(by_sub_known["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=7)
save_fig("09_subregion")


# =========================================================================
# 10. Market tier
# =========================================================================
by_mt = funnel_agg(df, "market_tier", min_enrolls=10)

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
axes[0].barh(by_mt["market_tier"], by_mt["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por market_tier", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")

x = np.arange(len(by_mt))
w = 0.3
axes[1].bar(x - w/2, by_mt["checkout_rate"] * 100, w, label="Checkout %", color=C_CHECK)
axes[1].bar(x + w/2, by_mt["paid_rate"] * 100, w, label="Paid %", color=C_PAID)
axes[1].set_xticks(x)
axes[1].set_xticklabels(by_mt["market_tier"], rotation=25, fontsize=8, ha="right")
axes[1].set_title("Checkout e Paid rate por market_tier", fontsize=12)
axes[1].set_ylabel("Conversão %")
axes[1].legend()
save_fig("10_market_tier")


# =========================================================================
# 11. Income tier (PPP — World Bank)
# =========================================================================
by_inc = funnel_agg(df, "income_tier", min_enrolls=100)
income_order = ["high", "upper_middle", "lower_middle", "low", "unknown", "Unknown"]
order_map = {v: i for i, v in enumerate(income_order)}
by_inc["_o"] = by_inc["income_tier"].map(order_map).fillna(99)
by_inc = by_inc.sort_values("_o").drop(columns="_o")

fig, axes = plt.subplots(1, 3, figsize=(15, 5))
axes[0].bar(by_inc["income_tier"], by_inc["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por income_tier (PPP)", fontsize=12)
axes[0].set_ylabel("Enrollments")
axes[0].set_yscale("log")
axes[0].tick_params(axis="x", rotation=15, labelsize=9)
for i, v in enumerate(by_inc["enrollments"]):
    axes[0].text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=8)

axes[1].bar(by_inc["income_tier"], by_inc["checkout_rate"] * 100, color=C_CHECK)
axes[1].set_title("Checkout rate por income tier", fontsize=12)
axes[1].set_ylabel("Checkout %")
axes[1].tick_params(axis="x", rotation=15, labelsize=9)
for i, v in enumerate(by_inc["checkout_rate"]):
    axes[1].text(i, v * 100, f"{v*100:.1f}%", ha="center", va="bottom", fontsize=8)

axes[2].bar(by_inc["income_tier"], by_inc["paid_rate"] * 100, color=C_PAID)
axes[2].set_title("Paid rate por income tier", fontsize=12)
axes[2].set_ylabel("Paid %")
axes[2].tick_params(axis="x", rotation=15, labelsize=9)
for i, v in enumerate(by_inc["paid_rate"]):
    axes[2].text(i, v * 100, f"{v*100:.2f}%", ha="center", va="bottom", fontsize=8)
save_fig("11_income_tier")


# =========================================================================
# 12. Language family + primary language
# =========================================================================
by_lang = funnel_agg(df, "language_family", min_enrolls=300)
by_lang_known = by_lang[by_lang["language_family"] != "Unknown"].head(10).copy()

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
axes[0].barh(by_lang_known["language_family"], by_lang_known["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por language_family", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")

axes[1].barh(by_lang_known["language_family"], by_lang_known["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Paid rate por language_family", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
for i, v in enumerate(by_lang_known["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=8)
save_fig("12_language_family")

# top primary languages
by_pl = funnel_agg(df, "primary_language", min_enrolls=500)
by_pl_known = by_pl[by_pl["primary_language"] != "Unknown"].head(12).copy()
fig, ax = plt.subplots(figsize=(11, 5.5))
x = np.arange(len(by_pl_known))
w = 0.3
ax.bar(x - w/2, by_pl_known["checkout_rate"] * 100, w, label="Checkout %", color=C_CHECK)
ax.bar(x + w/2, by_pl_known["paid_rate"] * 100, w, label="Paid %", color=C_PAID)
ax.set_xticks(x)
ax.set_xticklabels(by_pl_known["primary_language"], rotation=30, ha="right", fontsize=8)
ax.set_title("Checkout e Paid rate por idioma principal (top 12)", fontsize=12)
ax.set_ylabel("Conversão %")
ax.legend()
save_fig("12b_primary_language")


# =========================================================================
# 13. FX volatility tier
# =========================================================================
by_fx = funnel_agg(df, "fx_volatility_tier", min_enrolls=100)
fx_order = {"low": 0, "medium": 1, "high": 2}
by_fx["_o"] = by_fx["fx_volatility_tier"].map(fx_order).fillna(99)
by_fx = by_fx.sort_values("_o").drop(columns="_o")

fig, axes = plt.subplots(1, 3, figsize=(15, 5))
axes[0].bar(by_fx["fx_volatility_tier"], by_fx["enrollments"], color=C_ENROLL)
axes[0].set_title("Matrículas por fx_volatility_tier", fontsize=12)
axes[0].set_ylabel("Enrollments")
axes[0].set_yscale("log")
for i, v in enumerate(by_fx["enrollments"]):
    axes[0].text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=9)

axes[1].bar(by_fx["fx_volatility_tier"], by_fx["checkout_rate"] * 100, color=C_CHECK)
axes[1].set_title("Checkout rate por FX tier", fontsize=12)
for i, v in enumerate(by_fx["checkout_rate"]):
    axes[1].text(i, v * 100, f"{v*100:.1f}%", ha="center", va="bottom", fontsize=9)

axes[2].bar(by_fx["fx_volatility_tier"], by_fx["paid_rate"] * 100, color=C_PAID)
axes[2].set_title("Paid rate por FX tier", fontsize=12)
for i, v in enumerate(by_fx["paid_rate"]):
    axes[2].text(i, v * 100, f"{v*100:.2f}%", ha="center", va="bottom", fontsize=9)
save_fig("13_fx_volatility")


# =========================================================================
# 14. Provider de pagamento
# =========================================================================
# Para tentativa: usar last_provider (filtrar quem tentou)
df_with_pay = df[df["last_provider"].notna() & (df["last_provider"] != "")].copy()
by_prov_att = (
    df_with_pay.groupby("last_provider")
    .agg(attempts=("enrollment_id", "count"), paid=("is_paid", "sum"),
         revenue_usd=("total_paid_usd", "sum"))
    .reset_index()
)
by_prov_att["attempt_to_pay"] = by_prov_att["paid"] / by_prov_att["attempts"]
by_prov_att = by_prov_att.sort_values("attempts", ascending=False)

fig, axes = plt.subplots(1, 3, figsize=(16, 5.5))
axes[0].barh(by_prov_att["last_provider"], by_prov_att["attempts"], color=C_ATTEMPT)
axes[0].set_title("Tentativas por provider", fontsize=12)
axes[0].set_xlabel("Attempts")
axes[0].invert_yaxis()
for i, v in enumerate(by_prov_att["attempts"]):
    axes[0].text(v + by_prov_att["attempts"].max() * 0.01, i, fmt_int(v), va="center", fontsize=8)

axes[1].barh(by_prov_att["last_provider"], by_prov_att["attempt_to_pay"] * 100, color=C_PAID)
axes[1].set_title("Sucesso (tentou → pagou) por provider", fontsize=12)
axes[1].set_xlabel("Success rate %")
axes[1].invert_yaxis()
for i, v in enumerate(by_prov_att["attempt_to_pay"]):
    axes[1].text(v * 100 + 0.5, i, f"{v*100:.1f}%", va="center", fontsize=8)

axes[2].barh(by_prov_att["last_provider"], by_prov_att["revenue_usd"], color="#16a34a")
axes[2].set_title("Revenue (USD) por provider", fontsize=12)
axes[2].set_xlabel("USD")
axes[2].invert_yaxis()
for i, v in enumerate(by_prov_att["revenue_usd"]):
    axes[2].text(v + by_prov_att["revenue_usd"].max() * 0.01, i, fmt_usd(v), va="center", fontsize=8)
save_fig("14_provider")


# =========================================================================
# 15. Provider × Método (top 25)
# =========================================================================
by_pm = (
    df_with_pay.groupby(["last_provider", "last_method"])
    .agg(attempts=("enrollment_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
by_pm["success_rate"] = by_pm["paid"] / by_pm["attempts"]
by_pm = by_pm[by_pm["attempts"] >= 50].sort_values("attempts", ascending=False)
top_pm = by_pm.head(25).copy()
top_pm["combo"] = top_pm["last_provider"] + " · " + top_pm["last_method"]

fig, ax = plt.subplots(figsize=(11, 8))
ax.barh(top_pm["combo"], top_pm["success_rate"] * 100, color=C_PAID)
for i, (v, n) in enumerate(zip(top_pm["success_rate"], top_pm["attempts"])):
    ax.text(v * 100 + 0.5, i, f"{v*100:.1f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Taxa de sucesso (tentou → pagou) %")
ax.set_title("Top 25 combos provider × payment_method (min 50 tentativas)", fontsize=12)
ax.invert_yaxis()
save_fig("15_provider_method")


# =========================================================================
# 16. Cross-tab heatmaps
# =========================================================================
def make_heatmap(data, index, columns, name, min_n=200, title_suffix=""):
    pvt = (
        data.groupby([index, columns])
        .agg(n=("enrollment_id", "count"), p=("is_paid", "sum"))
        .reset_index()
    )
    pvt["rate"] = pvt["p"] / pvt["n"]
    pvt = pvt[pvt["n"] >= min_n]
    if len(pvt) == 0:
        return
    heat = pvt.pivot(index=index, columns=columns, values="rate") * 100
    heat = heat.astype(float)
    h = max(4, len(heat) * 0.4)
    w = max(6, len(heat.columns) * 1.1)
    fig, ax = plt.subplots(figsize=(w, h))
    arr = heat.values
    sns.heatmap(heat, annot=True, fmt=".1f", cmap="RdYlGn",
                center=np.nanmean(arr) if not np.isnan(np.nanmean(arr)) else 0,
                cbar_kws={"label": "Paid rate %"},
                ax=ax, linewidths=0.4, annot_kws={"fontsize": 8})
    ax.set_title(f"Paid rate (%) — {index} × {columns}{title_suffix}\n(min {min_n} matrículas/célula)", fontsize=11)
    save_fig(name)


# UTM source × continente
make_heatmap(df[df["utm_source"] != "UNKNOWN"], "utm_source", "continent", "16_cross_source_continent", min_n=200)
# UTM medium × market_tier
make_heatmap(df[df["utm_medium"] != "UNKNOWN"], "utm_medium", "market_tier", "17_cross_medium_market", min_n=200)
# UTM source × income_tier
make_heatmap(df[df["utm_source"] != "UNKNOWN"], "utm_source", "income_tier", "18_cross_source_income", min_n=200)
# Provider × continente
make_heatmap(df_with_pay, "last_provider", "continent", "19_cross_provider_continent", min_n=50)
# Provider × income_tier
make_heatmap(df_with_pay, "last_provider", "income_tier", "20_cross_provider_income", min_n=50)


# =========================================================================
# 17. Time series
# =========================================================================
df["event_month"] = df["enrollment_created_at"].dt.to_period("M").dt.to_timestamp()
ts = (
    df.groupby("event_month")
    .agg(enrollments=("enrollment_id", "count"),
         checkouts=("is_checkout", "sum"),
         paid=("is_paid", "sum"))
    .reset_index()
)
ts["checkout_rate"] = ts["checkouts"] / ts["enrollments"]
ts["paid_rate"] = ts["paid"] / ts["enrollments"]

fig, ax1 = plt.subplots(figsize=(13, 5))
ax1.fill_between(ts["event_month"], ts["enrollments"], alpha=0.3, color=C_ENROLL, label="Matrículas/mês")
ax1.set_ylabel("Matrículas/mês", color=C_ENROLL)
ax1.tick_params(axis="y", labelcolor=C_ENROLL)
ax2 = ax1.twinx()
ax2.plot(ts["event_month"], ts["paid_rate"] * 100, color=C_PAID, linewidth=2, label="Paid rate %")
ax2.set_ylabel("Paid rate %", color=C_PAID)
ax2.tick_params(axis="y", labelcolor=C_PAID)
fig.suptitle("Volume de matrículas e conversão ao longo do tempo (mensal)", fontsize=13)
save_fig("21_timeseries")


# =========================================================================
# 18. Oportunidades — quadrantes (curso × país × tier)
# =========================================================================
combos = funnel_agg(df, ["course_title", "country_name", "market_tier"], min_enrolls=50)
combos = combos.dropna(subset=["course_title"])
median_pr = combos["paid_rate"].median() * 100
median_vol = combos["enrollments"].median()

# escalar: alta conv, baixo volume
opp_scale = combos[
    (combos["paid_rate"] * 100 >= median_pr * 1.5)
    & (combos["enrollments"] < median_vol * 4)
    & (combos["paid"] >= 5)
].sort_values("paid_rate", ascending=False).head(25)

# corrigir: alto volume, baixa conv
opp_fix = combos[
    (combos["paid_rate"] * 100 <= median_pr * 0.5)
    & (combos["enrollments"] >= median_vol * 3)
].sort_values("enrollments", ascending=False).head(25)

# Scatter
fig, ax = plt.subplots(figsize=(12, 7))
colors_map = combos["market_tier"].map({
    "core": "#3b82f6", "expansion": "#f59e0b",
}).fillna("#9ca3af")
ax.scatter(combos["enrollments"], combos["paid_rate"] * 100, alpha=0.45, s=35,
           c=colors_map, edgecolor="white")
ax.set_xscale("log")
ax.axhline(median_pr, color="grey", linestyle="--", alpha=0.5)
ax.axvline(median_vol, color="grey", linestyle="--", alpha=0.5)
ax.set_xlabel("Matrículas — curso × país × tier (log)")
ax.set_ylabel("Paid rate %")
ax.set_title("Mapa de oportunidades — curso × país × tier (min 50 matrículas)\n"
             f"medianas: {median_vol:.0f} matr, {median_pr:.1f}% paid", fontsize=12)
ax.text(median_vol * 1.3, median_pr * 1.8 + 1, "ESCALAR\n(alta conv, baixo vol)",
        fontsize=10, color="#0a7d23", fontweight="bold")
ax.text(median_vol * 20, median_pr * 0.2, "CORRIGIR\n(alta vol, baixa conv)",
        fontsize=10, color="#c62828", fontweight="bold")
ax.legend(handles=[
    Patch(color="#3b82f6", label="core"),
    Patch(color="#f59e0b", label="expansion"),
    Patch(color="#9ca3af", label="exploration"),
], loc="upper right")
save_fig("22_opp_scatter")


# UTM × tier — onde valeria escalar ads
sm_tier = (
    df[df["utm_source"] != "UNKNOWN"]
    .groupby(["utm_source", "utm_medium", "market_tier"])
    .agg(n=("enrollment_id", "count"), p=("is_paid", "sum"))
    .reset_index()
)
sm_tier["rate"] = sm_tier["p"] / sm_tier["n"]
sm_tier_top = sm_tier[(sm_tier["n"] >= 300) & (sm_tier["rate"] >= 0.02)].sort_values("rate", ascending=False).head(20)
sm_tier_top["label"] = sm_tier_top["utm_source"] + " · " + sm_tier_top["utm_medium"] + " (" + sm_tier_top["market_tier"] + ")"

fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(sm_tier_top["label"], sm_tier_top["rate"] * 100, color=C_PAID)
for i, (v, n) in enumerate(zip(sm_tier_top["rate"], sm_tier_top["n"])):
    ax.text(v * 100 + 0.05, i, f"{v*100:.2f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Paid rate %")
ax.set_title("Top 20 nichos source × medium × tier por conversão (min 300, ≥2%)", fontsize=11)
ax.invert_yaxis()
save_fig("23_ads_targets")


# =========================================================================
# 19. Currency
# =========================================================================
by_curr = funnel_agg(df, "currency", min_enrolls=300)
by_curr_known = by_curr[~by_curr["currency"].isin(["Unknown", pd.NA])].head(15).copy()
fig, axes = plt.subplots(1, 2, figsize=(13, 6))
axes[0].barh(by_curr_known["currency"], by_curr_known["enrollments"], color=C_ENROLL)
axes[0].set_title("Volume por moeda do país", fontsize=12)
axes[0].set_xlabel("Enrollments")
axes[0].invert_yaxis()
axes[0].set_xscale("log")

axes[1].barh(by_curr_known["currency"], by_curr_known["paid_rate"] * 100, color=C_PAID)
axes[1].set_title("Paid rate por moeda", fontsize=12)
axes[1].set_xlabel("Paid rate %")
axes[1].invert_yaxis()
for i, v in enumerate(by_curr_known["paid_rate"]):
    axes[1].text(v * 100 + 0.05, i, f"{v*100:.2f}%", va="center", fontsize=8)
save_fig("24_currency")


# =========================================================================
# Save aggregates pra reuso no PDF
# =========================================================================
aggs = {
    "totals": dict(
        total_enrollments=total, checkouts=checkouts, attempts=attempts, paid=paid,
        revenue_usd=revenue, checkout_rate=checkouts/total, paid_rate=paid/total,
    ),
    "by_src": by_src,
    "by_src_known": by_src_known,
    "by_med_known": by_med_known,
    "by_camp_known": by_camp_known,
    "sm_known": sm_known,
    "by_course": by_course,
    "top20_c": top20_c,
    "top20_c_chk": top20_c_chk,
    "top20_c_paid": top20_c_paid,
    "by_country": by_country,
    "by_cont": by_cont,
    "by_sub_known": by_sub_known,
    "by_mt": by_mt,
    "by_inc": by_inc,
    "by_lang_known": by_lang_known,
    "by_pl_known": by_pl_known,
    "by_fx": by_fx,
    "by_prov_att": by_prov_att,
    "by_pm": by_pm,
    "top_pm": top_pm,
    "opp_scale": opp_scale,
    "opp_fix": opp_fix,
    "sm_tier_top": sm_tier_top,
    "ts": ts,
    "by_curr_known": by_curr_known,
    "median_pr": median_pr,
    "median_vol": median_vol,
}

with open(BASE / "_aggs.pkl", "wb") as f:
    pickle.dump(aggs, f)

print(f"\n✓ Charts gerados: {len(list(CHARTS.glob('*.png')))} PNGs")
print(f"✓ Aggregates salvos em {BASE / '_aggs.pkl'}")
