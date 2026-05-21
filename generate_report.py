"""Gera relatório PDF detalhado de análise de funil de vendas.

Lê o dataset construído por build_dataset.py e produz:
  - charts/*.png — todos os gráficos do relatório
  - funnel_analysis.pdf — relatório final (40+ páginas)
"""
from __future__ import annotations

import warnings
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import (
    Image,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

warnings.filterwarnings("ignore")

BASE = Path(__file__).parent
DATA = BASE / "checkout_cohort.parquet"
CHARTS = BASE / "charts"
CHARTS.mkdir(exist_ok=True)
PDF_OUT = BASE / "funnel_analysis.pdf"


# =========================================================================
# Setup
# =========================================================================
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

PALETTE_FUNNEL = ["#3b82f6", "#f59e0b", "#10b981"]  # blue/amber/green
COLOR_CHECKOUT = PALETTE_FUNNEL[0]
COLOR_ATTEMPT = PALETTE_FUNNEL[1]
COLOR_PAID = PALETTE_FUNNEL[2]


df = pd.read_parquet(DATA)
df["event_date"] = pd.to_datetime(df["event_date"])
# fill UTM nulls com "UNKNOWN"
for c in ("source", "medium", "campaign"):
    df[c] = df[c].fillna("UNKNOWN")
df["country_name"] = df["country_name"].fillna("Unknown")
df["continent"] = df["continent"].fillna("Unknown")
df["market_tier"] = df["market_tier"].fillna("unknown")
df["income_tier"] = df["income_tier"].fillna("unknown")
df["language_family"] = df["language_family"].fillna("Unknown")

print(f"Total events: {len(df):,}")


# =========================================================================
# Helpers
# =========================================================================
def funnel_agg(d: pd.DataFrame, by, min_checkouts: int = 0) -> pd.DataFrame:
    """Agrega funil por uma ou mais colunas."""
    if isinstance(by, str):
        by = [by]
    g = (
        d.groupby(by, dropna=False)
        .agg(
            checkouts=("checkout_id", "count"),
            attempts=("has_payment_attempt", "sum"),
            paid=("is_paid", "sum"),
            revenue_usd=("total_paid_usd", "sum"),
        )
        .reset_index()
    )
    g["attempt_rate"] = g["attempts"] / g["checkouts"]
    g["paid_rate"] = g["paid"] / g["checkouts"]
    g["attempt_to_paid"] = np.where(g["attempts"] > 0, g["paid"] / g["attempts"], 0)
    g["arpc_usd"] = np.where(g["checkouts"] > 0, g["revenue_usd"] / g["checkouts"], 0)
    g = g[g["checkouts"] >= min_checkouts].copy()
    return g.sort_values("checkouts", ascending=False)


def save_fig(name: str, fig=None, tight=True):
    path = CHARTS / f"{name}.png"
    if fig is None:
        fig = plt.gcf()
    if tight:
        fig.tight_layout()
    fig.savefig(path, dpi=140, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def fmt_pct(v: float) -> str:
    return f"{v*100:.1f}%"


def fmt_int(v) -> str:
    return f"{int(v):,}".replace(",", ".")


def fmt_usd(v) -> str:
    return f"${v:,.0f}".replace(",", ".")


# =========================================================================
# 1. Global funnel
# =========================================================================
df["total_paid_usd"] = pd.to_numeric(df["total_paid_usd"], errors="coerce").fillna(0.0)
total = len(df)
attempts = int(df["has_payment_attempt"].sum())
paid = int(df["is_paid"].sum())
revenue = float(df["total_paid_usd"].sum())

print(f"Funnel global: {total:,} → {attempts:,} → {paid:,}")
print(f"Revenue: ${revenue:,.0f}")

# Funnel bar chart
fig, ax = plt.subplots(figsize=(9, 5))
stages = ["Checkout\n(carrinho)", "Tentou pagar", "Pagou"]
counts = [total, attempts, paid]
rates_vs_first = [c / counts[0] for c in counts]
bars = ax.barh(stages, counts, color=PALETTE_FUNNEL, edgecolor="white", linewidth=1.5)
for i, (b, c, r) in enumerate(zip(bars, counts, rates_vs_first)):
    ax.text(
        c + total * 0.01,
        b.get_y() + b.get_height() / 2,
        f"{fmt_int(c)}  ({fmt_pct(r)})",
        va="center",
        fontsize=11,
        fontweight="bold",
    )
ax.set_xlim(0, total * 1.18)
ax.set_xlabel("Eventos")
ax.set_title("Funil de vendas global — checkout → tentativa → pagamento", pad=15, fontsize=14)
ax.invert_yaxis()
save_fig("01_funnel_global")


# =========================================================================
# 2. Funil por UTM source
# =========================================================================
by_source = funnel_agg(df, "source", min_checkouts=50)

fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
top_source = by_source.head(10).copy()

# Volume
axes[0].barh(top_source["source"], top_source["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_xlabel("Eventos de checkout")
axes[0].set_title("Volume por UTM source", fontsize=12)
axes[0].invert_yaxis()
for i, v in enumerate(top_source["checkouts"]):
    axes[0].text(v + top_source["checkouts"].max() * 0.01, i, fmt_int(v), va="center", fontsize=9)

# Conversion rate
axes[1].barh(top_source["source"], top_source["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Conversão (checkout → pago) %")
axes[1].set_title("Conversão por UTM source", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(top_source["paid_rate"]):
    axes[1].text(v * 100 + 0.5, i, f"{v*100:.1f}%", va="center", fontsize=9)
save_fig("02_funnel_by_source")

# Stacked funnel by source
fig, ax = plt.subplots(figsize=(11, 5.5))
x = np.arange(len(top_source))
w = 0.27
ax.bar(x - w, top_source["checkouts"], w, label="Checkout", color=COLOR_CHECKOUT)
ax.bar(x, top_source["attempts"], w, label="Tentou", color=COLOR_ATTEMPT)
ax.bar(x + w, top_source["paid"], w, label="Pagou", color=COLOR_PAID)
ax.set_xticks(x)
ax.set_xticklabels(top_source["source"], rotation=30, ha="right")
ax.set_ylabel("Eventos")
ax.set_title("Funil por UTM source — volume absoluto", fontsize=13)
ax.legend(loc="upper right")
ax.set_yscale("log")
save_fig("02b_funnel_source_stacked")


# =========================================================================
# 3. Funil por UTM medium
# =========================================================================
by_medium = funnel_agg(df, "medium", min_checkouts=100)

fig, axes = plt.subplots(1, 2, figsize=(13, 6))
top_med = by_medium.head(12).copy()

axes[0].barh(top_med["medium"], top_med["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_xlabel("Checkouts")
axes[0].set_title("Volume por UTM medium (top 12)", fontsize=12)
axes[0].invert_yaxis()

axes[1].barh(top_med["medium"], top_med["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Conversão %")
axes[1].set_title("Conversão por UTM medium (top 12)", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(top_med["paid_rate"]):
    axes[1].text(v * 100 + 0.3, i, f"{v*100:.1f}%", va="center", fontsize=8)
save_fig("03_funnel_by_medium")

# Source × Medium top combinations
sm = funnel_agg(df, ["source", "medium"], min_checkouts=200).head(15)
sm["label"] = sm["source"] + " / " + sm["medium"]

fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(sm["label"], sm["paid_rate"] * 100, color=COLOR_PAID)
for i, (v, n) in enumerate(zip(sm["paid_rate"], sm["checkouts"])):
    ax.text(v * 100 + 0.3, i, f"{v*100:.1f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Conversão %")
ax.set_title("Top 15 combinações source × medium por conversão (min 200 checkouts)", fontsize=12)
ax.invert_yaxis()
save_fig("03b_source_medium_topconv")


# =========================================================================
# 4. Funil por UTM campaign
# =========================================================================
by_campaign = funnel_agg(df, "campaign", min_checkouts=50)
by_campaign_named = by_campaign[by_campaign["campaign"] != "UNKNOWN"].head(15)

if len(by_campaign_named) > 0:
    fig, axes = plt.subplots(1, 2, figsize=(13, 6))
    axes[0].barh(by_campaign_named["campaign"], by_campaign_named["checkouts"], color=COLOR_CHECKOUT)
    axes[0].set_title("Volume por campaign (top 15, excl. UNKNOWN)", fontsize=12)
    axes[0].set_xlabel("Checkouts")
    axes[0].invert_yaxis()

    axes[1].barh(by_campaign_named["campaign"], by_campaign_named["paid_rate"] * 100, color=COLOR_PAID)
    axes[1].set_title("Conversão por campaign", fontsize=12)
    axes[1].set_xlabel("Conversão %")
    axes[1].invert_yaxis()
    save_fig("04_funnel_by_campaign")


# =========================================================================
# 5. Por curso (top N)
# =========================================================================
by_course = funnel_agg(df, ["course_id", "course_title"], min_checkouts=50)
by_course = by_course.dropna(subset=["course_title"])
top20_course = by_course.head(20).copy()
top20_course["title_short"] = top20_course["course_title"].str.slice(0, 45)

fig, axes = plt.subplots(1, 2, figsize=(14, 7))
axes[0].barh(top20_course["title_short"], top20_course["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_title("Top 20 cursos por volume de checkout", fontsize=12)
axes[0].set_xlabel("Checkouts")
axes[0].invert_yaxis()
axes[0].tick_params(axis="y", labelsize=8)

axes[1].barh(top20_course["title_short"], top20_course["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_title("Conversão dos top 20 cursos", fontsize=12)
axes[1].set_xlabel("Conversão %")
axes[1].invert_yaxis()
axes[1].tick_params(axis="y", labelsize=8)
for i, v in enumerate(top20_course["paid_rate"]):
    axes[1].text(v * 100 + 0.3, i, f"{v*100:.1f}%", va="center", fontsize=7)
save_fig("05_course_top20")

# Scatter: volume × conversão (todos cursos com >=50 checkouts)
fig, ax = plt.subplots(figsize=(10, 6))
ax.scatter(by_course["checkouts"], by_course["paid_rate"] * 100, alpha=0.55, s=40, color=COLOR_PAID, edgecolor="white")
ax.set_xscale("log")
ax.set_xlabel("Checkouts (log)")
ax.set_ylabel("Conversão %")
ax.set_title("Volume × Conversão por curso — buscar quadrante superior-direito p/ Ads", fontsize=13)
median_conv = by_course["paid_rate"].median() * 100
ax.axhline(median_conv, color="grey", linestyle="--", linewidth=1, alpha=0.5)
ax.text(by_course["checkouts"].max() * 0.5, median_conv + 1, f"mediana {median_conv:.1f}%", color="grey", fontsize=9)
save_fig("05b_course_scatter")


# =========================================================================
# 6. Geografia
# =========================================================================
by_country = funnel_agg(df, "country_name", min_checkouts=100)
top_country = by_country.head(15).copy()

fig, axes = plt.subplots(1, 2, figsize=(14, 6))
axes[0].barh(top_country["country_name"], top_country["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_xlabel("Checkouts")
axes[0].set_title("Top 15 países por volume", fontsize=12)
axes[0].invert_yaxis()

axes[1].barh(top_country["country_name"], top_country["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Conversão %")
axes[1].set_title("Conversão por país (top 15)", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(top_country["paid_rate"]):
    axes[1].text(v * 100 + 0.3, i, f"{v*100:.1f}%", va="center", fontsize=8)
save_fig("06_country_top15")

# Continent
by_continent = funnel_agg(df, "continent", min_checkouts=10)
fig, ax = plt.subplots(figsize=(10, 5))
x = np.arange(len(by_continent))
w = 0.27
ax.bar(x - w, by_continent["checkouts"], w, label="Checkout", color=COLOR_CHECKOUT)
ax.bar(x, by_continent["attempts"], w, label="Tentou", color=COLOR_ATTEMPT)
ax.bar(x + w, by_continent["paid"], w, label="Pagou", color=COLOR_PAID)
ax.set_xticks(x)
ax.set_xticklabels(by_continent["continent"], rotation=20, ha="right")
ax.set_ylabel("Eventos")
ax.set_title("Funil por continente", fontsize=13)
ax.legend()
ax.set_yscale("log")
save_fig("07_continent_funnel")

# Conv rate por continent
fig, ax = plt.subplots(figsize=(9, 4.5))
ax.bar(by_continent["continent"], by_continent["paid_rate"] * 100, color=COLOR_PAID)
for i, v in enumerate(by_continent["paid_rate"]):
    ax.text(i, v * 100 + 0.3, f"{v*100:.1f}%", ha="center", fontsize=9)
ax.set_xticklabels(by_continent["continent"], rotation=20, ha="right")
ax.set_ylabel("Conversão %")
ax.set_title("Conversão por continente", fontsize=13)
save_fig("07b_continent_conv")

# Market tier
by_market = funnel_agg(df, "market_tier", min_checkouts=10)
by_market["bucket"] = by_market["market_tier"].apply(
    lambda x: "core" if x == "core" else ("expansion" if x == "expansion" else "exploration-" + x.replace("exploration-", ""))
)
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
axes[0].barh(by_market["market_tier"], by_market["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_xlabel("Checkouts")
axes[0].set_title("Volume por market_tier", fontsize=12)
axes[0].invert_yaxis()
axes[0].set_xscale("log")

axes[1].barh(by_market["market_tier"], by_market["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Conversão %")
axes[1].set_title("Conversão por market_tier", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(by_market["paid_rate"]):
    axes[1].text(v * 100 + 0.3, i, f"{v*100:.1f}%", va="center", fontsize=8)
save_fig("08_market_tier")

# Income tier
by_income = funnel_agg(df, "income_tier", min_checkouts=10)
income_order = ["high", "upper_middle", "lower_middle", "low", "unknown"]
by_income = by_income.set_index("income_tier").reindex(income_order).dropna().reset_index()
fig, axes = plt.subplots(1, 2, figsize=(13, 5))
axes[0].bar(by_income["income_tier"], by_income["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_ylabel("Checkouts")
axes[0].set_title("Volume por income tier (World Bank)", fontsize=12)
for i, v in enumerate(by_income["checkouts"]):
    axes[0].text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=8)

axes[1].bar(by_income["income_tier"], by_income["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_ylabel("Conversão %")
axes[1].set_title("Conversão por income tier", fontsize=12)
for i, v in enumerate(by_income["paid_rate"]):
    axes[1].text(i, v * 100, f"{v*100:.1f}%", ha="center", va="bottom", fontsize=8)
save_fig("09_income_tier")

# Language family
by_lang = funnel_agg(df, "language_family", min_checkouts=50)
top_lang = by_lang.head(10).copy()
fig, axes = plt.subplots(1, 2, figsize=(13, 5.5))
axes[0].barh(top_lang["language_family"], top_lang["checkouts"], color=COLOR_CHECKOUT)
axes[0].set_xlabel("Checkouts")
axes[0].set_title("Volume por language family", fontsize=12)
axes[0].invert_yaxis()
axes[0].set_xscale("log")

axes[1].barh(top_lang["language_family"], top_lang["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Conversão %")
axes[1].set_title("Conversão por language family", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(top_lang["paid_rate"]):
    axes[1].text(v * 100 + 0.3, i, f"{v*100:.1f}%", va="center", fontsize=8)
save_fig("10_language_family")


# =========================================================================
# 7. Provider de pagamento
# =========================================================================
# Por last_provider (último provider tentado)
df_with_pay = df[df["last_provider"].notna()].copy()
by_provider = (
    df_with_pay.groupby("last_provider")
    .agg(
        attempts=("checkout_id", "count"),
        paid=("is_paid", "sum"),
        revenue_usd=("total_paid_usd", "sum"),
    )
    .reset_index()
)
by_provider["paid_rate"] = by_provider["paid"] / by_provider["attempts"]
by_provider = by_provider.sort_values("attempts", ascending=False)

fig, axes = plt.subplots(1, 2, figsize=(13, 5))
axes[0].barh(by_provider["last_provider"], by_provider["attempts"], color=COLOR_ATTEMPT)
axes[0].set_xlabel("Tentativas")
axes[0].set_title("Volume de tentativas por provider", fontsize=12)
axes[0].invert_yaxis()

axes[1].barh(by_provider["last_provider"], by_provider["paid_rate"] * 100, color=COLOR_PAID)
axes[1].set_xlabel("Taxa de sucesso %")
axes[1].set_title("Conversão (tentou → pagou) por provider", fontsize=12)
axes[1].invert_yaxis()
for i, v in enumerate(by_provider["paid_rate"]):
    axes[1].text(v * 100 + 0.5, i, f"{v*100:.1f}%", va="center", fontsize=9)
save_fig("11_provider")

# Método de pagamento
by_method = (
    df_with_pay.groupby(["last_provider", "last_method"])
    .agg(attempts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
by_method["paid_rate"] = by_method["paid"] / by_method["attempts"]
by_method = by_method[by_method["attempts"] >= 100].sort_values("attempts", ascending=False)
by_method["label"] = by_method["last_provider"] + " · " + by_method["last_method"]

top_method = by_method.head(20).copy()
fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(top_method["label"], top_method["paid_rate"] * 100, color=COLOR_PAID)
for i, (v, n) in enumerate(zip(top_method["paid_rate"], top_method["attempts"])):
    ax.text(v * 100 + 0.5, i, f"{v*100:.1f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Taxa de sucesso (tentou → pagou) %")
ax.set_title("Top 20 combinações provider × payment method (min 100 tentativas)", fontsize=12)
ax.invert_yaxis()
save_fig("12_provider_method")


# =========================================================================
# 8. Cross-tabs (heatmaps)
# =========================================================================
# UTM source × continent — conversion
pvt_sc = (
    df.groupby(["source", "continent"])
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
pvt_sc["paid_rate"] = pvt_sc["paid"] / pvt_sc["checkouts"]
# só com volume mínimo
pvt_sc_filt = pvt_sc[pvt_sc["checkouts"] >= 50]
heat = pvt_sc_filt.pivot(index="source", columns="continent", values="paid_rate") * 100

fig, ax = plt.subplots(figsize=(11, 5))
sns.heatmap(heat, annot=True, fmt=".1f", cmap="RdYlGn", center=np.nanmean(heat.values.astype(float)),
            cbar_kws={"label": "Conversão %"}, ax=ax, linewidths=0.5)
ax.set_title("Conversão (%) por UTM source × continente (min 50 checkouts/célula)", fontsize=12)
save_fig("13_cross_source_continent")

# UTM medium × market_tier
pvt_mm = (
    df.groupby(["medium", "market_tier"])
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
pvt_mm["paid_rate"] = pvt_mm["paid"] / pvt_mm["checkouts"]
pvt_mm_filt = pvt_mm[pvt_mm["checkouts"] >= 100]
heat2 = pvt_mm_filt.pivot(index="medium", columns="market_tier", values="paid_rate") * 100
if heat2.shape[0] > 1:
    fig, ax = plt.subplots(figsize=(10, max(4, heat2.shape[0] * 0.35)))
    sns.heatmap(heat2, annot=True, fmt=".1f", cmap="RdYlGn",
                center=np.nanmean(heat2.values), cbar_kws={"label": "Conversão %"}, ax=ax, linewidths=0.5)
    ax.set_title("Conversão (%) por UTM medium × market_tier (min 100 checkouts/célula)", fontsize=11)
    save_fig("14_cross_medium_market")

# Top 10 países × Top 5 source
top10_countries = by_country.head(10)["country_name"].tolist()
top5_sources = by_source.head(5)["source"].tolist()
sub = df[df["country_name"].isin(top10_countries) & df["source"].isin(top5_sources)]
pvt_cs = (
    sub.groupby(["country_name", "source"])
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
pvt_cs["paid_rate"] = pvt_cs["paid"] / pvt_cs["checkouts"]
heat3 = pvt_cs.pivot(index="country_name", columns="source", values="paid_rate") * 100
heat3 = heat3.reindex(top10_countries)
fig, ax = plt.subplots(figsize=(10, 5.5))
sns.heatmap(heat3, annot=True, fmt=".1f", cmap="RdYlGn",
            center=np.nanmean(heat3.values), cbar_kws={"label": "Conversão %"}, ax=ax, linewidths=0.5)
ax.set_title("Conversão (%) — top 10 países × top 5 sources", fontsize=12)
save_fig("15_cross_country_source")


# =========================================================================
# 9. Coupon
# =========================================================================
by_coupon = (
    df.groupby("has_coupon")
    .agg(
        checkouts=("checkout_id", "count"),
        attempts=("has_payment_attempt", "sum"),
        paid=("is_paid", "sum"),
        revenue_usd=("total_paid_usd", "sum"),
    )
    .reset_index()
)
by_coupon["paid_rate"] = by_coupon["paid"] / by_coupon["checkouts"]
by_coupon["label"] = by_coupon["has_coupon"].map({True: "Com cupom", False: "Sem cupom"})

fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
axes[0].bar(by_coupon["label"], by_coupon["checkouts"], color=COLOR_CHECKOUT)
for i, v in enumerate(by_coupon["checkouts"]):
    axes[0].text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=10)
axes[0].set_title("Volume com vs sem cupom", fontsize=12)
axes[0].set_ylabel("Checkouts")

axes[1].bar(by_coupon["label"], by_coupon["paid_rate"] * 100, color=COLOR_PAID)
for i, v in enumerate(by_coupon["paid_rate"]):
    axes[1].text(i, v * 100, f"{v*100:.1f}%", ha="center", va="bottom", fontsize=10)
axes[1].set_title("Conversão com vs sem cupom", fontsize=12)
axes[1].set_ylabel("Conversão %")
save_fig("16_coupon")


# =========================================================================
# 10. Time series
# =========================================================================
ts = (
    df.groupby("event_date")
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
ts["paid_rate"] = ts["paid"] / ts["checkouts"]
ts["paid_rate_7d"] = ts["paid_rate"].rolling(7, min_periods=1).mean()

fig, ax1 = plt.subplots(figsize=(13, 5))
ax1.fill_between(ts["event_date"], ts["checkouts"], alpha=0.3, color=COLOR_CHECKOUT, label="Checkouts/dia")
ax1.set_ylabel("Checkouts/dia", color=COLOR_CHECKOUT)
ax1.tick_params(axis="y", labelcolor=COLOR_CHECKOUT)
ax2 = ax1.twinx()
ax2.plot(ts["event_date"], ts["paid_rate_7d"] * 100, color=COLOR_PAID, linewidth=2, label="Conversão (7d média)")
ax2.set_ylabel("Conversão % (média 7 dias)", color=COLOR_PAID)
ax2.tick_params(axis="y", labelcolor=COLOR_PAID)
fig.suptitle("Volume de checkouts e conversão ao longo do tempo", fontsize=13)
save_fig("17_timeseries")


# =========================================================================
# 11. Oportunidades — quadrantes
# =========================================================================
# Curso × país: volume vs conversão, identificar grupos
combos = (
    df.groupby(["course_title", "country_name", "market_tier"])
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
combos = combos[combos["checkouts"] >= 30].copy()
combos["paid_rate"] = combos["paid"] / combos["checkouts"]
median_conv_combos = combos["paid_rate"].median() * 100
median_vol = combos["checkouts"].median()

# alta conv, baixo volume (ESCALAR)
opp_scale = combos[
    (combos["paid_rate"] * 100 >= median_conv_combos * 1.5)
    & (combos["checkouts"] < median_vol * 2)
].sort_values("paid_rate", ascending=False).head(20)

# alta inten, baixa conv (CORRIGIR)
opp_fix = combos[
    (combos["paid_rate"] * 100 <= median_conv_combos * 0.5)
    & (combos["checkouts"] >= median_vol * 2)
].sort_values("checkouts", ascending=False).head(20)

# scatter visual
fig, ax = plt.subplots(figsize=(11, 7))
colors_map = combos["market_tier"].map({
    "core": "#1f77b4", "expansion": "#ff7f0e",
}).fillna("#7f7f7f")
ax.scatter(combos["checkouts"], combos["paid_rate"] * 100, alpha=0.4, s=30, c=colors_map, edgecolor="white")
ax.set_xscale("log")
ax.axhline(median_conv_combos, color="grey", linestyle="--", linewidth=1, alpha=0.6)
ax.axvline(median_vol, color="grey", linestyle="--", linewidth=1, alpha=0.6)
ax.set_xlabel("Checkouts (log) — volume da combinação curso × país")
ax.set_ylabel("Conversão %")
ax.set_title(
    "Mapa de oportunidades: curso × país (min 30 checkouts)\n"
    f"linhas tracejadas = medianas ({median_vol:.0f} checkouts, {median_conv_combos:.1f}%)",
    fontsize=12,
)
ax.text(median_vol * 1.5, median_conv_combos * 1.5 + 5, "ESCALAR\n(alto conv, baixo vol)\n→ investir Ads", fontsize=10, color="#0a7d23", fontweight="bold")
ax.text(median_vol * 50, median_conv_combos * 0.3, "CORRIGIR\n(alto vol, baixo conv)\n→ revisar funil", fontsize=10, color="#c62828", fontweight="bold")
# legenda manual
from matplotlib.patches import Patch
ax.legend(handles=[
    Patch(color="#1f77b4", label="core"),
    Patch(color="#ff7f0e", label="expansion"),
    Patch(color="#7f7f7f", label="exploration"),
], loc="upper right")
save_fig("18_opportunity_scatter")


# =========================================================================
# 12. UTM Ads opportunity — média conv por source/medium na faixa "core"
# =========================================================================
# Pra cada source/medium, ver conv por market_tier
sm_mt = (
    df.groupby(["source", "medium", "market_tier"])
    .agg(checkouts=("checkout_id", "count"), paid=("is_paid", "sum"))
    .reset_index()
)
sm_mt["paid_rate"] = sm_mt["paid"] / sm_mt["checkouts"]
sm_mt_high = sm_mt[(sm_mt["checkouts"] >= 200) & (sm_mt["paid_rate"] >= 0.25)].sort_values("paid_rate", ascending=False).head(20)

fig, ax = plt.subplots(figsize=(11, 7))
sm_mt_high["label"] = sm_mt_high["source"] + " · " + sm_mt_high["medium"] + " (" + sm_mt_high["market_tier"] + ")"
ax.barh(sm_mt_high["label"], sm_mt_high["paid_rate"] * 100, color=COLOR_PAID)
for i, (v, n) in enumerate(zip(sm_mt_high["paid_rate"], sm_mt_high["checkouts"])):
    ax.text(v * 100 + 0.3, i, f"{v*100:.1f}%  (n={fmt_int(n)})", va="center", fontsize=8)
ax.set_xlabel("Conversão %")
ax.set_title("Top 20 nichos (source/medium × tier) com conversão ≥25% e volume ≥200 — escalar Ads", fontsize=11)
ax.invert_yaxis()
save_fig("19_ads_targets")


# =========================================================================
# 13. Funnel completo: amostra de combos source × medium
# =========================================================================
# Loss-to-go entre estágios pra top 8 source/medium
top_sm = funnel_agg(df, ["source", "medium"], min_checkouts=500).head(8)
fig, ax = plt.subplots(figsize=(11, 6))
y = np.arange(len(top_sm))
ax.barh(y, top_sm["checkouts"], height=0.7, color=COLOR_CHECKOUT, alpha=0.4, label="Checkout")
ax.barh(y, top_sm["attempts"], height=0.7, color=COLOR_ATTEMPT, alpha=0.65, label="Tentou")
ax.barh(y, top_sm["paid"], height=0.7, color=COLOR_PAID, alpha=0.9, label="Pagou")
ax.set_yticks(y)
ax.set_yticklabels(top_sm["source"] + " / " + top_sm["medium"], fontsize=9)
ax.invert_yaxis()
ax.set_xlabel("Eventos")
ax.legend()
ax.set_title("Funil sobreposto — top 8 combinações source × medium (min 500 checkouts)", fontsize=12)
save_fig("20_funnel_top_combos")


print("✓ Todos os charts gerados em:", CHARTS)
print(f"  Total de PNGs: {len(list(CHARTS.glob('*.png')))}")

# =========================================================================
# Persistir aggregados pra reuso no PDF
# =========================================================================
import pickle
agg_cache = {
    "df": df,
    "by_source": by_source,
    "by_medium": by_medium,
    "by_campaign": by_campaign,
    "by_course": by_course,
    "by_country": by_country,
    "by_continent": by_continent,
    "by_market": by_market,
    "by_income": by_income,
    "by_lang": by_lang,
    "by_provider": by_provider,
    "by_method": by_method,
    "by_coupon": by_coupon,
    "ts": ts,
    "combos": combos,
    "opp_scale": opp_scale,
    "opp_fix": opp_fix,
    "sm_mt_high": sm_mt_high,
    "totals": {
        "checkouts": total,
        "attempts": attempts,
        "paid": paid,
        "revenue_usd": revenue,
        "median_conv_combos": median_conv_combos,
        "median_vol": median_vol,
    },
}
with open(BASE / "_agg_cache.pkl", "wb") as f:
    pickle.dump(agg_cache, f)
print("agg cache salvo.")
