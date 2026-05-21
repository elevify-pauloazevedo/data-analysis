"""Compõe o PDF final do relatório de funil de vendas.

Lê _aggs.pkl + charts/*.png e gera funnel_analysis.pdf.
"""
from __future__ import annotations

import pickle
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm, mm
from reportlab.platypus import (
    Image,
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE = Path(__file__).parent
CHARTS = BASE / "charts"
PDF_OUT = BASE / "funnel_analysis.pdf"

with open(BASE / "_aggs.pkl", "rb") as f:
    A = pickle.load(f)

T = A["totals"]


# =========================================================================
# Styles
# =========================================================================
styles = getSampleStyleSheet()

st_title = ParagraphStyle("title", parent=styles["Title"], fontSize=26, leading=32,
                          alignment=TA_CENTER, spaceAfter=24, textColor=colors.HexColor("#1e293b"))
st_subtitle = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=14, leading=18,
                             alignment=TA_CENTER, spaceAfter=18, textColor=colors.HexColor("#475569"))
st_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=20, leading=24,
                       spaceAfter=14, spaceBefore=8, textColor=colors.HexColor("#1e293b"),
                       borderPadding=4)
st_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=14, leading=18,
                       spaceAfter=8, spaceBefore=10, textColor=colors.HexColor("#0f172a"))
st_h3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=12, leading=15,
                       spaceAfter=6, spaceBefore=8, textColor=colors.HexColor("#334155"))
st_body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.5, leading=15,
                         alignment=TA_JUSTIFY, spaceAfter=8)
st_kicker = ParagraphStyle("kick", parent=styles["Normal"], fontSize=9, leading=12,
                           textColor=colors.HexColor("#64748b"), spaceAfter=4, alignment=TA_CENTER)
st_caption = ParagraphStyle("cap", parent=styles["Italic"], fontSize=9, leading=11,
                            textColor=colors.HexColor("#64748b"), spaceAfter=12, alignment=TA_CENTER)
st_insight = ParagraphStyle("ins", parent=styles["Normal"], fontSize=10.5, leading=15,
                            backColor=colors.HexColor("#fef3c7"),
                            borderColor=colors.HexColor("#f59e0b"),
                            borderWidth=0.5, borderPadding=8, borderRadius=3,
                            spaceAfter=12, spaceBefore=6)
st_action = ParagraphStyle("act", parent=styles["Normal"], fontSize=10.5, leading=15,
                           backColor=colors.HexColor("#dcfce7"),
                           borderColor=colors.HexColor("#10b981"),
                           borderWidth=0.5, borderPadding=8, borderRadius=3,
                           spaceAfter=12, spaceBefore=6)


def img(name, width=16.5):
    """Inclui imagem do diretório charts, mantendo aspect ratio."""
    from PIL import Image as PILImage
    path = CHARTS / f"{name}.png"
    pil = PILImage.open(path)
    aspect = pil.height / pil.width
    pil.close()
    w_cm = width * cm
    h_cm = w_cm * aspect
    return Image(str(path), width=w_cm, height=h_cm, hAlign="CENTER")


def insight(text):
    return Paragraph(f"<b>Insight:</b> {text}", st_insight)


def action(text):
    return Paragraph(f"<b>Ação sugerida:</b> {text}", st_action)


def p(text):
    return Paragraph(text, st_body)


def h1(text):
    return Paragraph(text, st_h1)


def h2(text):
    return Paragraph(text, st_h2)


def h3(text):
    return Paragraph(text, st_h3)


def caption(text):
    return Paragraph(text, st_caption)


def fmt_int(v):
    try:
        return f"{int(v):,}".replace(",", ".")
    except (ValueError, TypeError):
        return str(v)


def fmt_pct(v, prec=2):
    try:
        return f"{float(v)*100:.{prec}f}%"
    except (ValueError, TypeError):
        return str(v)


def fmt_usd(v):
    try:
        return f"${float(v):,.0f}".replace(",", ".")
    except (ValueError, TypeError):
        return str(v)


def df_to_table(df, cols_format=None, col_widths=None, max_rows=20, header_color="#1e293b"):
    """Converte DataFrame em reportlab Table."""
    df = df.head(max_rows).copy()
    headers = list(df.columns)
    data = [headers]
    for _, row in df.iterrows():
        line = []
        for c in headers:
            v = row[c]
            if cols_format and c in cols_format:
                line.append(cols_format[c](v))
            elif isinstance(v, (int, np.integer)):
                line.append(fmt_int(v))
            elif isinstance(v, (float, np.floating)):
                if abs(v) < 1 and v != 0:
                    line.append(fmt_pct(v))
                else:
                    line.append(f"{v:,.1f}".replace(",", "."))
            else:
                line.append(str(v) if v is not None else "")
        data.append(line)

    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(header_color)),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (0, 0), (-1, -1), "LEFT"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("LEFTPADDING", (0, 0), (-1, -1), 5),
        ("RIGHTPADDING", (0, 0), (-1, -1), 5),
    ]))
    return table


# =========================================================================
# Story
# =========================================================================
story = []
SP = lambda h=8: Spacer(1, h * mm)


# ---- Cover ----
story.append(Spacer(1, 60 * mm))
story.append(Paragraph("Análise de Funil de Vendas", st_title))
story.append(Paragraph("Matrículas → Checkout → Pagamento", st_subtitle))
story.append(SP(8))
story.append(Paragraph(
    "Análise detalhada com quebras por UTM, curso, geografia, "
    "provider de pagamento e identificação de grupos de oportunidade.",
    ParagraphStyle("cover_desc", parent=st_body, alignment=TA_CENTER, fontSize=11)))
story.append(SP(30))
story.append(Paragraph(
    f"<i>Gerado em {datetime.now().strftime('%d/%m/%Y')}</i> · "
    f"<i>elevify-data-platform</i>",
    st_kicker))
story.append(PageBreak())


# ---- Sumário executivo ----
story.append(h1("1. Sumário Executivo"))
story.append(p(
    f"Esta análise cobre <b>{fmt_int(T['total_enrollments'])}</b> matrículas com "
    f"{fmt_int(T['checkouts'])} chegando ao carrinho, "
    f"{fmt_int(T['attempts'])} tentativas de pagamento e "
    f"<b>{fmt_int(T['paid'])}</b> pagamentos efetivos, gerando "
    f"<b>{fmt_usd(T['revenue_usd'])}</b> em receita acumulada."))
story.append(p(
    f"A conversão global matrícula→pagamento é de <b>{fmt_pct(T['paid_rate'])}</b> "
    f"({fmt_int(T['paid'])} pagantes sobre {fmt_int(T['total_enrollments'])} matrículas). "
    f"A taxa de checkout é de {fmt_pct(T['checkout_rate'])} "
    f"e a taxa attempt→paid (eficiência do gateway) é de "
    f"{fmt_pct(T['paid']/T['attempts'] if T['attempts'] else 0, 1)}."))

story.append(h2("Principais achados"))
top_src = A["by_src_known"].iloc[0]
worst_src = A["by_src_known"].iloc[-1]
top_country = A["by_country"].iloc[0]
top_prov = A["by_prov_att"].iloc[0]
best_prov = A["by_prov_att"].sort_values("attempt_to_pay", ascending=False).iloc[0]

bullets = [
    f"<b>UTM source dominante:</b> <i>{top_src['utm_source']}</i> com "
    f"{fmt_int(top_src['enrollments'])} matrículas e {fmt_pct(top_src['paid_rate'])} de conversão.",
    f"<b>País líder:</b> {top_country['country_name']} com "
    f"{fmt_int(top_country['enrollments'])} matrículas e {fmt_pct(top_country['paid_rate'])} de conversão.",
    f"<b>Provider mais usado:</b> {top_prov['last_provider']} "
    f"({fmt_int(top_prov['attempts'])} tentativas, "
    f"{fmt_pct(top_prov['attempt_to_pay'], 1)} taxa de sucesso).",
    f"<b>Provider mais eficiente:</b> {best_prov['last_provider']} com "
    f"{fmt_pct(best_prov['attempt_to_pay'], 1)} de sucesso "
    f"(em {fmt_int(best_prov['attempts'])} tentativas).",
    f"<b>Oportunidade de escala:</b> {len(A['opp_scale'])} combinações "
    f"curso×país com conversão ≥{(A['median_pr']*1.5):.1f}% e volume abaixo da mediana "
    f"— candidatas a investimento em Ads.",
    f"<b>Oportunidade de correção:</b> {len(A['opp_fix'])} combinações "
    f"de alto volume e conversão abaixo da metade da mediana — funil quebrado.",
]
for b in bullets:
    story.append(Paragraph("• " + b, st_body))

story.append(PageBreak())


# ---- Metodologia ----
story.append(h1("2. Metodologia e dados"))
story.append(p(
    "<b>Cohort:</b> 1 row por matrícula (<i>course_enrollment.id</i>), totalizando "
    f"{fmt_int(T['total_enrollments'])} matrículas históricas até a data deste relatório."))
story.append(p(
    "<b>Origem dos dados:</b><br/>"
    "• <i>marts.enrollment_summary</i> (view BigQuery) — fornece dimensões de país "
    "(continent, sub-região, market_tier, income_tier, language_family, primary_language, "
    "fx_volatility_tier, currency) e flags do funil (is_checkout, is_attempt_paid, is_paid) "
    "propagadas por (student_id, course_id).<br/>"
    "• <i>enrollment.metric_course_enrollment</i> (MySQL local) — fornece UTM tracking "
    "(utm_source, utm_medium, utm_campaign) ao nível de matrícula.<br/>"
    "• <i>marts.all_payments_base</i> — fornece provider/método de pagamento e revenue USD."))
story.append(p(
    "<b>Definição do funil:</b><br/>"
    "1. <b>Matrícula</b> — base do funil (todos os enrollments)<br/>"
    "2. <b>Checkout</b> — registro em <i>metric_checkout_product_selected</i> indicando que "
    "o usuário adicionou o curso ao carrinho<br/>"
    "3. <b>Tentou pagar</b> — existe ao menos um registro em <i>payment_order</i> para a "
    "matrícula (independente de status)<br/>"
    "4. <b>Pagou</b> — existe pagamento com status PAID"))
story.append(p(
    "<b>Propagação:</b> flags <i>is_paid</i> / <i>is_attempt_paid</i> / <i>is_checkout</i> "
    "são propagadas por <b>(student_id, course_id)</b>. Se o usuário tem múltiplas "
    "matrículas no mesmo curso (ex: arquivada + ativa) e pagou em uma, todas marcam paid."))
story.append(p(
    "<b>Filtros mínimos por análise:</b> cada quebra tem um mínimo de matrículas para "
    "evitar ruído de cauda longa. Os limiares estão indicados em cada gráfico."))

story.append(PageBreak())


# ---- Funil global ----
story.append(h1("3. Funil global"))
story.append(img("01_funnel_global"))
story.append(caption("Figura 1 — Funil absoluto com volume e taxa relativa à matrícula"))
story.append(SP(4))
story.append(img("01b_stage_conversion"))
story.append(caption("Figura 2 — Conversões por estágio"))

stage_drop_chk = T["total_enrollments"] - T["checkouts"]
attempt_to_paid = T['paid'] / T['attempts'] if T['attempts'] else 0
story.append(p(
    f"De cada 100 matrículas, apenas <b>{T['checkout_rate']*100:.1f}</b> chegam ao checkout, "
    f"e somente <b>{T['paid_rate']*100:.2f}</b> finalizam um pagamento. O maior gargalo está "
    f"na transição matrícula → checkout, onde {fmt_int(stage_drop_chk)} usuários ({fmt_pct(1-T['checkout_rate'])}) "
    f"se matriculam mas nunca demonstram intenção de compra explícita."))
story.append(p(
    f"Entre os que tentam pagar, a taxa de sucesso (attempt → paid) é de "
    f"<b>{attempt_to_paid*100:.1f}%</b> — esse é o número que mais reflete a saúde dos "
    f"meios de pagamento. As próximas seções decompõem essa conversão por dimensão."))

story.append(insight(
    f"Conversão global de {T['paid_rate']*100:.2f}% indica que o produto serve majoritariamente "
    f"uma audiência free-first. Pequenas melhorias absolutas (1pp = +{fmt_int(T['total_enrollments']*0.01)} pagantes) "
    f"têm impacto enorme em receita dado o volume da base."))

story.append(PageBreak())


# ---- UTM source ----
story.append(h1("4. Análise por UTM source"))
story.append(p(
    "UTM source identifica de onde a matrícula originou. Top 15 sources cobrem "
    f"{(A['by_src_known']['enrollments'].sum() / T['total_enrollments'])*100:.1f}% do volume rastreado. "
    f"Matrículas com source <i>UNKNOWN</i> "
    f"(sem tracking) representam "
    f"{((T['total_enrollments'] - A['by_src_known']['enrollments'].sum())/T['total_enrollments'])*100:.1f}% do total."))
story.append(img("02_utm_source", width=17))
story.append(caption("Figura 3 — Volume e paid rate por UTM source"))
story.append(PageBreak())

story.append(h2("Funil completo por source"))
story.append(img("02b_utm_source_funnel", width=16.5))
story.append(caption("Figura 4 — Funil em log scale; gap entre matrícula e checkout dá medida de qualificação da fonte"))
story.append(SP(2))
story.append(img("02c_utm_source_rates", width=16.5))
story.append(caption("Figura 5 — Checkout rate vs Paid rate lado a lado"))

src_table = A["by_src_known"][["utm_source", "enrollments", "checkouts", "paid",
                                "checkout_rate", "paid_rate", "revenue_usd"]].head(15).copy()
src_table.columns = ["UTM source", "Matrículas", "Checkouts", "Pagos",
                     "Check rate", "Paid rate", "Revenue (USD)"]
src_table["Revenue (USD)"] = src_table["Revenue (USD)"].apply(fmt_usd)

story.append(PageBreak())
story.append(h2("Tabela: top 15 sources"))
story.append(df_to_table(src_table, max_rows=15,
                          col_widths=[3.2*cm, 2.3*cm, 2.0*cm, 1.8*cm, 2.0*cm, 2.0*cm, 2.7*cm]))

# Insights UTM source
best_src = A["by_src_known"].sort_values("paid_rate", ascending=False).head(3)
worst_src = A["by_src_known"].sort_values("paid_rate").head(3)

story.append(SP(8))
story.append(insight(
    f"Top conversão (matr → pago): "
    + ", ".join(f"<b>{r['utm_source']}</b> ({fmt_pct(r['paid_rate'])})"
                for _, r in best_src.iterrows())
    + "."))
story.append(insight(
    f"Pior conversão entre sources com volume: "
    + ", ".join(f"<b>{r['utm_source']}</b> ({fmt_pct(r['paid_rate'])}, n={fmt_int(r['enrollments'])})"
                for _, r in worst_src.iterrows())
    + ". Vale investigar se o tráfego é mal qualificado ou se o produto não casa com a expectativa."))

story.append(PageBreak())


# ---- UTM medium ----
story.append(h1("5. Análise por UTM medium"))
story.append(p(
    "UTM medium descreve o canal/formato (cpc, organic, banner, etc.). "
    "Padrões aqui ajudam a entender qual tipo de criativo/canal gera mais valor por matrícula."))
story.append(img("03_utm_medium", width=17))
story.append(caption("Figura 6 — Volume e paid rate por UTM medium"))

med_table = A["by_med_known"].head(12)[["utm_medium", "enrollments", "checkouts", "paid",
                                          "checkout_rate", "paid_rate"]].copy()
med_table.columns = ["Medium", "Matrículas", "Checkouts", "Pagos", "Check rate", "Paid rate"]
story.append(PageBreak())
story.append(h2("Tabela: top mediums"))
story.append(df_to_table(med_table, max_rows=12))

best_med = A["by_med_known"].sort_values("paid_rate", ascending=False).head(3)
worst_med = A["by_med_known"][A["by_med_known"]["enrollments"] >= 1000].sort_values("paid_rate").head(3)
story.append(SP(8))
story.append(insight(
    f"Top mediums por conversão: "
    + ", ".join(f"<b>{r['utm_medium']}</b> ({fmt_pct(r['paid_rate'])})"
                for _, r in best_med.iterrows())
    + "."))
if len(worst_med) > 0:
    story.append(insight(
        f"Mediums com baixa conversão e alto volume (≥1.000 matr): "
        + ", ".join(f"<b>{r['utm_medium']}</b> ({fmt_pct(r['paid_rate'])}, n={fmt_int(r['enrollments'])})"
                    for _, r in worst_med.iterrows())))

story.append(PageBreak())


# ---- UTM campaign ----
story.append(h1("6. Análise por UTM campaign"))
story.append(p(
    f"O nível de campaign tem alta cardinalidade ({A['by_camp_known'].shape[0]} campaigns com ≥300 matrículas). "
    f"Apresentamos as top 20 por volume e analisamos outliers de conversão."))
story.append(img("04_utm_campaign", width=17))
story.append(caption("Figura 7 — Top 20 campaigns por volume e por conversão"))

camp_table = A["by_camp_known"].head(15)[["utm_campaign", "enrollments", "paid", "paid_rate", "revenue_usd"]].copy()
camp_table.columns = ["Campaign", "Matrículas", "Pagos", "Paid rate", "Revenue (USD)"]
camp_table["Revenue (USD)"] = camp_table["Revenue (USD)"].apply(fmt_usd)
story.append(PageBreak())
story.append(h2("Tabela: top 15 campaigns"))
story.append(df_to_table(camp_table, max_rows=15))

story.append(PageBreak())


# ---- Combos source × medium ----
story.append(h1("7. Combinações UTM source × medium"))
story.append(p(
    "Cruzar source e medium revela onde a sinergia entre fonte e canal cria os melhores "
    "perfis de pagamento. Limiar mínimo: 500 matrículas por combinação."))
story.append(img("05_source_medium_combos", width=16.5))
story.append(caption("Figura 8 — Top 20 combinações source × medium por paid rate"))

sm_table = A["sm_known"].head(15)[["utm_source", "utm_medium", "enrollments", "paid", "paid_rate"]].copy()
sm_table.columns = ["Source", "Medium", "Matrículas", "Pagos", "Paid rate"]
story.append(PageBreak())
story.append(h2("Tabela: top 15 combinações"))
story.append(df_to_table(sm_table, max_rows=15))

story.append(SP(6))
top_combo = A["sm_known"].iloc[0]
story.append(insight(
    f"Melhor combinação: <b>{top_combo['utm_source']} · {top_combo['utm_medium']}</b> "
    f"com {fmt_pct(top_combo['paid_rate'])} de paid rate sobre {fmt_int(top_combo['enrollments'])} matrículas. "
    f"Vale isolar essa fonte/canal pra análise de comportamento — provável referência pra otimização."))

story.append(PageBreak())


# ---- Curso top 20 ----
story.append(h1("8. Análise por curso (top 20)"))
story.append(p(
    "Cada curso tem dinâmicas próprias de demanda e conversão. "
    "Aqui mapeamos os 20 cursos com maior volume de matrículas e como performam nas etapas."))
story.append(img("06_course_top20", width=17))
story.append(caption("Figura 9 — Top 20 cursos por volume e respectivas paid rates"))

course_table = A["top20_c"].head(15)[["course_title", "enrollments", "checkouts", "paid", "checkout_rate", "paid_rate"]].copy()
course_table["course_title"] = course_table["course_title"].astype(str).str.slice(0, 38)
course_table.columns = ["Curso", "Matr", "Check", "Pagos", "Check %", "Paid %"]
story.append(PageBreak())
story.append(h2("Tabela: top 15 cursos por volume"))
story.append(df_to_table(course_table, max_rows=15,
                          col_widths=[6*cm, 2*cm, 2*cm, 2*cm, 2*cm, 2*cm]))

story.append(PageBreak())


# ---- Curso: top check / top paid ----
story.append(h1("9. Cursos por taxas (top)"))
story.append(p(
    "Quando olhamos só por <b>taxa de checkout</b> e <b>taxa de pagamento</b> (independente do volume), "
    "destacamos cursos que têm <i>match produto-mercado</i> forte — usuários se matriculam decididos a comprar."))
story.append(img("06b_course_top_rates", width=17))
story.append(caption("Figura 10 — Top cursos por checkout rate (esq) e paid rate (dir), min 100 matrículas"))

story.append(PageBreak())
story.append(h2("Volume × Conversão — mapa de oportunidades"))
story.append(img("06c_course_scatter", width=15))
story.append(caption(
    "Figura 11 — Quadrante superior-direito = boa conversão + bom volume (manter/escalar). "
    "Superior-esquerdo = boa conversão mas pouco volume (escalar via Ads). "
    "Inferior-direito = volume alto mas baixa conversão (revisar funil/preço)."))

# top by paid rate (smaller volume)
top_paid = A["top20_c_paid"].head(10).copy()
top_paid["title_short"] = top_paid["course_title"].astype(str).str.slice(0, 38)
top_paid_table = top_paid[["title_short", "enrollments", "paid", "paid_rate"]].copy()
top_paid_table.columns = ["Curso (Top paid rate)", "Matr", "Pagos", "Paid rate"]
story.append(PageBreak())
story.append(h2("Top 10 cursos por paid rate (mín 100 matrículas)"))
story.append(df_to_table(top_paid_table, max_rows=10,
                          col_widths=[8.5*cm, 2.3*cm, 2.3*cm, 2.5*cm]))

story.append(PageBreak())


# ---- Geografia: país top 20 ----
story.append(h1("10. Análise geográfica — países"))
story.append(p(
    "Comportamento de funil varia drasticamente por país: poder aquisitivo, moeda, "
    "métodos de pagamento disponíveis e maturidade do mercado afetam cada etapa."))
story.append(img("07_country_top20", width=17))
story.append(caption("Figura 12 — Top 20 países: volume, checkout rate e paid rate lado a lado"))

c_table = A["by_country"].head(15)[["country_name", "enrollments", "checkout_rate", "paid_rate", "revenue_usd"]].copy()
c_table.columns = ["País", "Matrículas", "Check %", "Paid %", "Revenue (USD)"]
c_table["Revenue (USD)"] = c_table["Revenue (USD)"].apply(fmt_usd)
story.append(PageBreak())
story.append(h2("Tabela: top 15 países"))
story.append(df_to_table(c_table, max_rows=15))

best_country = A["by_country"][A["by_country"]["enrollments"] >= 1000].sort_values("paid_rate", ascending=False).head(3)
story.append(SP(6))
story.append(insight(
    f"Top conversão entre países (≥1.000 matr): "
    + ", ".join(f"<b>{r['country_name']}</b> ({fmt_pct(r['paid_rate'])})"
                for _, r in best_country.iterrows()) + "."))

story.append(PageBreak())


# ---- Continente ----
story.append(h1("11. Análise por continente"))
story.append(p(
    "Visão agregada por região continental — útil pra planejamento de localização, "
    "operação de payment providers regionais e estratégia de canal."))
story.append(img("08_continent", width=16.5))
story.append(caption("Figura 13 — Volume por continente (log) + checkout/paid rates"))

cont_table = A["by_cont"][["continent", "enrollments", "checkouts", "paid", "checkout_rate", "paid_rate"]].copy()
cont_table.columns = ["Continente", "Matrículas", "Checkouts", "Pagos", "Check %", "Paid %"]
story.append(SP(6))
story.append(df_to_table(cont_table, max_rows=10))

story.append(PageBreak())


# ---- Sub-região ----
story.append(h1("12. Análise por sub-região"))
story.append(p(
    "Sub-regiões M49 oferecem granularidade entre continente e país. "
    "Diferenças dentro do mesmo continente (ex: Western Europe vs Eastern Europe) são significativas."))
story.append(img("09_subregion", width=17))
story.append(caption("Figura 14 — Volume e paid rate por sub-região (min 200 matrículas)"))

sub_table = A["by_sub_known"].head(12)[["subregion", "enrollments", "paid", "paid_rate", "revenue_usd"]].copy()
sub_table.columns = ["Sub-região", "Matr", "Pagos", "Paid %", "Revenue"]
sub_table["Revenue"] = sub_table["Revenue"].apply(fmt_usd)
story.append(PageBreak())
story.append(df_to_table(sub_table, max_rows=12))

story.append(PageBreak())


# ---- Market tier ----
story.append(h1("13. Market tier (segmentação de prioridade)"))
story.append(p(
    "Tiers <i>core</i> (BR/US/IN), <i>expansion</i> (próximos 20 países por volume) e "
    "<i>exploration-&lt;continente&gt;</i> (resto, separado por continente) "
    "formam o framework interno de priorização de mercado da empresa."))
story.append(img("10_market_tier", width=16.5))
story.append(caption("Figura 15 — Volume e taxas por market tier"))

mt_table = A["by_mt"][["market_tier", "enrollments", "checkout_rate", "paid_rate", "revenue_usd"]].copy()
mt_table.columns = ["Tier", "Matrículas", "Check %", "Paid %", "Revenue"]
mt_table["Revenue"] = mt_table["Revenue"].apply(fmt_usd)
story.append(SP(6))
story.append(df_to_table(mt_table, max_rows=12))

story.append(PageBreak())


# ---- Income tier ----
story.append(h1("14. Income tier (PPP / World Bank)"))
story.append(p(
    "Classificação World Bank simplificada: <i>high</i>, <i>upper_middle</i>, "
    "<i>lower_middle</i>, <i>low</i>. Permite entender se a barreira é preço ou produto."))
story.append(img("11_income_tier", width=16.5))
story.append(caption("Figura 16 — Volume + checkout rate + paid rate por income tier"))

inc_table = A["by_inc"][["income_tier", "enrollments", "checkout_rate", "paid_rate"]].copy()
inc_table.columns = ["Income tier", "Matrículas", "Check %", "Paid %"]
story.append(SP(6))
story.append(df_to_table(inc_table, max_rows=10))

inc_high = A["by_inc"][A["by_inc"]["income_tier"] == "high"]
inc_low = A["by_inc"][A["by_inc"]["income_tier"].isin(["lower_middle", "low"])]
if len(inc_high) and len(inc_low):
    ratio = inc_high.iloc[0]["paid_rate"] / max(inc_low["paid_rate"].mean(), 1e-9)
    story.append(SP(4))
    story.append(insight(
        f"Países <b>high income</b> convertem <b>{ratio:.1f}×</b> mais que "
        f"<b>lower/low income</b>. Indica que <i>willingness to pay</i> é um driver dominante "
        f"— a estratégia de precificação por PPP pode liberar conversão nos tiers mais baixos."))

story.append(PageBreak())


# ---- FX volatility ----
story.append(h1("15. FX volatility tier"))
story.append(p(
    "Volatilidade cambial do país (low/medium/high). Mercados de moeda volátil sofrem "
    "fricção adicional na conversão: preço em USD/BRL flutua, gateways locais têm spreads "
    "diferentes, e há atrito psicológico no checkout."))
story.append(img("13_fx_volatility", width=16.5))
story.append(caption("Figura 17 — Volume + checkout + paid rate por FX tier"))

fx_table = A["by_fx"][["fx_volatility_tier", "enrollments", "checkout_rate", "paid_rate"]].copy()
fx_table.columns = ["FX tier", "Matrículas", "Check %", "Paid %"]
story.append(SP(6))
story.append(df_to_table(fx_table, max_rows=10))

story.append(PageBreak())


# ---- Language family + primary lang ----
story.append(h1("16. Idioma — family e primary language"))
story.append(p(
    "Família linguística (Romance, Germanic, Slavic, Semitic, Sino-Tibetan, etc.) "
    "e idioma principal do país. Útil pra estratégia de localização e tradução de funil."))
story.append(img("12_language_family", width=16.5))
story.append(caption("Figura 18 — Volume e paid rate por language family"))

lf_table = A["by_lang_known"].head(8)[["language_family", "enrollments", "paid", "paid_rate", "revenue_usd"]].copy()
lf_table.columns = ["Family", "Matr", "Pagos", "Paid %", "Revenue"]
lf_table["Revenue"] = lf_table["Revenue"].apply(fmt_usd)
story.append(SP(6))
story.append(df_to_table(lf_table, max_rows=8))

story.append(PageBreak())
story.append(h2("Idioma principal"))
story.append(img("12b_primary_language", width=16.5))
story.append(caption("Figura 19 — Top 12 idiomas principais por checkout/paid rate"))

pl_table = A["by_pl_known"].head(12)[["primary_language", "enrollments", "checkout_rate", "paid_rate"]].copy()
pl_table.columns = ["Idioma", "Matr", "Check %", "Paid %"]
story.append(SP(6))
story.append(df_to_table(pl_table, max_rows=12))

story.append(PageBreak())


# ---- Currency ----
story.append(h1("17. Moeda do país"))
story.append(p(
    "Moeda local da matrícula. Mercados em USD/EUR têm tipicamente conversão acima da média "
    "(menor atrito cambial); mercados em moeda volátil têm gap entre intenção e conclusão."))
story.append(img("24_currency", width=16.5))
story.append(caption("Figura 20 — Top 15 moedas por volume e paid rate"))

cur_table = A["by_curr_known"].head(12)[["currency", "enrollments", "paid", "paid_rate", "revenue_usd"]].copy()
cur_table.columns = ["Currency", "Matr", "Pagos", "Paid %", "Revenue"]
cur_table["Revenue"] = cur_table["Revenue"].apply(fmt_usd)
story.append(SP(6))
story.append(df_to_table(cur_table, max_rows=12))

story.append(PageBreak())


# ---- Provider ----
story.append(h1("18. Provider de pagamento"))
story.append(p(
    "Comparativo entre providers (Stripe US/BR, Pagar.me, dLocal Go, PawaPay, Coda). "
    "Cada provider opera um conjunto de métodos e mercados. "
    "Olhamos volume de tentativas, taxa de sucesso e receita gerada."))
story.append(img("14_provider", width=17))
story.append(caption("Figura 21 — Tentativas, taxa de sucesso e revenue por provider"))

prov_table = A["by_prov_att"][["last_provider", "attempts", "paid", "attempt_to_pay", "revenue_usd"]].copy()
prov_table.columns = ["Provider", "Tentativas", "Pagos", "Sucesso %", "Revenue"]
prov_table["Revenue"] = prov_table["Revenue"].apply(fmt_usd)
story.append(PageBreak())
story.append(df_to_table(prov_table, max_rows=15))

best_p = A["by_prov_att"].sort_values("attempt_to_pay", ascending=False).head(2)
worst_p = A["by_prov_att"][A["by_prov_att"]["attempts"] >= 500].sort_values("attempt_to_pay").head(2)
story.append(SP(6))
story.append(insight(
    f"Providers com melhor sucesso: "
    + ", ".join(f"<b>{r['last_provider']}</b> ({fmt_pct(r['attempt_to_pay'], 1)})"
                for _, r in best_p.iterrows()) + "."))
if len(worst_p) > 0:
    story.append(insight(
        f"Providers com pior sucesso (≥500 tentativas): "
        + ", ".join(f"<b>{r['last_provider']}</b> ({fmt_pct(r['attempt_to_pay'], 1)})"
                    for _, r in worst_p.iterrows())
        + ". Investigar se é problema de UX no gateway ou se o mix de métodos não casa com a audiência."))

story.append(PageBreak())


# ---- Provider × Method ----
story.append(h1("19. Provider × payment method"))
story.append(p(
    "Granular: cada provider opera um leque de métodos (cartão, PIX, boleto, MMO, "
    "transferência bancária, etc.). Aqui o ranking de eficiência por combinação."))
story.append(img("15_provider_method", width=15))
story.append(caption("Figura 22 — Top 25 combinações por taxa de sucesso"))

pm_table = A["top_pm"].head(15)[["last_provider", "last_method", "attempts", "paid", "success_rate"]].copy()
pm_table.columns = ["Provider", "Método", "Tentativas", "Pagos", "Sucesso %"]
story.append(PageBreak())
story.append(df_to_table(pm_table, max_rows=15))

# top 3 success, bottom 3 success
pm_top3 = A["by_pm"][A["by_pm"]["attempts"] >= 200].sort_values("success_rate", ascending=False).head(3)
pm_bot3 = A["by_pm"][A["by_pm"]["attempts"] >= 200].sort_values("success_rate").head(3)
story.append(SP(6))
story.append(insight(
    f"Top 3 combos (≥200 tentativas): "
    + ", ".join(f"<b>{r['last_provider']}/{r['last_method']}</b> ({fmt_pct(r['success_rate'], 1)})"
                for _, r in pm_top3.iterrows()) + "."))
story.append(insight(
    f"Bottom 3 (≥200 tentativas): "
    + ", ".join(f"<b>{r['last_provider']}/{r['last_method']}</b> ({fmt_pct(r['success_rate'], 1)})"
                for _, r in pm_bot3.iterrows())
    + ". STRIPE_US CRYPTO em particular merece desligar — taxa de sucesso negligível."))

story.append(PageBreak())


# ---- Cross-tabs ----
story.append(h1("20. Cross-tabs — paid rate em duas dimensões"))
story.append(p(
    "Heatmaps revelam interações: combinações específicas onde o paid rate é "
    "notavelmente alto ou baixo, sinalizando alavancas e bloqueios."))
story.append(h2("UTM source × continente"))
story.append(img("16_cross_source_continent", width=17))
story.append(caption("Figura 23"))

story.append(PageBreak())
story.append(h2("UTM medium × market tier"))
story.append(img("17_cross_medium_market", width=17))
story.append(caption("Figura 24"))

story.append(PageBreak())
story.append(h2("UTM source × income tier"))
story.append(img("18_cross_source_income", width=17))
story.append(caption("Figura 25"))

story.append(PageBreak())
story.append(h2("Provider × continente"))
story.append(img("19_cross_provider_continent", width=17))
story.append(caption("Figura 26"))

story.append(PageBreak())
story.append(h2("Provider × income tier"))
story.append(img("20_cross_provider_income", width=17))
story.append(caption("Figura 27"))

story.append(PageBreak())


# ---- Time series ----
story.append(h1("21. Evolução temporal"))
story.append(p(
    "Volume de matrículas mensal e paid rate ao longo do tempo. Picos podem coincidir "
    "com campanhas, lançamentos ou sazonalidade educacional."))
story.append(img("21_timeseries", width=17))
story.append(caption("Figura 28 — Matrículas/mês (área) e paid rate (linha verde)"))

story.append(PageBreak())


# ---- Oportunidades ----
story.append(h1("22. Mapa de oportunidades"))
story.append(p(
    "Combinações <b>curso × país × market tier</b> (mínimo 50 matrículas, mín 5 pagos) "
    "categorizadas em dois grupos acionáveis:"))
story.append(img("22_opp_scatter", width=16))
story.append(caption("Figura 29 — Quadrantes de oportunidade. "
                     f"Linhas tracejadas = medianas ({A['median_vol']:.0f} matr, {A['median_pr']:.1f}% paid)"))

story.append(PageBreak())


story.append(h1("23. Grupos pra ESCALAR (alta conversão, baixo volume)"))
story.append(p(
    f"Combinações com paid rate ≥ {A['median_pr']*1.5:.1f}% (1.5× a mediana de "
    f"{A['median_pr']:.1f}%) e volume abaixo de 4× a mediana. "
    "São nichos de match produto-mercado forte com espaço pra crescer — candidatos a investimento em Ads."))

opp_scale = A["opp_scale"].head(20).copy()
opp_scale["course_short"] = opp_scale["course_title"].astype(str).str.slice(0, 30)
sc_table = opp_scale[["course_short", "country_name", "market_tier",
                       "enrollments", "paid", "paid_rate"]].copy()
sc_table.columns = ["Curso", "País", "Tier", "Matr", "Pagos", "Paid %"]
story.append(SP(6))
story.append(df_to_table(sc_table, max_rows=20, col_widths=[5.5*cm, 3.2*cm, 2.3*cm, 1.6*cm, 1.6*cm, 1.8*cm]))

story.append(SP(8))
story.append(action(
    "Para esses nichos: criar campanhas Ads segmentadas (Google Ads, Meta, "
    "TikTok dependendo do país) usando criativos do curso + landing pages localizadas. "
    "Métrica de sucesso: manter paid rate ≥ patamar atual ao 2×/3× o volume."))

story.append(PageBreak())


story.append(h1("24. Grupos pra CORRIGIR (alto volume, baixa conversão)"))
story.append(p(
    f"Combinações com paid rate ≤ {A['median_pr']*0.5:.1f}% (metade da mediana) e "
    "volume ≥ 3× a mediana. São funis quebrados — muito tráfego, pouca conversão. "
    "Diagnóstico: revisar preço, métodos de pagamento ou expectativa criada na origem."))

opp_fix = A["opp_fix"].head(20).copy()
opp_fix["course_short"] = opp_fix["course_title"].astype(str).str.slice(0, 30)
fx_table = opp_fix[["course_short", "country_name", "market_tier",
                     "enrollments", "paid", "paid_rate"]].copy()
fx_table.columns = ["Curso", "País", "Tier", "Matr", "Pagos", "Paid %"]
story.append(SP(6))
story.append(df_to_table(fx_table, max_rows=20, col_widths=[5.5*cm, 3.2*cm, 2.3*cm, 1.6*cm, 1.6*cm, 1.8*cm]))

story.append(SP(8))
story.append(action(
    "Pra esses nichos: 1) testar preço diferenciado por PPP, 2) garantir que o "
    "provider local certo esteja disponível (ex: PIX no BR, M-Pesa no KE), "
    "3) inspecionar a jornada: a UTM origem está prometendo algo que o produto não entrega? "
    "Cada 1pp de paid rate aqui = milhares de USD/mês."))

story.append(PageBreak())


# ---- Ads targets ----
story.append(h1("25. Top targets para Ads (UTM × tier)"))
story.append(p(
    "Combinações <b>source × medium × market_tier</b> com paid rate ≥ 2% e volume ≥ 300. "
    "Esses são os melhores 'segmentos lookalike' pra construir campanhas pagas."))
story.append(img("23_ads_targets", width=16))
story.append(caption("Figura 30 — Top 20 nichos pra ads"))

at_table = A["sm_tier_top"][["utm_source", "utm_medium", "market_tier", "n", "p", "rate"]].copy()
at_table.columns = ["Source", "Medium", "Tier", "Matr", "Pagos", "Paid %"]
story.append(PageBreak())
story.append(df_to_table(at_table, max_rows=20))

story.append(PageBreak())


# ---- Conclusões ----
story.append(h1("26. Conclusões e recomendações"))

story.append(h2("Hierarquia de impacto"))
story.append(p(
    "Em ordem decrescente do potencial de impacto, baseado nos achados:"))

recs = [
    ("Income tier / pricing",
     f"A diferença de paid rate entre high e lower/low income é substancial. "
     f"Implementar pricing por PPP ou bundles localizados pode mover a base mais que qualquer "
     f"campanha de UTM."),
    ("Eficiência de gateway",
     f"Variação de attempt→paid de {A['by_prov_att']['attempt_to_pay'].min()*100:.0f}% até "
     f"{A['by_prov_att']['attempt_to_pay'].max()*100:.0f}% entre providers indica "
     f"oportunidade gigante. Roteamento inteligente por país/método pode lift 5-15pp na taxa "
     f"global de pagamento."),
    ("Escalar nichos high-converters via Ads",
     f"Os {len(A['opp_scale'])} grupos identificados como 'escalar' são alvos prontos pra "
     f"campanhas Ads. Volume baixo + conversão alta = ROI esperado positivo se mantermos o "
     f"perfil de tráfego."),
    ("Diagnosticar funis quebrados",
     f"Os {len(A['opp_fix'])} grupos 'corrigir' merecem deep-dive por país/curso. "
     f"Cada 1pp de melhoria é milhares de USD."),
    ("Tracking UTM",
     f"Hoje {((T['total_enrollments'] - A['by_src_known']['enrollments'].sum())/T['total_enrollments'])*100:.0f}% "
     f"das matrículas estão sem source rastreado. Reforçar instrumentação aumenta "
     f"granularidade pra próxima iteração da análise."),
]
for title, text in recs:
    story.append(h3(title))
    story.append(p(text))

story.append(PageBreak())


story.append(h1("27. Próximos passos sugeridos"))

next_steps = [
    "Validar com produto/marketing: as combinações 'escalar' fazem sentido qualitativamente?",
    "Rodar A/B test de pricing diferenciado em 2-3 países lower_middle de alto volume.",
    "Investigar STRIPE_US CRYPTO (success rate <1%) — desligar ou reforçar.",
    "Aumentar coverage de UTM tracking pra cobrir as ~"
    f"{(1 - A['by_src_known']['enrollments'].sum()/T['total_enrollments'])*100:.0f}% sem rastreamento.",
    "Criar dashboard live no Metabase replicando essas métricas pra acompanhar evolução.",
    "Repetir esta análise mensalmente — comparativo de tendências revelará mais nuances.",
]
for s in next_steps:
    story.append(Paragraph("• " + s, st_body))

story.append(SP(20))
story.append(Paragraph(
    f"<i>Relatório gerado automaticamente a partir de "
    f"<b>marts.enrollment_summary</b>, <b>marts.all_payments_base</b> e "
    f"<b>enrollment.metric_course_enrollment</b>. "
    f"Para reproduzir, rodar: "
    f"<b>python analysis/build_dataset.py && "
    f"python analysis/generate_charts.py && "
    f"python analysis/build_pdf.py</b>.</i>",
    st_kicker))


# =========================================================================
# Build
# =========================================================================
print("Compondo PDF…")
doc = SimpleDocTemplate(
    str(PDF_OUT), pagesize=A4,
    leftMargin=2 * cm, rightMargin=2 * cm,
    topMargin=2 * cm, bottomMargin=2 * cm,
    title="Funil de vendas - elevify-data-platform",
    author="data-platform",
)


def _page_footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#94a3b8"))
    canvas.drawCentredString(A4[0] / 2, 12 * mm, f"Página {doc.page}")
    canvas.restoreState()


doc.build(story, onFirstPage=_page_footer, onLaterPages=_page_footer)
print(f"✓ PDF gerado: {PDF_OUT}  ({PDF_OUT.stat().st_size / 1024:.1f} KB)")
