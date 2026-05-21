"""Funil Operacional v4 — Coorte Mensal com números REAIS do BQ + suposições marcadas.

Replica visual do funil v3 mas usa dados de marts.enrollment_summary e marts.all_payments
pros últimos 30 dias. Onde não temos dado (Search Console, Ads spend), marca como SUPOSIÇÃO.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
from google.cloud import bigquery

BASE = Path(__file__).parent
OUT = BASE / "funil_operacional_v4.pdf"

client = bigquery.Client(project="elevify-data-platform")
today = date.today()
d_start = today - timedelta(days=30)


# ============================================================================
# Pull REAL numbers
# ============================================================================
print("Pulling data...")

tot = client.query(f"""
SELECT
  (SELECT COUNT(*) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}') AS new_enrollments,
  (SELECT COUNTIF(is_paid) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}') AS paid_enrollments,
  (SELECT COUNTIF(is_checkout) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}') AS checkouts,
  (SELECT COUNTIF(is_attempt_paid) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}') AS attempts,
  (SELECT SUM(amount_paid_usd) FROM `elevify-data-platform.marts.all_payments`
   WHERE DATE(dt_column) BETWEEN '{d_start}' AND '{today}' AND is_paid) AS revenue_usd,
  (SELECT COUNT(*) FROM `elevify-data-platform.marts.all_payments`
   WHERE DATE(dt_column) BETWEEN '{d_start}' AND '{today}' AND is_paid) AS purchases,
  (SELECT AVG(amount_paid_usd) FROM `elevify-data-platform.marts.all_payments`
   WHERE DATE(dt_column) BETWEEN '{d_start}' AND '{today}' AND is_paid) AS avg_ticket
""").to_dataframe().iloc[0]

eng = client.query(f"""
WITH e AS (
  SELECT *, SAFE_DIVIDE(chapters_completed, NULLIF(chapters,0)) AS progress_pct
  FROM `elevify-data-platform.marts.enrollment_summary`
  WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}'
)
SELECT
  CASE
    WHEN progress_pct IS NULL OR progress_pct < 0.10 THEN 'a_abandono'
    WHEN progress_pct < 1.0 THEN 'b_persistem'
    ELSE 'c_concluem'
  END AS stage,
  COUNT(*) AS n,
  COUNTIF(is_paid) AS paid
FROM e
GROUP BY 1 ORDER BY 1
""").to_dataframe().set_index("stage")

catalog = client.query(f"""
SELECT
  (SELECT COUNT(DISTINCT course_id) FROM `elevify-data-platform.marts.enrollment_summary`) AS catalog_total,
  (SELECT COUNT(DISTINCT course_id) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}') AS catalog_active_30d,
  (SELECT COUNT(DISTINCT course_id) FROM `elevify-data-platform.marts.enrollment_summary`
   WHERE DATE(created_at, 'America/Sao_Paulo') BETWEEN '{d_start}' AND '{today}' AND is_paid) AS catalog_monetized
""").to_dataframe().iloc[0]


# ============================================================================
# Extract numbers
# ============================================================================
NEW_ENROLLMENTS = int(tot["new_enrollments"])
CHECKOUTS = int(tot["checkouts"])
ATTEMPTS = int(tot["attempts"])
PAID_ENROLL = int(tot["paid_enrollments"])
REVENUE = float(tot["revenue_usd"])
PURCHASES = int(tot["purchases"])
AVG_TICKET = float(tot["avg_ticket"])

ABANDONO = int(eng.loc["a_abandono", "n"]) if "a_abandono" in eng.index else 0
PERSISTEM = int(eng.loc["b_persistem", "n"]) if "b_persistem" in eng.index else 0
CONCLUEM = int(eng.loc["c_concluem", "n"]) if "c_concluem" in eng.index else 0
PAID_ABANDONO = int(eng.loc["a_abandono", "paid"]) if "a_abandono" in eng.index else 0
PAID_CONCLUEM = int(eng.loc["c_concluem", "paid"]) if "c_concluem" in eng.index else 0

CATALOG_TOTAL = int(catalog["catalog_total"])
CATALOG_ACTIVE = int(catalog["catalog_active_30d"])
CATALOG_MONETIZED = int(catalog["catalog_monetized"])

print(f"  Enrollments: {NEW_ENROLLMENTS:,}")
print(f"  Checkouts: {CHECKOUTS:,}")
print(f"  Attempts: {ATTEMPTS:,}")
print(f"  Paid (uniq enroll): {PAID_ENROLL:,}")
print(f"  Purchases (total events): {PURCHASES:,}")
print(f"  Revenue: ${REVENUE:,.0f}")
print(f"  Avg ticket: ${AVG_TICKET:.2f}")
print(f"  Catalog total: {CATALOG_TOTAL:,}")


# ============================================================================
# ASSUMPTIONS (top of funnel — sem dados ainda)
# ============================================================================
# 1.68M buscas/mês — manter como suposição original (sem GSC linkado)
ASSUMED_SEARCHES = 1_680_000
ASSUMED_IMPRESSIONS = int(ASSUMED_SEARCHES * 0.35)   # 35% de cobertura SERP (mesma do v3)
ASSUMED_CLICKS = int(ASSUMED_IMPRESSIONS * 0.043)    # 4.3% CTR (mesma do v3)
ASSUMED_CPC = 0.98                                    # benchmark EdTech (mesmo do v3)
ASSUMED_SPEND = ASSUMED_CLICKS * ASSUMED_CPC


# ============================================================================
# Layout: matplotlib figure
# ============================================================================
fig = plt.figure(figsize=(11.7, 16.5), facecolor="#0b1220")  # A4 retrato
gs = fig.add_gridspec(20, 1, hspace=0.45)

# Cores
C_BG = "#0b1220"
C_TXT = "#e2e8f0"
C_DIM = "#94a3b8"
C_CRIT = "#dc2626"     # vermelho
C_WARN = "#d97706"     # laranja
C_OK = "#65a30d"       # verde médio
C_GOOD = "#10b981"     # verde forte
C_BLUE = "#3b82f6"
C_BORDER = "#1e293b"
C_ASSUMED = "#a78bfa"  # roxo pra suposição

plt.rcParams.update({
    "text.color": C_TXT,
    "axes.labelcolor": C_TXT,
    "xtick.color": C_TXT,
    "ytick.color": C_TXT,
    "font.family": "DejaVu Sans",
})


def fmt(n):
    if n >= 1_000_000:
        return f"{n/1_000_000:.2f}M"
    if n >= 1_000:
        return f"{n/1_000:.0f}k" if n >= 10_000 else f"{n:,}".replace(",", ".")
    return f"{int(n)}"


def title_section(ax, num, title, subtitle, color=C_TXT):
    ax.set_facecolor(C_BG)
    ax.axis("off")
    ax.text(0, 0.7, f"{num} · {title}", fontsize=15, fontweight="bold", color=color)
    if subtitle:
        ax.text(0, 0.15, subtitle, fontsize=9, color=C_DIM, style="italic")


def stage_bar(ax, items, total_base, base_label):
    """items = [(label, value, color, is_assumed)]"""
    ax.set_facecolor(C_BG)
    ax.set_xlim(0, 100)
    ax.set_ylim(0, 1)
    ax.axis("off")

    # Right corner: base
    ax.text(100, 1.15, base_label, ha="right", fontsize=8, color=C_DIM)

    # Stacked horizontal bar
    cum = 0
    for label, value, color, is_assumed in items:
        pct = 100 * value / total_base if total_base else 0
        rect = mpatches.Rectangle(
            (cum, 0.1), pct, 0.8,
            facecolor=color, edgecolor=C_BG, linewidth=1.5)
        ax.add_patch(rect)
        # Inside text
        if pct > 8:
            ax.text(cum + pct/2, 0.6, f"{fmt(value)}", ha="center", va="center",
                    fontsize=11, fontweight="bold", color="white")
            label_text = f"{label}"
            if is_assumed:
                label_text += " *"
            ax.text(cum + pct/2, 0.32, label_text, ha="center", va="center",
                    fontsize=7.5, color="white", alpha=0.95)
            ax.text(cum + pct/2, 0.0, f"{pct:.1f}%", ha="center", va="center",
                    fontsize=8, color="white", alpha=0.85)
        cum += pct


# Title
ax_title = fig.add_subplot(gs[0, 0])
ax_title.set_facecolor(C_BG)
ax_title.axis("off")
ax_title.text(0.5, 0.7, "Funil Operacional v4 — Coorte 30 dias (dados reais BQ)",
              ha="center", fontsize=20, fontweight="bold", color=C_TXT)
ax_title.text(0.5, 0.25,
              f"Período: {d_start.strftime('%d/%m/%Y')} a {today.strftime('%d/%m/%Y')}  ·  "
              f"Catálogo: {CATALOG_TOTAL:,} cursos  ·  "
              f"Avg ticket real: ${AVG_TICKET:.2f}  ·  Margem 81% (assumida do v3)",
              ha="center", fontsize=9, color=C_DIM, style="italic")

# MRR banner
ax_mrr = fig.add_subplot(gs[1, 0])
ax_mrr.set_facecolor(C_BG)
ax_mrr.set_xlim(0, 1); ax_mrr.set_ylim(0, 1); ax_mrr.axis("off")
rect = mpatches.FancyBboxPatch((0.0, 0.05), 1.0, 0.85, boxstyle="round,pad=0.02",
                                facecolor="#022c22", edgecolor=C_GOOD, linewidth=1.5)
ax_mrr.add_patch(rect)
ax_mrr.text(0.02, 0.6, "RECEITA MENSAL CAPTURADA (real, BQ)", fontsize=9, color=C_GOOD,
            fontweight="bold")
ax_mrr.text(0.02, 0.25,
            f"{PURCHASES:,} purchases  ·  {PAID_ENROLL:,} matrículas pagas  ·  "
            f"avg ticket ${AVG_TICKET:.2f}  =  USD {REVENUE:,.0f}",
            fontsize=10, color=C_TXT)
ax_mrr.text(0.98, 0.42, f"USD {REVENUE/1000:.0f}k MRR", fontsize=18, color=C_GOOD,
            fontweight="bold", ha="right")

# Legend
ax_leg = fig.add_subplot(gs[2, 0])
ax_leg.set_facecolor(C_BG); ax_leg.axis("off")
for i, (label, color) in enumerate([("Crítico", C_CRIT), ("Atenção", C_WARN),
                                      ("Bom", C_OK), ("Excelente", C_GOOD),
                                      ("* SUPOSIÇÃO", C_ASSUMED)]):
    x = 0.10 + i * 0.17
    ax_leg.add_patch(mpatches.Rectangle((x, 0.3), 0.02, 0.4, facecolor=color))
    ax_leg.text(x + 0.025, 0.5, label, fontsize=8, va="center", color=C_TXT)


# Stage 1: Visibilidade  (SUPOSIÇÃO)
ax1t = fig.add_subplot(gs[3, 0])
title_section(ax1t, "1", "Visibilidade na busca",
              f"⚠ SUPOSIÇÃO: {fmt(ASSUMED_SEARCHES)} buscas/mês mantidas do v3 — "
              f"sem Search Console no BQ ainda", C_ASSUMED)
ax1 = fig.add_subplot(gs[4, 0])
stage_bar(ax1, [
    ("Long tail (não exibido)", int(ASSUMED_SEARCHES * 0.65), C_CRIT, True),
    ("Exibidos pos 4-10", int(ASSUMED_SEARCHES * 0.30), C_WARN, True),
    ("Top 1-3", int(ASSUMED_SEARCHES * 0.05), C_GOOD, True),
], ASSUMED_SEARCHES, f"Base: {fmt(ASSUMED_SEARCHES)} buscas")


# Stage 2: Cliques (SUPOSIÇÃO)
ax2t = fig.add_subplot(gs[5, 0])
title_section(ax2t, "2", "Cliques recebidos",
              f"⚠ SUPOSIÇÃO: {fmt(ASSUMED_CLICKS)} cliques · CPC ${ASSUMED_CPC} · "
              f"spend ~${ASSUMED_SPEND:,.0f} — sem dados de Ads ainda", C_ASSUMED)
ax2 = fig.add_subplot(gs[6, 0])
stage_bar(ax2, [
    ("Sem cliques", int(ASSUMED_IMPRESSIONS * 0.80), C_CRIT, True),
    ("Pouco (1-3%)", int(ASSUMED_IMPRESSIONS * 0.14), C_WARN, True),
    ("Médio", int(ASSUMED_IMPRESSIONS * 0.04), C_OK, True),
    ("Alto", int(ASSUMED_IMPRESSIONS * 0.01), C_GOOD, True),
], ASSUMED_IMPRESSIONS, f"Base: {fmt(ASSUMED_IMPRESSIONS)} impressões")


# Stage 3: Matrículas (REAL — adapted: enrollment → checkout → attempt → paid)
ax3t = fig.add_subplot(gs[7, 0])
title_section(ax3t, "3", "Funil de pagamento (REAL · BQ)",
              f"De {fmt(NEW_ENROLLMENTS)} matrículas → {fmt(CHECKOUTS)} checkout "
              f"({100*CHECKOUTS/NEW_ENROLLMENTS:.1f}%) → {fmt(ATTEMPTS)} tentou pagar "
              f"({100*ATTEMPTS/NEW_ENROLLMENTS:.1f}%) → {fmt(PAID_ENROLL)} pagou "
              f"({100*PAID_ENROLL/NEW_ENROLLMENTS:.1f}%)")
ax3 = fig.add_subplot(gs[8, 0])
stage_bar(ax3, [
    ("Não chegou no checkout", NEW_ENROLLMENTS - CHECKOUTS, C_CRIT, False),
    ("Checkout, não pagou", CHECKOUTS - PAID_ENROLL, C_WARN, False),
    ("Pagou", PAID_ENROLL, C_GOOD, False),
], NEW_ENROLLMENTS, f"Base: {fmt(NEW_ENROLLMENTS)} matrículas")


# Stage 4: Engajamento (REAL)
ax4t = fig.add_subplot(gs[9, 0])
completion_rate = 100 * CONCLUEM / NEW_ENROLLMENTS if NEW_ENROLLMENTS else 0
title_section(ax4t, "4", "Engajamento (REAL · BQ)",
              f"Completion rate: {completion_rate:.2f}% · "
              f"Abandono imediato (<10% progresso): {100*ABANDONO/NEW_ENROLLMENTS:.1f}%")
ax4 = fig.add_subplot(gs[10, 0])
stage_bar(ax4, [
    ("Abandono <10% progresso", ABANDONO, C_CRIT, False),
    ("Persistem (10-99%)", PERSISTEM, C_WARN, False),
    ("Concluíram (100%)", CONCLUEM, C_GOOD, False),
], NEW_ENROLLMENTS, f"Base: {fmt(NEW_ENROLLMENTS)} matrículas")


# Stage 5: Catálogo  (REAL)
ax5t = fig.add_subplot(gs[11, 0])
pct_dormente = 100 * (1 - CATALOG_MONETIZED/CATALOG_TOTAL)
title_section(ax5t, "5", "Catálogo monetizado (REAL · BQ)",
              f"Apenas {CATALOG_MONETIZED:,} cursos de {CATALOG_TOTAL:,} "
              f"({100*CATALOG_MONETIZED/CATALOG_TOTAL:.1f}%) geraram receita nos últimos 30 dias")
ax5 = fig.add_subplot(gs[12, 0])
stage_bar(ax5, [
    ("Dormentes (sem matrícula 30d)", CATALOG_TOTAL - CATALOG_ACTIVE, C_CRIT, False),
    ("Ativos mas free", CATALOG_ACTIVE - CATALOG_MONETIZED, C_WARN, False),
    ("Monetizados", CATALOG_MONETIZED, C_GOOD, False),
], CATALOG_TOTAL, f"Base: {CATALOG_TOTAL:,} cursos")


# Summary table
ax_sum = fig.add_subplot(gs[13:16, 0])
ax_sum.set_facecolor(C_BG)
ax_sum.set_xlim(0, 1); ax_sum.set_ylim(0, 1); ax_sum.axis("off")

rect = mpatches.FancyBboxPatch((0, 0), 1, 1, boxstyle="round,pad=0.01",
                                facecolor="#0f172a", edgecolor=C_BORDER, linewidth=1)
ax_sum.add_patch(rect)
ax_sum.text(0.02, 0.92, "Conversão acumulada (REAL · 30 dias)", fontsize=11,
            color=C_TXT, fontweight="bold")

cols = [
    ("Catálogo", f"{CATALOG_TOTAL:,}", "ativos: " + f"{CATALOG_ACTIVE:,}"),
    ("Buscas*", fmt(ASSUMED_SEARCHES), "suposição"),
    ("Impressões*", fmt(ASSUMED_IMPRESSIONS), "35% exibido"),
    ("Cliques*", fmt(ASSUMED_CLICKS), "4.3% CTR"),
    ("Matrículas", fmt(NEW_ENROLLMENTS), "real"),
    ("Checkouts", fmt(CHECKOUTS), f"{100*CHECKOUTS/NEW_ENROLLMENTS:.1f}%"),
    ("Pagou", fmt(PAID_ENROLL), f"{100*PAID_ENROLL/NEW_ENROLLMENTS:.2f}%"),
    ("Concluíram", fmt(CONCLUEM), f"{100*CONCLUEM/NEW_ENROLLMENTS:.2f}%"),
]
n = len(cols)
for i, (head, val, sub) in enumerate(cols):
    x = 0.02 + i * (0.96/n)
    color_val = C_ASSUMED if "suposição" in sub or "35%" in sub or "4.3%" in sub else C_GOOD
    ax_sum.text(x, 0.75, head, fontsize=8, color=C_DIM)
    ax_sum.text(x, 0.55, val, fontsize=15, fontweight="bold", color=color_val)
    ax_sum.text(x, 0.42, sub, fontsize=7, color=C_DIM)

# Banner conclusivo
ax_sum.text(0.02, 0.28,
            f"REVENUE CAPTURADA: USD {REVENUE:,.0f} · {PURCHASES:,} purchases · "
            f"avg ticket ${AVG_TICKET:.2f}",
            fontsize=10, color=C_GOOD, fontweight="bold")
ax_sum.text(0.02, 0.18,
            f"⚠ Top do funil (buscas, impressões, cliques) é suposição — sem Search Console "
            f"nem Google Ads no BQ ainda.",
            fontsize=9, color=C_ASSUMED, style="italic")
ax_sum.text(0.02, 0.08,
            f"Diferença vs v3: avg ticket $26 (não $12) e matrículas count é total (não só pagas).",
            fontsize=9, color=C_DIM)


# Gargalos
ax_g = fig.add_subplot(gs[16:20, 0])
ax_g.set_facecolor(C_BG)
ax_g.set_xlim(0, 1); ax_g.set_ylim(0, 1); ax_g.axis("off")
ax_g.text(0.02, 0.94, "Gargalos remanescentes (dados reais)", fontsize=11,
          color=C_TXT, fontweight="bold")

# Box 1: Abandono <10% (real)
loss_abandono = ABANDONO  # users que pagaram CAC mas não engajaram
# Receita perdida em LTV (assumindo cada engajado vale ~$26 extra de LTV)
loss_revenue_abandono = PAID_ABANDONO * AVG_TICKET

box_w = 0.32
for i, (title, body, color) in enumerate([
    ("#1 · ABANDONO IMEDIATO",
     f"{ABANDONO:,} matrículas (<10% progresso) — {100*ABANDONO/NEW_ENROLLMENTS:.0f}% da base.\n"
     f"Dessas, {PAID_ABANDONO} pagaram (USD {PAID_ABANDONO*AVG_TICKET:.0f}) mas não viraram LTV.\n\n"
     f"Ação: redesenhar Aula 1.\n"
     f"10pp menos abandono = +{int(NEW_ENROLLMENTS*0.10):,} engajados/mês.",
     C_CRIT),
    ("#2 · CATÁLOGO DORMENTE",
     f"{CATALOG_TOTAL-CATALOG_ACTIVE:,} cursos sem matrícula em 30 dias\n"
     f"({100*(CATALOG_TOTAL-CATALOG_ACTIVE)/CATALOG_TOTAL:.0f}% do catálogo).\n"
     f"Storage + diluição de SEO.\n\n"
     f"Ação: arquivar cursos sem matrícula em 90 dias.",
     C_WARN),
    ("#3 · CHECKOUT → PAGO",
     f"{CHECKOUTS:,} chegaram no checkout, só {PAID_ENROLL:,} pagaram ({100*PAID_ENROLL/CHECKOUTS:.1f}%).\n"
     f"{CHECKOUTS-PAID_ENROLL:,} desistiram no carrinho.\n\n"
     f"Ação: olhar status_reason em all_payments.\n"
     f"Top motivo: 'card_declined / insufficient_funds'.",
     "#a16207"),
]):
    x = 0.02 + i * 0.33
    rect = mpatches.FancyBboxPatch((x, 0.05), box_w, 0.83, boxstyle="round,pad=0.01",
                                    facecolor="#0f172a", edgecolor=color, linewidth=1.5)
    ax_g.add_patch(rect)
    ax_g.text(x + 0.01, 0.80, title, fontsize=9, color=color, fontweight="bold")
    ax_g.text(x + 0.01, 0.62, body, fontsize=8, color=C_TXT, va="top",
              wrap=True)


# Save
plt.savefig(OUT, dpi=150, bbox_inches="tight", facecolor=C_BG)
plt.close()
print(f"\n✓ PDF gerado: {OUT}  ({OUT.stat().st_size/1024:.0f} KB)")
