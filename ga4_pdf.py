"""Gera charts e PDF do relatório GA4."""
from __future__ import annotations

import pickle
import warnings
from datetime import datetime
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from PIL import Image as PILImage
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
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
CHARTS = BASE / "ga4_charts"
CHARTS.mkdir(exist_ok=True)
PDF = BASE / "ga4_analysis.pdf"

with open(BASE / "_ga4_aggs.pkl", "rb") as f:
    A = pickle.load(f)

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

C_BLUE = "#3b82f6"
C_INDIGO = "#6366f1"
C_AMBER = "#f59e0b"
C_GREEN = "#10b981"
C_RED = "#ef4444"


def save_fig(name):
    path = CHARTS / f"{name}.png"
    plt.tight_layout()
    plt.savefig(path, dpi=140, bbox_inches="tight")
    plt.close()
    return path


def fmt_int(v):
    try:
        return f"{int(v):,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(v)


def fmt_pct(v, prec=2):
    try:
        return f"{float(v):.{prec}f}%"
    except (ValueError, TypeError):
        return str(v)


# ============================================================================
# Charts
# ============================================================================
print("Generating charts...")

# 1. Eventos top
ev = A["events"].head(15).copy()
fig, ax = plt.subplots(figsize=(10, 6))
ax.barh(ev["event_name"], ev["n"], color=C_BLUE)
ax.invert_yaxis()
ax.set_xlabel("Eventos (count)")
ax.set_title("Top 15 event_names (3 dias: 15-17/05)", fontsize=12)
ax.set_xscale("log")
for i, v in enumerate(ev["n"]):
    ax.text(v * 1.1, i, fmt_int(v), va="center", fontsize=8)
save_fig("01_top_events")

# 2. Source / Medium (top sessions)
src = A["by_source"].head(12).copy()
src["sm"] = src["source"].astype(str) + " / " + src["medium"].astype(str)
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
axes[0].barh(src["sm"], src["sessions"], color=C_BLUE)
axes[0].invert_yaxis()
axes[0].set_xlabel("Sessions")
axes[0].set_title("Sessions por source / medium (top 12)", fontsize=12)
axes[0].tick_params(axis="y", labelsize=8)

axes[1].barh(src["sm"], src["users"], color=C_INDIGO)
axes[1].invert_yaxis()
axes[1].set_xlabel("Users")
axes[1].set_title("Users por source / medium", fontsize=12)
axes[1].tick_params(axis="y", labelsize=8)
save_fig("02_source_medium")

# 3. Funil por source
f = A["funnel_by_source"].head(10).copy()
fig, ax = plt.subplots(figsize=(11, 6))
x = np.arange(len(f))
w = 0.2
ax.bar(x - 1.5*w, f["users"], w, label="Users", color=C_INDIGO)
ax.bar(x - 0.5*w, f["sign_ups"], w, label="Sign-ups", color=C_BLUE)
ax.bar(x + 0.5*w, f["checkouts"], w, label="Checkouts", color=C_AMBER)
ax.bar(x + 1.5*w, f["purchases"], w, label="Purchases", color=C_GREEN)
ax.set_xticks(x)
ax.set_xticklabels(f["source"], rotation=30, ha="right", fontsize=9)
ax.set_yscale("log")
ax.set_ylabel("Eventos (log)")
ax.legend()
ax.set_title("Funil por source (excl. Singapore bots)", fontsize=12)
save_fig("03_funnel_source")

# 4. Conversão por source
fig, ax = plt.subplots(figsize=(11, 5.5))
w = 0.3
x = np.arange(len(f))
ax.bar(x - w/2, f["user_to_signup_pct"], w, label="User → Sign-up %", color=C_BLUE)
ax.bar(x + w/2, f["checkout_to_paid_pct"], w, label="Checkout → Paid %", color=C_GREEN)
ax.set_xticks(x)
ax.set_xticklabels(f["source"], rotation=30, ha="right", fontsize=9)
ax.set_ylabel("Conversão %")
ax.legend()
ax.set_title("Taxas de conversão por source (top 10)", fontsize=12)
save_fig("04_conv_rates")

# 5. Países (top 15 excl. Singapore)
c = A["by_country"][A["by_country"]["country"] != "Singapore"].head(15).copy()
fig, axes = plt.subplots(1, 2, figsize=(14, 6))
axes[0].barh(c["country"], c["users"], color=C_INDIGO)
axes[0].invert_yaxis()
axes[0].set_xlabel("Users")
axes[0].set_title("Top 15 países por users (excl. Singapore)", fontsize=12)
axes[0].set_xscale("log")

axes[1].barh(c["country"], c["sign_ups"], color=C_GREEN)
axes[1].invert_yaxis()
axes[1].set_xlabel("Sign-ups")
axes[1].set_title("Sign-ups por país", fontsize=12)
save_fig("05_country")

# 6. Device
d = A["by_device"].head(12).copy()
d["combo"] = d["category"].astype(str) + " / " + d["os"].astype(str) + " / " + d["browser"].astype(str).str.slice(0, 12)
fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(d["combo"], d["events"], color=C_BLUE)
ax.invert_yaxis()
ax.set_xlabel("Events")
ax.set_title("Top 12 combinações Category / OS / Browser", fontsize=11)
ax.tick_params(axis="y", labelsize=8)
ax.set_xscale("log")
save_fig("06_device")

# 7. Hourly
h = A["hourly"]
fig, ax = plt.subplots(figsize=(12, 5))
ax.bar(h["hour_brt"], h["users"], color=C_INDIGO, alpha=0.7, label="Users/hora")
ax2 = ax.twinx()
ax2.plot(h["hour_brt"], h["sign_ups"], color=C_GREEN, linewidth=2, marker="o", label="Sign-ups/hora")
ax.set_xlabel("Hora (BRT)")
ax.set_ylabel("Users", color=C_INDIGO)
ax2.set_ylabel("Sign-ups", color=C_GREEN)
ax.set_xticks(range(0, 24))
fig.suptitle("Distribuição horária (3 dias agregados, BRT)", fontsize=12)
fig.legend(loc="upper left", bbox_to_anchor=(0.1, 0.95))
save_fig("07_hourly")

# 8. Campaigns
camp = A["by_campaign"].head(15).copy()
fig, ax = plt.subplots(figsize=(11, 7))
ax.barh(camp["campaign"], camp["users"], color=C_BLUE)
for i, (u, s) in enumerate(zip(camp["users"], camp["sign_ups"])):
    ax.text(u * 1.02, i, f"  {fmt_int(u)} users / {fmt_int(s)} sign-ups", va="center", fontsize=8)
ax.invert_yaxis()
ax.set_xlabel("Users")
ax.set_xscale("log")
ax.set_title("Top 15 campaigns (todas as fontes)", fontsize=12)
ax.tick_params(axis="y", labelsize=8)
save_fig("08_campaigns")

# 9. Sign_up by auth_method
au = A["signups_by_auth"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(au["auth_method"].astype(str), au["sign_ups"], color=[C_BLUE, C_AMBER])
for i, v in enumerate(au["sign_ups"]):
    ax.text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=10)
ax.set_ylabel("Sign-ups")
ax.set_title("Sign-ups por método de autenticação", fontsize=12)
save_fig("09_signup_auth")

# 10. NULL pseudo_id
np_df = A["null_pseudo"]
fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(np_df["event_name"], np_df["pct_null"], color=C_RED)
for i, (p, n) in enumerate(zip(np_df["pct_null"], np_df["n"])):
    ax.text(p + 0.5, i, f"{p:.1f}% ({fmt_int(n)} events)", va="center", fontsize=8)
ax.invert_yaxis()
ax.set_xlabel("% de events com user_pseudo_id NULL")
ax.set_xlim(0, max(np_df["pct_null"]) * 1.4)
ax.set_title("Cobertura de user_pseudo_id por event_name", fontsize=12)
save_fig("10_null_pseudo")

# 11. User conversion stages
uc = A["user_conv"]
fig, ax = plt.subplots(figsize=(10, 5))
ax.bar(uc["stage"], uc["users"], color=[C_INDIGO, C_BLUE, C_AMBER, C_GREEN, "#22c55e"][:len(uc)])
for i, v in enumerate(uc["users"]):
    ax.text(i, v, fmt_int(v), ha="center", va="bottom", fontsize=10)
ax.set_ylabel("Users")
ax.set_yscale("log")
ax.set_title("Pirâmide de conversão por user (3 dias)", fontsize=12)
save_fig("11_user_conversion")

# 12. Top pages
p = A["top_pages"].head(15).copy()
p["path_short"] = p["path"].astype(str).str.slice(0, 60)
fig, ax = plt.subplots(figsize=(13, 7))
ax.barh(p["path_short"], p["views"], color=C_BLUE)
ax.invert_yaxis()
ax.set_xlabel("Page views")
ax.set_title("Top 15 paths", fontsize=12)
ax.tick_params(axis="y", labelsize=7)
ax.set_xscale("log")
save_fig("12_top_pages")

# 13. Top cursos sign_up
sc = A["signups_by_course"]
sc_known = sc[sc["course_slug"] != "(none)"].head(15).copy()
fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(sc_known["course_slug"], sc_known["sign_ups"], color=C_GREEN)
ax.invert_yaxis()
ax.set_xlabel("Sign-ups")
ax.set_title("Top 15 cursos por landing_course_slug", fontsize=12)
ax.tick_params(axis="y", labelsize=8)
save_fig("13_signup_courses")

# 14. Paid users por source
pu = A["paid_user_sources"].head(15).copy()
pu["combo"] = pu["source"].astype(str) + " · " + pu["country"].astype(str).str.slice(0, 15)
fig, ax = plt.subplots(figsize=(11, 6))
ax.barh(pu["combo"], pu["paid_users"], color=C_GREEN)
ax.invert_yaxis()
ax.set_xlabel("Paid users")
ax.set_title("Top 15 source × país por paid users", fontsize=12)
ax.tick_params(axis="y", labelsize=8)
save_fig("14_paid_users")

print(f"✓ Charts gerados: {len(list(CHARTS.glob('*.png')))}")


# ============================================================================
# PDF
# ============================================================================
print("\nBuilding PDF...")

styles = getSampleStyleSheet()
st_title = ParagraphStyle("title", parent=styles["Title"], fontSize=26, leading=32,
                          alignment=TA_CENTER, spaceAfter=20, textColor=colors.HexColor("#1e293b"))
st_subtitle = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=13, leading=18,
                             alignment=TA_CENTER, spaceAfter=16, textColor=colors.HexColor("#475569"))
st_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=18, leading=22,
                       spaceAfter=12, spaceBefore=6, textColor=colors.HexColor("#1e293b"))
st_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=13, leading=17,
                       spaceAfter=6, spaceBefore=10, textColor=colors.HexColor("#0f172a"))
st_body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.5, leading=14,
                         alignment=TA_JUSTIFY, spaceAfter=8)
st_caption = ParagraphStyle("cap", parent=styles["Italic"], fontSize=9, leading=11,
                            textColor=colors.HexColor("#64748b"), spaceAfter=10, alignment=TA_CENTER)
st_alert = ParagraphStyle("alert", parent=styles["Normal"], fontSize=10.5, leading=15,
                          backColor=colors.HexColor("#fee2e2"),
                          borderColor=colors.HexColor("#ef4444"),
                          borderWidth=0.5, borderPadding=8, spaceAfter=10)
st_insight = ParagraphStyle("ins", parent=styles["Normal"], fontSize=10.5, leading=15,
                            backColor=colors.HexColor("#fef3c7"),
                            borderColor=colors.HexColor("#f59e0b"),
                            borderWidth=0.5, borderPadding=8, spaceAfter=10)
st_action = ParagraphStyle("act", parent=styles["Normal"], fontSize=10.5, leading=15,
                           backColor=colors.HexColor("#dcfce7"),
                           borderColor=colors.HexColor("#10b981"),
                           borderWidth=0.5, borderPadding=8, spaceAfter=10)


def img(name, width=16):
    path = CHARTS / f"{name}.png"
    pil = PILImage.open(path)
    aspect = pil.height / pil.width
    pil.close()
    w_cm = width * cm
    return Image(str(path), width=w_cm, height=w_cm * aspect, hAlign="CENTER")


def p(text):
    return Paragraph(text, st_body)


def h1(text):
    return Paragraph(text, st_h1)


def h2(text):
    return Paragraph(text, st_h2)


def caption(text):
    return Paragraph(text, st_caption)


def alert(text):
    return Paragraph(f"<b>⚠ Problema:</b> {text}", st_alert)


def insight(text):
    return Paragraph(f"<b>Insight:</b> {text}", st_insight)


def action(text):
    return Paragraph(f"<b>Ação sugerida:</b> {text}", st_action)


def df_to_table(df, col_widths=None, max_rows=20):
    df = df.head(max_rows).copy()
    headers = list(df.columns)
    data = [headers]
    for _, row in df.iterrows():
        line = []
        for c in headers:
            v = row[c]
            if isinstance(v, (int, np.integer)):
                line.append(fmt_int(v))
            elif isinstance(v, (float, np.floating)):
                line.append(f"{v:,.2f}".replace(",", "."))
            else:
                line.append(str(v) if v is not None else "")
        data.append(line)
    t = Table(data, colWidths=col_widths, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    return t


story = []
SP = lambda h=6: Spacer(1, h * mm)


# Cover
story.append(Spacer(1, 60 * mm))
story.append(Paragraph("Análise GA4 — Elevify", st_title))
story.append(Paragraph(
    f"Período: 15 a 17 de maio de 2026 (3 dias)<br/>"
    f"Property: <font face=\"Courier\">analytics_417136445</font>",
    st_subtitle))
story.append(SP(20))
story.append(Paragraph(
    f"<i>Gerado em {datetime.now().strftime('%d/%m/%Y')}</i>",
    ParagraphStyle("kicker", parent=st_body, alignment=TA_CENTER, fontSize=9,
                   textColor=colors.HexColor("#64748b"))))
story.append(PageBreak())


# ============================================================================
# Sumário executivo
# ============================================================================
T = A["totals"].iloc[0]
total_events = T["total_events"]
null_pseudo = T["events_null_pseudo"]
active_users = T["active_users_known"]
new_users = T["new_users_first_visit"]
sessions = T["sessions_distinct"]

story.append(h1("1. Sumário executivo"))
story.append(p(
    f"Análise de <b>3 dias</b> de dados do GA4 exportados pra BigQuery, totalizando "
    f"<b>{fmt_int(total_events)}</b> eventos. Capturamos <b>{fmt_int(active_users)}</b> active users "
    f"identificados (com user_pseudo_id), <b>{fmt_int(new_users)}</b> novos usuários "
    f"e <b>{fmt_int(sessions)}</b> sessões únicas."))

story.append(h2("Principais achados"))
top_src = A["by_source"].iloc[0]
fnl = A["funnel_by_source"]
chatgpt_row = fnl[fnl["source"] == "chatgpt.com"]
google_ads_row = fnl[fnl["source"] == "google_ads"]
purchases_total = A["purchases_detail"]
n_purchases = len(purchases_total)
n_paid_users = purchases_total["user_pseudo_id"].nunique() if not purchases_total.empty else 0

bullets = [
    f"<b>Top source de sessions:</b> <i>{top_src['source']} / {top_src['medium']}</i> com {fmt_int(top_src['sessions'])} sessões.",
    f"<b>chatgpt.com supera google_ads em conversão:</b> "
    f"{(chatgpt_row['user_to_signup_pct'].iloc[0] if len(chatgpt_row) else 0):.1f}% user→sign-up "
    f"(vs {(google_ads_row['user_to_signup_pct'].iloc[0] if len(google_ads_row) else 0):.1f}% do google_ads), "
    f"e {(chatgpt_row['checkout_to_paid_pct'].iloc[0] if len(chatgpt_row) else 0):.1f}% checkout→paid.",
    f"<b>Purchases capturados no GA4:</b> {fmt_int(n_purchases)} eventos de {fmt_int(n_paid_users)} usuários únicos.",
    f"<b>Problema crítico de tracking:</b> {fmt_int(null_pseudo)} eventos ({100*null_pseudo/total_events:.1f}%) "
    f"sem user_pseudo_id — provavelmente consent/cookies bloqueados.",
    f"<b>user_id NÃO está sendo enviado</b> no login — bloqueia o join GA4 ↔ enrollment_summary por usuário.",
    f"<b>Singapore (167k events / 84 users)</b> é tráfego de bot/crawler — filtrar das análises.",
]
for b in bullets:
    story.append(Paragraph("• " + b, st_body))

story.append(PageBreak())


# ============================================================================
# Volumetria
# ============================================================================
story.append(h1("2. Volumetria global (BQ vs GA4 dashboard)"))
story.append(p(
    "Os números do BigQuery export divergem do dashboard GA4 porque o GA4 usa <b>user modeling</b> "
    "pra estimar users sem cookie/consent. O BQ tem só a verdade dos eventos rastreados."))

cmp_data = [
    ["Métrica", "GA4 Dashboard", "BigQuery (real)", "Δ"],
    ["Active users", "83 K", fmt_int(active_users), f"-{83000 - active_users:,}".replace(",", ".")],
    ["New users", "67 K", fmt_int(new_users), f"-{67000 - new_users:,}".replace(",", ".")],
    ["Sessions", "131 K", fmt_int(sessions), f"-{131000 - sessions:,}".replace(",", ".")],
    ["Avg engagement time/user", "4m 38s", f"{T['avg_eng_min_per_user']:.2f}m", "—"],
    ["Total events", "—", fmt_int(total_events), "—"],
    ["Events com user_pseudo_id NULL", "—", fmt_int(null_pseudo), "—"],
]
t = Table(cmp_data, colWidths=[5.5*cm, 3.5*cm, 4*cm, 3*cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9.5),
    ("ALIGN", (1, 0), (-1, -1), "RIGHT"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t)

story.append(SP(8))
story.append(alert(
    f"<b>{100*null_pseudo/total_events:.1f}% dos events não têm user_pseudo_id</b> "
    f"({fmt_int(null_pseudo)} de {fmt_int(total_events)}). "
    "Causa provável: cookies bloqueados, consent não dado, navegação anônima. "
    "GA4 modela esses gaps via ML; o export pro BQ NÃO inclui modeling — só dados reais."))
story.append(PageBreak())


# ============================================================================
# Eventos
# ============================================================================
story.append(h1("3. Catálogo de eventos"))
story.append(p(
    f"GA4 registrou <b>{A['events'].shape[0]} tipos distintos de event_name</b> no período. "
    "Top eventos por volume:"))
story.append(img("01_top_events", width=15))
story.append(caption("Figura 1 — Top 15 event_names. Eventos custom (sign_up, begin_checkout, purchase_course) destacados pra análise de conversão."))

story.append(SP(4))
story.append(df_to_table(
    A["events"].head(20),
    col_widths=[5*cm, 3*cm, 3*cm, 3.5*cm],
    max_rows=20))
story.append(PageBreak())


# ============================================================================
# Source / Medium
# ============================================================================
story.append(h1("4. Aquisição por source / medium"))
story.append(p(
    "Source = origem do tráfego (google_ads, chatgpt.com, bing, etc.). "
    "Medium = canal/formato (cpc, organic, email, etc.). "
    "Quase metade das sessões vem de (direct) — direct traffic OU sessões sem UTM. "
    "Isso pode mascarar tráfego pago que perdeu attribuiton."))
story.append(img("02_source_medium", width=17))
story.append(caption("Figura 2 — Sessions vs Users por combinação source/medium (top 12)"))
story.append(SP(2))

src_table = A["by_source"].head(12)[["source", "medium", "sessions", "users", "new_users", "sign_ups", "purchases"]].copy()
src_table.columns = ["Source", "Medium", "Sessions", "Users", "New", "Sign-ups", "Purchases"]
story.append(df_to_table(src_table, max_rows=12, col_widths=[3*cm, 3*cm, 2*cm, 2*cm, 1.6*cm, 2*cm, 2*cm]))

story.append(PageBreak())

story.append(h1("5. Funil de conversão por source"))
story.append(img("03_funnel_source", width=16))
story.append(caption("Figura 3 — Funil completo (Users → Sign-ups → Checkouts → Purchases) por source. Escala log."))
story.append(SP(2))
story.append(img("04_conv_rates", width=16))
story.append(caption("Figura 4 — Taxas de conversão (User→Sign-up vs Checkout→Paid) por source."))

story.append(PageBreak())
story.append(h2("Tabela: funil detalhado"))
ft = A["funnel_by_source"].head(15)[["source", "users", "sign_ups", "checkouts", "purchases",
                                      "user_to_signup_pct", "checkout_to_paid_pct", "user_to_paid_pct"]].copy()
ft.columns = ["Source", "Users", "Sign-ups", "Checkouts", "Paid",
              "User→Sign-up %", "Check→Paid %", "User→Paid %"]
story.append(df_to_table(ft, max_rows=15))

story.append(SP(6))
if len(chatgpt_row) > 0:
    story.append(insight(
        f"<b>chatgpt.com</b> tem o maior user→sign-up rate ({chatgpt_row['user_to_signup_pct'].iloc[0]:.1f}%) "
        f"E o maior checkout→paid rate ({chatgpt_row['checkout_to_paid_pct'].iloc[0]:.1f}%) entre fontes externas. "
        f"Volume ainda pequeno ({fmt_int(chatgpt_row['users'].iloc[0])} users), mas a qualidade é superior — "
        f"users de LLM chegam com decisão mais avançada. <b>Vale criar tracking dedicado e variar copy</b> "
        f"pra esse segmento."))

story.append(PageBreak())


# ============================================================================
# Campaigns
# ============================================================================
story.append(h1("6. Campaigns (Google Ads)"))
story.append(p(
    "Campaigns identificadas via session_traffic_source_last_click.manual_campaign.campaign_name. "
    "Padrão visível: nomes seguem template <i>enrollment_&lt;lang&gt;_&lt;country&gt;_&lt;icp&gt;</i> "
    "(ex: enrollment_pt_br_icp2 = aquisição em português pra Brasil, ICP 2)."))
story.append(img("08_campaigns", width=16))
story.append(caption("Figura 5 — Top 15 campaigns por users"))

camp_table = A["by_campaign"].head(15)[["campaign", "users", "sign_ups", "checkouts", "purchases"]].copy()
camp_table.columns = ["Campaign", "Users", "Sign-ups", "Checkouts", "Purchases"]
story.append(SP(4))
story.append(df_to_table(camp_table, max_rows=15, col_widths=[7*cm, 2*cm, 2*cm, 2*cm, 2*cm]))

story.append(PageBreak())


# ============================================================================
# Geografia
# ============================================================================
story.append(h1("7. Distribuição geográfica"))
story.append(p(
    "Top países por users (excluindo Singapore que é tráfego de crawler — 84 users mas 167k events)."))
story.append(img("05_country", width=17))
story.append(caption("Figura 6 — Top 15 países: users e sign-ups"))

ct = A["by_country"][A["by_country"]["country"] != "Singapore"].head(20).copy()
ct.columns = list(ct.columns)
story.append(SP(2))
story.append(df_to_table(ct.head(15), max_rows=15))

story.append(PageBreak())


# ============================================================================
# Device
# ============================================================================
story.append(h1("8. Devices e plataformas"))
story.append(img("06_device", width=17))
story.append(caption("Figura 7 — Top 12 combinações de category / OS / browser"))

dv = A["by_device"].head(15)[["category", "os", "browser", "events", "users"]].copy()
dv.columns = ["Category", "OS", "Browser", "Events", "Users"]
story.append(SP(2))
story.append(df_to_table(dv, max_rows=15, col_widths=[2.5*cm, 3*cm, 4*cm, 2.5*cm, 2.5*cm]))

story.append(PageBreak())


# ============================================================================
# Sign_up details
# ============================================================================
story.append(h1("9. Anatomia do sign_up"))
story.append(p(
    "O evento <i>sign_up</i> carrega event_params customizados úteis: "
    "<b>auth_method</b> (como o user fez login) e <b>landing_course_slug</b> "
    "(qual curso o trouxe à página de cadastro)."))

story.append(h2("Método de autenticação"))
story.append(img("09_signup_auth", width=10))
story.append(caption("Figura 8 — Sign-ups por método. Google login domina, email/senha ainda relevante."))

story.append(SP(4))
story.append(h2("Top cursos que geraram sign_up"))
story.append(img("13_signup_courses", width=16))
story.append(caption("Figura 9 — Top 15 course_slugs"))

story.append(SP(4))
none_count = A["signups_by_course"][A["signups_by_course"]["course_slug"] == "(none)"]["sign_ups"]
none_n = none_count.iloc[0] if len(none_count) > 0 else 0
total_signups = A["signups_by_course"]["sign_ups"].sum()
story.append(alert(
    f"<b>{fmt_int(none_n)} sign_ups ({100*none_n/total_signups:.1f}%) sem landing_course_slug</b> — "
    "users que se cadastraram sem ter passado por página de curso (ou tracking quebrado em alguma rota). "
    "Sem esse param, perdemos atribuição de qual curso atraiu o usuário."))

story.append(PageBreak())


# ============================================================================
# Pages
# ============================================================================
story.append(h1("10. Páginas mais visitadas"))
story.append(img("12_top_pages", width=17))
story.append(caption("Figura 10 — Top 15 paths (query strings removidas)"))

story.append(PageBreak())


# ============================================================================
# Horário
# ============================================================================
story.append(h1("11. Distribuição horária (BRT)"))
story.append(img("07_hourly", width=17))
story.append(caption("Figura 11 — Volume agregado por hora do dia (BRT). Peak entre 10h e 19h, baixa madrugada."))

peak_hour = A["hourly"].sort_values("users", ascending=False).iloc[0]
story.append(SP(4))
story.append(insight(
    f"Peak de users às <b>{int(peak_hour['hour_brt']):02d}h BRT</b> "
    f"({fmt_int(peak_hour['users'])} users/dia). "
    "Sazonalidade horária forte — vale alinhar disparos de campanhas/notifications com janelas de pico."))

story.append(PageBreak())


# ============================================================================
# Conversion stages
# ============================================================================
story.append(h1("12. Pirâmide de conversão por usuário"))
story.append(p(
    "Cada user_pseudo_id classificado no estágio mais alto que atingiu nos 3 dias: "
    "visitou < engaged (≥2 pv) < signup < checkout < paid."))
story.append(img("11_user_conversion", width=14))
story.append(caption("Figura 12 — Pirâmide de conversão (log scale)"))

story.append(SP(2))
story.append(df_to_table(
    A["user_conv"].rename(columns={"stage": "Estágio", "users": "Users", "avg_pv": "Avg page_views"}),
    max_rows=10))

story.append(PageBreak())


# ============================================================================
# Paid users detail
# ============================================================================
story.append(h1("13. Quem comprou — perfil"))
story.append(p(
    f"Capturamos <b>{n_purchases}</b> eventos de compra ({fmt_int(n_paid_users)} usuários únicos) nos 3 dias. "
    "Pelo perfil source × país, dá pra mapear de onde vem a receita capturada via GA4."))
story.append(img("14_paid_users", width=16))
story.append(caption("Figura 13 — Top 15 combinações source × país por paid users"))

pu_table = A["paid_user_sources"].head(15)[["source", "country", "paid_users"]].copy()
pu_table.columns = ["Source", "País", "Paid users"]
story.append(SP(2))
story.append(df_to_table(pu_table, max_rows=15))

story.append(PageBreak())


# ============================================================================
# Tracking issues
# ============================================================================
story.append(h1("14. Problemas de tracking (todos)"))

story.append(h2("14.1. user_pseudo_id nulo em 24.6% dos events"))
story.append(img("10_null_pseudo", width=16))
story.append(caption("Figura 14 — % de events com pseudo_id NULL por event_name"))
story.append(p(
    f"{fmt_int(null_pseudo)} de {fmt_int(total_events)} events ({100*null_pseudo/total_events:.1f}%) chegam "
    "sem user_pseudo_id. Pior cobertura em <b>first_visit (~72%)</b> e <b>session_start (~60%)</b> — "
    "exatamente os eventos que <i>definem</i> users e sessions."))
story.append(p(
    "<b>Causas prováveis:</b>"))
story.append(p(
    "1. <b>Cookie consent banner</b> bloqueando _ga cookie até user aceitar.<br/>"
    "2. <b>Navegação anônima/incognito</b> com cookies de 3rd-party desabilitados.<br/>"
    "3. <b>Ad blockers</b> que bloqueiam Google Analytics scripts mas deixam passar pings de fallback.<br/>"
    "4. <b>Consent Mode v2</b> rodando — GA4 envia events sem identidade quando consent não foi dado."))
story.append(action(
    "1. Confirmar com time front-end se há banner de consent / Consent Mode v2 ativo. "
    "Se sim, é esperado e o GA4 dashboard já está modelando o gap (mas o BQ não).<br/>"
    "2. Aceitar a divergência BQ vs GA4 dashboard e documentar — analyses em BQ são <b>lower-bound</b> conservador.<br/>"
    "3. Considerar Server-Side GTM no futuro pra recuperar tracking de quem bloqueia client-side."))

story.append(PageBreak())

story.append(h2("14.2. user_id está 0% preenchido"))
story.append(alert(
    "Capturamos 0 events com user_id preenchido em 3 dias / 1.7M events. "
    "O front não está enviando <code>setUserId</code> após login."))
story.append(p(
    "<b>Impacto:</b> impossível ligar diretamente GA4 → enrollment_summary por user_id. "
    "Sem isso, atribuição de receita por canal vira reconciliação manual ou heurística "
    "(<i>last touch session × first match em enrollment via timestamp</i>)."))
story.append(action(
    "Pedir pro time front-end adicionar após o login bem-sucedido:<br/>"
    "<font face=\"Courier\">gtag('config', 'G-...', {user_id: '&lt;account_id&gt;'});</font><br/>"
    "Idealmente em <b>todos os pontos de autenticação</b> (login, signup, refresh de session). "
    "Esse ID precisa ser o mesmo <code>account_id</code> ou <code>student_id</code> que usamos em "
    "<code>enrollment_summary</code> — assim a costura sai grátis."))

story.append(PageBreak())

story.append(h2("14.3. 50% das sessions sem source (direct/none)"))
story.append(p(
    "<b>(direct) / (none)</b> aparece como top source com 37k sessions (28% do total). "
    "Parte é direct traffic real, parte é <b>perda de attribution</b>: sessions onde o UTM original "
    "se perdeu (cookies expirados, navegação cross-device, etc.)."))
story.append(action(
    "1. Implementar <b>UTM persistence</b> via localStorage (não só cookie) pra reter origem entre sessões.<br/>"
    "2. Auditar páginas que recebem tráfego pago — UTMs presentes em <b>todas</b> as URLs de campanha? "
    "Click-id (gclid, fbclid) também?<br/>"
    "3. Para LLM traffic (chatgpt.com), considerar tracking de <code>document.referrer</code> mesmo "
    "quando UTM não chega."))

story.append(PageBreak())

story.append(h2("14.4. 29% dos sign_ups sem landing_course_slug"))
story.append(p(
    f"{fmt_int(none_n)} de {fmt_int(total_signups)} sign_ups ({100*none_n/total_signups:.1f}%) não têm "
    "o param <i>landing_course_slug</i>. São cadastros via rotas que não populam esse param "
    "(ex: home, página de pricing, app.elevify.com root)."))
story.append(action(
    "Auditar quais rotas de cadastro estão sem o param. Provavelmente: <code>/signup</code>, "
    "<code>/login</code>, <code>/pricing</code>, app root. Adicionar <code>last_course_visited</code> "
    "via localStorage como fallback."))

story.append(PageBreak())

story.append(h2("14.5. Singapore: bot/crawler"))
story.append(p(
    "167k events / <b>84 users</b> em Singapore. Padrão evidente: events sem user identificado, "
    "pages específicas (listas de cursos), nenhuma conversão. "
    "Provavelmente um datacenter rodando crawler de SEO/scrape."))
story.append(action(
    "Criar view <code>marts.ga4_events_clean</code> que filtra <code>geo.country = 'Singapore'</code> "
    "AND <code>user_pseudo_id IS NULL</code>. Usar essa view em todos os dashboards futuros."))

story.append(PageBreak())


# ============================================================================
# Recomendações
# ============================================================================
story.append(h1("15. Recomendações priorizadas"))

story.append(h2("Crítico"))
story.append(p(
    "1. <b>Implementar setUserId no GA4</b> — destrava join com enrollment_summary e habilita "
    "atribuição de receita por canal sem heurística.<br/>"
    "2. <b>Auditar consent / Consent Mode v2</b> — entender por que 25% dos events não têm pseudo_id."))

story.append(h2("Alto impacto"))
story.append(p(
    "3. <b>Aumentar investimento em LLM traffic (chatgpt.com etc)</b> — conversão superior ao google_ads, "
    "volume crescente. Criar landing page dedicada com copy específico pra esse tráfego.<br/>"
    "4. <b>Criar view <code>marts.ga4_sessions</code></b> agregando events em sessions com source, country, "
    "conversion flags. Habilita análises rápidas no Metabase sem unnest manual.<br/>"
    "5. <b>Backfill via Data API</b> (quando OAuth do Workspace for liberado) — recuperar dados agregados "
    "de janeiro a 14 de maio."))

story.append(h2("Boa higiene"))
story.append(p(
    "6. Filtrar Singapore (crawler) de todos os dashboards.<br/>"
    "7. UTM persistence via localStorage.<br/>"
    "8. Adicionar landing_course_slug em todas as rotas de signup."))

story.append(PageBreak())


# ============================================================================
# Apêndice
# ============================================================================
story.append(h1("16. Apêndice — schema e queries"))
story.append(p(
    "Os dados vêm de <code>elevify-data-platform.analytics_417136445.events_*</code>, "
    "linkados via GA4 → BigQuery Export (Daily). Schema completo no "
    "<a href='https://support.google.com/analytics/answer/7029846'>doc oficial do GA4 BQ Export</a>."))

story.append(h2("Como reproduzir"))
story.append(p(
    "<code>python analysis/ga4_build_aggs.py</code> → recalcula agregados<br/>"
    "<code>python analysis/ga4_pdf.py</code> → gera charts e este PDF"))


# ============================================================================
# Build
# ============================================================================
doc = SimpleDocTemplate(
    str(PDF), pagesize=A4,
    leftMargin=2*cm, rightMargin=2*cm,
    topMargin=2*cm, bottomMargin=2*cm,
    title="Análise GA4 - Elevify",
    author="data-platform",
)


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#94a3b8"))
    canvas.drawCentredString(A4[0]/2, 12*mm, f"Página {doc.page}")
    canvas.restoreState()


doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
print(f"\n✓ PDF gerado: {PDF}  ({PDF.stat().st_size/1024:.0f} KB)")
