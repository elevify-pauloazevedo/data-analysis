"""PDF conceitual: ecossistema Google Ads + Analytics + Search Console + UTMs + ICP + user_id.

Pensado pra um cientista de dados entender o que rola por baixo do capô da
máquina de marketing/ads — e como amarrar isso na stack da Elevify.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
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

BASE = Path(__file__).parent
DIAGRAMS = BASE / "ga4_diagrams"
DIAGRAMS.mkdir(exist_ok=True)
PDF = BASE / "ga4_ecosystem_guide.pdf"


# ============================================================================
# Diagrams via matplotlib
# ============================================================================
def make_ecosystem_diagram():
    fig, ax = plt.subplots(figsize=(11, 7))
    ax.set_xlim(0, 100); ax.set_ylim(0, 70)
    ax.axis("off")

    # Boxes (x, y, w, h, label, color)
    boxes = [
        (5, 50, 18, 12, "Google Ads\n(produz cliques)", "#3b82f6"),
        (28, 50, 18, 12, "Search Console\n(busca orgânica)", "#10b981"),
        (51, 50, 18, 12, "Site / App\n(elevify.com)", "#f59e0b"),
        (74, 50, 21, 12, "Backend\n(enrollment, payment)", "#6366f1"),
        (28, 28, 41, 12, "Google Analytics 4\n(coleta eventos)", "#ef4444"),
        (28, 8, 41, 12, "BigQuery\n(analytics_417136445)", "#0ea5e9"),
        (74, 28, 21, 12, "BigQuery raw\n(payment, enrollment)", "#0ea5e9"),
        (74, 8, 21, 12, "marts.*\n(joins + views)", "#1e293b"),
    ]
    for x, y, w, h, label, color in boxes:
        ax.add_patch(mpatches.FancyBboxPatch(
            (x, y), w, h, boxstyle="round,pad=0.5",
            facecolor=color, edgecolor="white", linewidth=2))
        ax.text(x + w/2, y + h/2, label, ha="center", va="center",
                fontsize=10, color="white", fontweight="bold")

    # Arrows
    arrows = [
        ((14, 50), (38, 41)),    # Ads → GA4
        ((37, 50), (40, 41)),    # SC → GA4
        ((60, 50), (50, 41)),    # Site → GA4
        ((84, 50), (84, 41)),    # Backend → BQ raw
        ((49, 29), (49, 21)),    # GA4 → BQ
        ((84, 29), (84, 21)),    # BQ raw → marts
        ((69, 14), (74, 14)),    # GA4 BQ → marts
    ]
    for (x1, y1), (x2, y2) in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748b"))

    ax.set_title("Ecossistema completo: das fontes pro warehouse",
                 fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()
    plt.savefig(DIAGRAMS / "ecosystem.png", dpi=140, bbox_inches="tight")
    plt.close()


def make_campaign_hierarchy():
    fig, ax = plt.subplots(figsize=(11, 6))
    ax.set_xlim(0, 100); ax.set_ylim(0, 60)
    ax.axis("off")

    levels = [
        (50, 50, "MCC / Manager Account\n('Apoia' — conta-mãe)", "#1e293b", 30, 8),
        (50, 38, "Ad Account\n(ex: Elevify - EN)", "#3b82f6", 28, 7),
        (12, 24, "Campaign\nenrollment_pt_br_icp2", "#6366f1", 22, 7),
        (40, 24, "Campaign\nenrollment_en_in_icp3", "#6366f1", 22, 7),
        (72, 24, "Campaign\n...", "#6366f1", 22, 7),
        (5, 8, "Ad Group A\n(keywords)", "#f59e0b", 14, 6),
        (22, 8, "Ad Group B\n(keywords)", "#f59e0b", 14, 6),
        (45, 8, "Ad Group C", "#f59e0b", 14, 6),
        (75, 8, "Ad Group D", "#f59e0b", 14, 6),
    ]
    for x, y, label, color, w, h in levels:
        ax.add_patch(mpatches.FancyBboxPatch(
            (x - w/2, y), w, h, boxstyle="round,pad=0.3",
            facecolor=color, edgecolor="white", linewidth=1.5))
        ax.text(x, y + h/2, label, ha="center", va="center",
                fontsize=9, color="white", fontweight="bold")

    # Linhas verticais
    for (x1, y1, x2, y2) in [
        (50, 50, 50, 45),
        (50, 38, 23, 31), (50, 38, 50, 31), (50, 38, 72, 31),
        (23, 24, 12, 14), (23, 24, 29, 14),
        (50, 24, 52, 14),
        (72, 24, 75, 14),
    ]:
        ax.plot([x1, x2], [y1, y2], color="#64748b", lw=1)

    ax.set_title("Hierarquia Google Ads: MCC → Account → Campaign → Ad group",
                 fontsize=14, fontweight="bold", pad=15)
    plt.tight_layout()
    plt.savefig(DIAGRAMS / "campaign_hierarchy.png", dpi=140, bbox_inches="tight")
    plt.close()


def make_user_identity():
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.set_xlim(0, 100); ax.set_ylim(0, 40)
    ax.axis("off")

    # Lanes
    ax.axhline(28, color="#cbd5e1", linewidth=0.5, linestyle="--")
    ax.axhline(15, color="#cbd5e1", linewidth=0.5, linestyle="--")
    ax.text(2, 33, "Anônimo", ha="left", fontsize=9, color="#64748b", fontstyle="italic")
    ax.text(2, 21, "Login", ha="left", fontsize=9, color="#64748b", fontstyle="italic")
    ax.text(2, 8, "Identificado", ha="left", fontsize=9, color="#64748b", fontstyle="italic")

    steps = [
        (10, 30, "Visita\n(cookie _ga setado)", "#3b82f6"),
        (30, 30, "client_id =\nuser_pseudo_id", "#3b82f6"),
        (52, 18, "Faz login →\ngtag('config', {user_id:X})", "#f59e0b"),
        (75, 18, "GA4 grava\nuser_id no event", "#f59e0b"),
        (50, 6, "BQ events_*\n.user_pseudo_id + .user_id", "#10b981"),
        (78, 6, "Join com\nenrollment_summary.student_id", "#10b981"),
    ]
    for x, y, label, color in steps:
        ax.add_patch(mpatches.FancyBboxPatch(
            (x - 9, y - 3), 18, 6, boxstyle="round,pad=0.3",
            facecolor=color, edgecolor="white", linewidth=1.5))
        ax.text(x, y, label, ha="center", va="center",
                fontsize=8.5, color="white", fontweight="bold")

    arrows = [
        ((19, 30), (21, 30)),
        ((39, 30), (43, 22)),
        ((61, 18), (66, 18)),
        ((52, 15), (52, 9)),
        ((59, 6), (69, 6)),
    ]
    for (x1, y1), (x2, y2) in arrows:
        ax.annotate("", xy=(x2, y2), xytext=(x1, y1),
                    arrowprops=dict(arrowstyle="->", lw=1.5, color="#64748b"))

    ax.set_title("Identidade do usuário: client_id → user_id → backend",
                 fontsize=13, fontweight="bold", pad=15)
    plt.tight_layout()
    plt.savefig(DIAGRAMS / "user_identity.png", dpi=140, bbox_inches="tight")
    plt.close()


def make_utm_anatomy():
    fig, ax = plt.subplots(figsize=(12, 4))
    ax.set_xlim(0, 100); ax.set_ylim(0, 30)
    ax.axis("off")

    url = "https://elevify.com/cursos/google-ai?"
    params = [
        ("utm_source", "google", "fonte do tráfego"),
        ("utm_medium", "cpc", "canal/formato"),
        ("utm_campaign", "enrollment_pt_br_icp2", "campanha"),
        ("utm_content", "anuncio_v3", "qual criativo"),
        ("utm_term", "curso+google+ai", "keyword (cpc)"),
    ]

    ax.text(50, 25, url + "&".join(f"{k}={v}" for k, v, _ in params),
            ha="center", va="center", fontsize=8, fontfamily="monospace",
            color="#1e293b",
            bbox=dict(boxstyle="round", facecolor="#f1f5f9", edgecolor="#cbd5e1"))

    # Legend
    colors_map = ["#3b82f6", "#6366f1", "#f59e0b", "#10b981", "#ef4444"]
    for i, ((k, v, desc), c) in enumerate(zip(params, colors_map)):
        y = 18 - i * 3
        ax.text(15, y, k, ha="right", fontsize=10, fontfamily="monospace",
                fontweight="bold", color=c)
        ax.text(16, y, "=", ha="left", fontsize=10, color="#64748b")
        ax.text(18, y, v, ha="left", fontsize=10, fontfamily="monospace", color="#1e293b")
        ax.text(50, y, f"→ {desc}", ha="left", fontsize=10, color="#64748b", fontstyle="italic")

    ax.set_title("Anatomia de UTMs: 5 parâmetros canônicos",
                 fontsize=13, fontweight="bold", pad=10)
    plt.tight_layout()
    plt.savefig(DIAGRAMS / "utm_anatomy.png", dpi=140, bbox_inches="tight")
    plt.close()


print("Generating diagrams...")
make_ecosystem_diagram()
make_campaign_hierarchy()
make_user_identity()
make_utm_anatomy()
print(f"  → {len(list(DIAGRAMS.glob('*.png')))} PNGs")


# ============================================================================
# Styles
# ============================================================================
styles = getSampleStyleSheet()
st_title = ParagraphStyle("title", parent=styles["Title"], fontSize=28, leading=34,
                          alignment=TA_CENTER, spaceAfter=20, textColor=colors.HexColor("#1e293b"))
st_subtitle = ParagraphStyle("subtitle", parent=styles["Normal"], fontSize=13, leading=18,
                             alignment=TA_CENTER, spaceAfter=16, textColor=colors.HexColor("#475569"))
st_h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=22, leading=26,
                       spaceAfter=14, spaceBefore=8, textColor=colors.HexColor("#1e293b"))
st_h2 = ParagraphStyle("h2", parent=styles["Heading2"], fontSize=15, leading=19,
                       spaceAfter=8, spaceBefore=14, textColor=colors.HexColor("#0f172a"))
st_h3 = ParagraphStyle("h3", parent=styles["Heading3"], fontSize=12, leading=15,
                       spaceAfter=6, spaceBefore=10, textColor=colors.HexColor("#334155"))
st_body = ParagraphStyle("body", parent=styles["Normal"], fontSize=10.5, leading=15,
                         alignment=TA_JUSTIFY, spaceAfter=10)
st_caption = ParagraphStyle("cap", parent=styles["Italic"], fontSize=9, leading=11,
                            textColor=colors.HexColor("#64748b"), spaceAfter=10, alignment=TA_CENTER)
st_callout = ParagraphStyle("callout", parent=styles["Normal"], fontSize=10.5, leading=15,
                            backColor=colors.HexColor("#fef3c7"),
                            borderColor=colors.HexColor("#f59e0b"),
                            borderWidth=0.5, borderPadding=8, spaceAfter=10)
st_tip = ParagraphStyle("tip", parent=styles["Normal"], fontSize=10.5, leading=15,
                        backColor=colors.HexColor("#dbeafe"),
                        borderColor=colors.HexColor("#3b82f6"),
                        borderWidth=0.5, borderPadding=8, spaceAfter=10)
st_code = ParagraphStyle("code", parent=styles["Code"], fontSize=9, leading=12,
                         backColor=colors.HexColor("#1e293b"),
                         textColor=colors.HexColor("#e2e8f0"),
                         borderPadding=8, spaceAfter=10,
                         fontName="Courier")


def img(name, width=15):
    path = DIAGRAMS / f"{name}.png"
    pil = PILImage.open(path)
    aspect = pil.height / pil.width
    pil.close()
    return Image(str(path), width=width*cm, height=width*cm*aspect, hAlign="CENTER")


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


def callout(text):
    return Paragraph(text, st_callout)


def tip(text):
    return Paragraph(text, st_tip)


def code(text):
    # Replace newlines with <br/> for Paragraph
    text_html = text.replace("\n", "<br/>")
    return Paragraph(text_html, st_code)


story = []
SP = lambda h=6: Spacer(1, h*mm)


# ============================================================================
# Cover
# ============================================================================
story.append(Spacer(1, 50*mm))
story.append(Paragraph("O ecossistema<br/>Google Ads / Analytics / Search Console", st_title))
story.append(Paragraph(
    "Guia técnico-conceitual pra Data Science<br/>"
    "(UTMs, ICP, user_id, campanhas — sem marketing speak)",
    st_subtitle))
story.append(SP(30))
story.append(Paragraph(
    f"<i>Gerado em {datetime.now().strftime('%d/%m/%Y')}</i> · "
    "<i>Pensado pra Elevify · DS</i>",
    ParagraphStyle("kicker", parent=st_body, alignment=TA_CENTER, fontSize=9,
                   textColor=colors.HexColor("#64748b"))))
story.append(PageBreak())


# ============================================================================
# 0. Por que este documento existe
# ============================================================================
story.append(h1("0. Por que esse documento"))
story.append(p(
    "Você senta na cadeira de Data Science e a maior parte do tempo está olhando bases, "
    "rodando modelos, escrevendo SQL. Mas o mundo de aquisição (marketing/ads) opera com "
    "um vocabulário e uma plumagem próprios — campanha, ICP, RSA, target ROAS, gclid, UTM, "
    "Quality Score. Cada um desses é um pedaço de um sistema maior que produz <b>dados</b> "
    "que chegam até você no warehouse."))
story.append(p(
    "A intenção aqui não é te transformar em especialista de Ads. É te dar a <b>mapa mental</b> "
    "que falta: o que cada peça faz, como elas se conversam, e onde o dado nasce. "
    "Quando você sabe que <i>aquele 'gclid' na URL é o que costura o clique no Google Ads "
    "à sessão no GA4</i>, você consegue exigir tracking limpo no time de eng, propor análises "
    "que de fato dão valor, e parar de receber pedido de relatório sem entender o contexto."))
story.append(p(
    "<b>Roteiro:</b> começo pelo ecossistema em pé alto. Depois desço em cada peça — Search Console, "
    "Google Ads, GA4 — e os <b>conceitos transversais</b> (UTM, ICP, user_id). No final, "
    "mostro como tudo amarra dentro da Elevify e o que dá pra fazer com isso no nosso stack."))
story.append(PageBreak())


# ============================================================================
# 1. Visão geral do ecossistema
# ============================================================================
story.append(h1("1. Visão geral do ecossistema"))
story.append(p(
    "Existem três produtos Google que importam no ciclo de aquisição:"))
story.append(p(
    "1. <b>Google Search Console (GSC)</b> — diz como o site aparece na busca orgânica do Google "
    "(impressões, cliques, posição, queries que levam ao site).<br/>"
    "2. <b>Google Ads</b> — a máquina paga: você compra cliques/impressões e o Google entrega "
    "tráfego direcionado.<br/>"
    "3. <b>Google Analytics 4 (GA4)</b> — o sistema de medição do que acontece <i>dentro</i> do site "
    "depois que o usuário chega. Eventos, conversões, jornada."))
story.append(p(
    "Os três geram dados que, idealmente, convergem num só lugar pra você responder a única "
    "pergunta que importa: <i>quanto custou pra trazer cada cliente que pagou — e quanto ele "
    "vai me dar de volta?</i>"))
story.append(img("ecosystem", width=16))
story.append(caption("Diagrama 1 — Como os dados fluem: Ads, Search Console e o próprio site "
                     "produzem eventos. GA4 coleta. BigQuery armazena. Marts consomem."))

story.append(SP(8))
story.append(callout(
    "<b>O ponto-chave:</b> sem identidade comum entre essas fontes (user_id, gclid, click_id), "
    "você nunca vai conseguir atribuir uma compra a um clique de Ads com precisão. É isso que "
    "o resto do documento existe pra explicar — como cada peça participa do quebra-cabeça da "
    "identidade."))

story.append(PageBreak())


# ============================================================================
# 2. Google Search Console
# ============================================================================
story.append(h1("2. Google Search Console"))
story.append(p(
    "Quando alguém pesquisa <i>'curso de google ads'</i> no Google, o algoritmo decide quais "
    "10 resultados mostrar entre milhões de páginas indexadas. Search Console é o painel que "
    "te diz como sua propriedade (domínio) está performando nesse ranqueamento. Foco "
    "<b>orgânico</b> — nada a ver com Ads pagos."))

story.append(h2("2.1. As 4 métricas básicas"))
story.append(p(
    "<b>Impressions:</b> quantas vezes uma URL do seu site apareceu numa página de resultado "
    "(SERP) durante o período. Não importa se o user rolou até ver — se ela apareceu, "
    "conta impression.<br/><br/>"
    "<b>Clicks:</b> quantos dos que viram a impression clicaram pra ir pro seu site.<br/><br/>"
    "<b>CTR (click-through rate):</b> clicks / impressions. CTR alto = título/snippet atraente "
    "ou pergunta muito específica.<br/><br/>"
    "<b>Position (média):</b> em qual posição você apareceu, em média. Posição 1 = topo da SERP. "
    "Métrica logarítmica — diferença de 1→3 é gigante, de 7→9 é quase irrelevante "
    "(quase ninguém rola)."))

story.append(h2("2.2. As 4 dimensões"))
story.append(p(
    "<b>Query:</b> a frase pesquisada (<i>'curso de marketing digital'</i>). É a dimensão mais "
    "rica — diz o que o user QUER. Permite descobrir intenção de busca não-óbvia.<br/><br/>"
    "<b>Page:</b> qual URL do seu site apareceu.<br/><br/>"
    "<b>Country:</b> de onde foi a busca.<br/><br/>"
    "<b>Device:</b> mobile/desktop/tablet."))

story.append(h2("2.3. O que dá pra fazer com isso (DS view)"))
story.append(p(
    "1. <b>SEO gap analysis:</b> queries de alto impression × baixo CTR → otimizar título/meta-description.<br/>"
    "2. <b>Identificar oportunidades:</b> queries onde estamos em posição 8-15 e têm volume → "
    "produzir conteúdo otimizado pra subir.<br/>"
    "3. <b>Sazonalidade:</b> queries que crescem antes de janeiro/junho indicam ondas de demanda.<br/>"
    "4. <b>Comparar orgânico vs pago:</b> queries em que aparecemos no Ads E na busca orgânica — "
    "será que estamos pagando por tráfego que já viria de graça?"))

story.append(tip(
    "<b>Pra Elevify:</b> ainda não plugamos o GSC no BigQuery. Quando plugarmos "
    "(via <i>Search Console → Settings → Bulk data export</i>), vamos ter 4 tabelas: "
    "<code>searchdata_site_impression</code>, <code>searchdata_url_impression</code>, e duas variantes "
    "por device/country. Vale priorizar pra confrontar o tráfego pago do Ads."))

story.append(PageBreak())


# ============================================================================
# 3. Google Ads — a máquina
# ============================================================================
story.append(h1("3. Google Ads — a máquina"))

story.append(h2("3.1. Como funciona, em uma linha"))
story.append(p(
    "Você diz <i>'quero aparecer pra quem buscar X, e pago até $Y por clique'</i>. "
    "O Google leiloa cada busca entre você e seus concorrentes em milissegundos, "
    "ranqueia ads por (lance × Quality Score) e mostra os ads vencedores."))

story.append(h2("3.2. Quality Score"))
story.append(p(
    "Métrica interna do Google de 1 a 10 pra cada keyword. Combina três sinais:"))
story.append(p(
    "1. <b>Expected CTR</b> — quão provável é o user clicar no seu ad pra essa keyword.<br/>"
    "2. <b>Ad relevance</b> — quão alinhado é o texto do ad com a keyword.<br/>"
    "3. <b>Landing page experience</b> — quão boa é a página de destino (carregamento, conteúdo relevante, mobile-friendly)."))
story.append(p(
    "Quality Score alto = você paga MENOS por clique e aparece em posições MELHORES. É o "
    "principal lever de otimização — não é só lance, é qualidade."))

story.append(h2("3.3. Modelos de cobrança"))
ad_data = [
    ["Sigla", "Significado", "Quando você paga", "Quando faz sentido"],
    ["CPC", "Cost per Click", "Cada clique no ad", "Default de Search ads"],
    ["CPM", "Cost per Mille (mil impressões)", "1.000 visualizações", "Display/Brand awareness"],
    ["CPA", "Cost per Acquisition", "Cada conversão definida", "Quando você sabe seu CAC alvo"],
    ["ROAS", "Return on Ad Spend (%)", "Não é cobrança, é meta", "Quando rastreia receita por conversion"],
    ["CPV", "Cost per View", "Cada view de vídeo (30s+)", "Vídeo no YouTube"],
]
t = Table(ad_data, colWidths=[2*cm, 4.5*cm, 4*cm, 5.5*cm])
t.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t)
story.append(PageBreak())


story.append(h2("3.4. A hierarquia das contas"))
story.append(p(
    "Tudo no Google Ads vive numa estrutura aninhada. Quando você abre o painel, vê na ordem:"))
story.append(img("campaign_hierarchy", width=16))
story.append(caption("Diagrama 2 — Hierarquia do Google Ads"))
story.append(p(
    "<b>MCC (Manager Account):</b> conta-mãe que gerencia múltiplas Ad Accounts. Tipo "
    "uma org no GitHub. A Elevify tem o MCC <i>'Apoia'</i> com várias contas filhas.<br/><br/>"
    "<b>Ad Account:</b> uma conta de fato (com billing próprio). Geralmente uma por região/idioma "
    "(Elevify - EN, Elevify - Spain, Apoia - Brazil and Portugal).<br/><br/>"
    "<b>Campaign:</b> contêiner de objetivo. Define orçamento diário, lance, geo, idiomas, "
    "horários. Aqui mora o ICP — campanhas tipicamente são nomeadas <i>enrollment_&lt;lang&gt;_&lt;country&gt;_icp&lt;N&gt;</i>.<br/><br/>"
    "<b>Ad Group:</b> agrupa keywords semanticamente próximas + ads correspondentes. "
    "Ex: ad group 'cursos de marketing' com keywords \"curso de marketing digital\", \"curso seo\", "
    "etc., e os anúncios desse tema.<br/><br/>"
    "<b>Ads + Keywords:</b> os atomos. Ads são os textos exibidos. Keywords são os termos de "
    "busca que disparam os ads."))

story.append(h2("3.5. Tipos de campanha"))
story.append(p(
    "<b>Search</b> — ads de texto na SERP do Google. O clássico. <i>Intent puro</i> — o user já tá procurando algo.<br/><br/>"
    "<b>Display</b> — banners no Google Display Network (sites parceiros). <i>Intent baixo</i> — você interrompe o user.<br/><br/>"
    "<b>Performance Max (PMax)</b> — IA do Google escolhe onde mostrar (Search, Display, YouTube, Maps, Gmail) baseado nos seus objetivos. Você dá assets, ele otimiza.<br/><br/>"
    "<b>Demand Gen</b> — antigo Discovery. Aparece em YouTube Shorts, Gmail, Discover. Pra topo-de-funil.<br/><br/>"
    "<b>Shopping</b> — pra e-commerce com catálogo. Aparece com foto + preço.<br/><br/>"
    "<b>Video</b> — YouTube ads (skippable, bumper, in-feed)."))

story.append(tip(
    "<b>Pra Elevify:</b> Search é o pão-com-manteiga (alta intent). PMax é o queridinho mas é "
    "black box — vale rodar como complemento, não como base. Display é caro e converte pouco "
    "pra cursos online."))

story.append(PageBreak())


story.append(h2("3.6. Bidding strategies"))
story.append(p(
    "Como você manda o Google calcular o lance em cada leilão:"))
bid_data = [
    ["Estratégia", "O que faz", "Quando usar"],
    ["Manual CPC", "Você define o lance por keyword", "Início, pouco volume, controle máximo"],
    ["Maximize Clicks", "Gasta o budget pra trazer max cliques", "Quando você quer tráfego, não conv"],
    ["Target CPA", "Mira em um custo por conversão alvo", "Tem ≥30 conv/mês, sabe o CAC alvo"],
    ["Target ROAS", "Mira em receita-por-real-gasto", "E-commerce ou subscription com valor variável"],
    ["Maximize Conversions", "Maximiza nº de conversões dado o budget", "Quando ROAS não importa, só volume"],
    ["Maximize Conv Value", "Maximiza receita total", "Cursos com preços diferentes"],
]
t2 = Table(bid_data, colWidths=[4*cm, 6*cm, 7*cm])
t2.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
    ("TOPPADDING", (0, 0), (-1, -1), 5),
]))
story.append(t2)

story.append(SP(8))
story.append(callout(
    "<b>O loop:</b> bidding inteligente (Target CPA/ROAS) só funciona bem com <b>conversion "
    "tracking de qualidade</b>. Se o Google não sabe quem comprou, ele não consegue otimizar. "
    "Por isso o user_id e UTMs limpos importam tanto."))

story.append(PageBreak())


# ============================================================================
# 4. UTM
# ============================================================================
story.append(h1("4. UTM — o protocolo de attribution"))

story.append(h2("4.1. O que é"))
story.append(p(
    "UTM (Urchin Tracking Module — herança da Urchin, empresa que o Google comprou pra criar "
    "o GA original) é uma convenção pra <b>anexar metadata à URL</b>. Quando o user clica num "
    "link com UTM, a metadata vem junto e o GA4 (ou qualquer ferramenta de analytics) consegue "
    "saber de onde veio."))
story.append(img("utm_anatomy", width=16))
story.append(caption("Diagrama 3 — Os 5 parâmetros UTM canônicos"))

story.append(h2("4.2. Os 5 parâmetros (em ordem de importância)"))
story.append(p(
    "<b>utm_source</b> — DE ONDE veio. Obrigatório. Exemplos: <i>google</i>, <i>bing</i>, "
    "<i>chatgpt.com</i>, <i>facebook</i>, <i>email</i>, <i>whatsapp</i>. É a fonte.<br/><br/>"
    "<b>utm_medium</b> — QUAL CANAL/FORMATO. Obrigatório. Exemplos: <i>cpc</i> (pago), "
    "<i>organic</i> (busca natural), <i>email</i>, <i>social</i>, <i>referral</i>, <i>display</i>.<br/><br/>"
    "<b>utm_campaign</b> — QUAL CAMPANHA. Obrigatório (na prática). É onde mora o ICP, idioma, "
    "região. Convenção da Elevify: <i>enrollment_&lt;lang&gt;_&lt;country&gt;_icp&lt;N&gt;</i>.<br/><br/>"
    "<b>utm_content</b> — QUAL VARIAÇÃO do criativo (pra A/B testing). Opcional. Ex: "
    "<i>anuncio_v3</i>, <i>banner_blue</i>.<br/><br/>"
    "<b>utm_term</b> — QUAL KEYWORD (em search ads pagos). Opcional. Ex: "
    "<i>curso+google+ads</i>."))

story.append(h2("4.3. Boas práticas que evitam dor de cabeça"))
story.append(p(
    "1. <b>Sempre lowercase.</b> <i>google</i> e <i>Google</i> são valores diferentes em qualquer "
    "tool. Padronize via auto-tagging ou regras no GTM.<br/>"
    "2. <b>Sem espaços</b> — use underscore ou hífen. Espaço vira <i>%20</i> e quebra.<br/>"
    "3. <b>Convenção firme de naming.</b> Tipo <i>{vertical}_{lang}_{geo}_{icp}_{v#}</i>. Documentar e revisar.<br/>"
    "4. <b>Não duplique.</b> Source = onde clicou, Medium = como veio. Não meter campanha em source.<br/>"
    "5. <b>Use <a href='https://ga-dev-tools.google/campaign-url-builder/'>UTM Builder</a></b> pra gerar — não digite UTM à mão (typos)."))

story.append(h2("4.4. Auto-tagging do Google Ads (o que parece mágica)"))
story.append(p(
    "Se você liga o GA4 com Google Ads via account linking, o Ads <b>preenche automaticamente</b> "
    "utm_source, utm_medium e gclid em todos os ads. Você nem precisa colocar UTMs nas URLs — "
    "ele faz por você. Daí no GA4 aparece <i>source=google, medium=cpc</i>. <br/><br/>"
    "<b>gclid</b> = Google Click ID, código único de cada clique. É o que permite Google Ads "
    "<i>importar</i> de volta a conversão (quando GA4 → Ads link tá rodando) e otimizar bids "
    "via Target CPA/ROAS."))

story.append(PageBreak())


# ============================================================================
# 5. ICP
# ============================================================================
story.append(h1("5. ICP — Ideal Customer Profile"))

story.append(h2("5.1. Conceito"))
story.append(p(
    "ICP é <b>uma definição operacional do tipo de cliente que mais gera valor pra você</b>. "
    "Não é uma persona genérica (\"o João, 30 anos, casado, gosta de viagens\"). É um conjunto "
    "de filtros que define <i>quem você quer atrair</i> com aquela campanha, baseado em dados "
    "do que já converte."))
story.append(p(
    "<b>ICP1</b>, <b>ICP2</b>, etc. são <i>segmentos</i> dentro do seu mercado total. "
    "ICP1 pode ser \"estudantes universitários, 18-25, busca curso prático de programação, "
    "dispostos a pagar até R$200\". ICP2 pode ser \"profissionais 25-35 querendo upskill em "
    "ferramentas como Excel/PowerBI, dispostos a pagar R$500\"."))

story.append(h2("5.2. Persona vs ICP — a diferença sutil"))
story.append(p(
    "Persona é uma <b>caracterização narrativa</b> de quem é o cliente. Útil pra design, copy, "
    "experiência. Mas geralmente é construída em workshops de marketing, mais opinião que dado.<br/><br/>"
    "ICP é uma <b>condição binária ou faixa numérica</b> aplicável aos dados que você tem. "
    "É feito pra ser executável em targeting de Ads, em SQL no warehouse, em filtros de email."))
story.append(p(
    "<i>Exemplo:</i> Persona = \"O Lucas, jovem profissional curioso\". "
    "ICP1 = \"idade 25-35 AND país in (BR, PT, AR) AND páginas visitadas ≥ 3 AND course_visited "
    "in (marketing, design) AND not_converted_yet\"."))

story.append(h2("5.3. Como gerar ICP a partir de dados (cabeça de DS)"))
story.append(p(
    "1. <b>Cohort dos que pagaram nos últimos N meses.</b><br/>"
    "2. Caracteriza essa cohort em ~10 dimensões: idade (se tiver), país, idioma, "
    "device, primeiro ponto de contato, tempo até converter, valor pago.<br/>"
    "3. Roda clustering (k-means, hierarchical) pra ver se eclodem grupos naturais.<br/>"
    "4. Pra cada cluster, escreve uma definição em SQL — esse vira o ICP.<br/>"
    "5. Aplica essa definição como audience customizada no Google Ads."))

story.append(tip(
    "<b>Pra Elevify:</b> as campanhas hoje são nomeadas <i>enrollment_pt_br_icp2</i>, "
    "<i>enrollment_en_in_icp3</i> — sugere que já existe um ICP1/2/3/4 definido em algum lugar. "
    "Vale entender com o time de marketing (Bernardo, Cesar?) o que cada ICP representa hoje "
    "— e propor um refinamento baseado nos clusters do que está pagando de fato."))

story.append(PageBreak())


# ============================================================================
# 6. GA4 — Google Analytics 4
# ============================================================================
story.append(h1("6. Google Analytics 4 (GA4)"))

story.append(h2("6.1. A grande virada conceitual"))
story.append(p(
    "GA4 substituiu o Universal Analytics em julho/2023. A mudança fundamental: o modelo "
    "de dados deixou de ser <b>session-based</b> (cada sessão era a unidade) e virou "
    "<b>event-based</b> (cada interação é um evento independente)."))
story.append(p(
    "Por que isso importa: no Universal, métricas como bounce rate dependiam de sessões. "
    "Em GA4, tudo é evento. Sessão vira derivada de eventos (ga_session_id). É mais flexível "
    "mas exige mais pensamento — você define o que conta como o quê."))

story.append(h2("6.2. Modelo de dados (o que tem dentro de um evento)"))
story.append(p(
    "Cada event_name (ex: <i>page_view</i>, <i>sign_up</i>, <i>purchase_course</i>) carrega:"))
story.append(p(
    "1. <b>event_timestamp</b> — quando rolou (microseconds desde epoch)<br/>"
    "2. <b>user_pseudo_id</b> — cookie do GA4 (identidade anônima, dura ~2 anos no browser)<br/>"
    "3. <b>user_id</b> — ID custom de aplicação (preenchido pelo dev no login)<br/>"
    "4. <b>event_params</b> — array de key/value (page_location, page_title, "
    "engagement_time_msec, custom params)<br/>"
    "5. <b>user_properties</b> — array de atributos do user (idioma, idade declarada, etc.)<br/>"
    "6. <b>device</b> — category, OS, browser<br/>"
    "7. <b>geo</b> — country, region, city<br/>"
    "8. <b>traffic_source</b> — source/medium/campaign da primeira visita<br/>"
    "9. <b>session_traffic_source_last_click</b> — source/medium/campaign da sessão atual<br/>"
    "10. <b>items, ecommerce</b> — pra eventos de compra"))

story.append(h2("6.3. Sessions, como GA4 calcula"))
story.append(p(
    "Quando o user abre uma aba, GA4 dispara <i>session_start</i> e cria um <i>ga_session_id</i> "
    "(timestamp em segundos). Esse ID vai junto em todo evento até a sessão expirar (30 min de "
    "inatividade ou meia-noite na timezone da property — default configurável)."))
story.append(p(
    "Pra contar sessões únicas no BQ: <i>COUNT DISTINCT (user_pseudo_id, ga_session_id)</i>. "
    "Mas atenção: o ga_session_id pode <b>colidir entre users</b> (são timestamps locais). "
    "Sempre combinar com user_pseudo_id."))

story.append(h2("6.4. Key events (antigos 'conversions')"))
story.append(p(
    "GA4 renomeou <i>conversions</i> pra <i>key events</i> em março/2024. Você marca certos "
    "events como key (no admin do GA4), e GA4 conta eles como métricas de sucesso. Padrões "
    "típicos pra educação: <i>sign_up</i>, <i>begin_checkout</i>, <i>purchase_course</i>, "
    "<i>add_payment_info</i>."))

story.append(h2("6.5. Enhanced measurement (o que GA4 mede automaticamente)"))
story.append(p(
    "Liga isso no admin uma vez e GA4 captura sem código:"))
story.append(p(
    "1. <b>page_view</b> — toda mudança de URL<br/>"
    "2. <b>scroll</b> — quando o user rola até 90% da página<br/>"
    "3. <b>click</b> em outbound links<br/>"
    "4. <b>site_search</b> — quando há query string com 'q='<br/>"
    "5. <b>video_start / progress / complete</b> — pra YouTube embeddado<br/>"
    "6. <b>file_download</b> — pra extensões comuns (pdf, zip, etc.)"))

story.append(h2("6.6. BigQuery Export — o que você ganha"))
story.append(p(
    "Quando você liga GA4 → BQ (no admin, BigQuery Links), o GA4 cria um dataset "
    "<code>analytics_&lt;property_id&gt;</code> e exporta <b>todos os events crus</b>:"))
story.append(p(
    "• <b>events_YYYYMMDD</b> — tabela por dia, todos os events (com nested arrays)<br/>"
    "• <b>events_intraday_YYYYMMDD</b> — streaming opcional ($0.05/GB), atualiza em ~10min<br/>"
    "• <b>pseudonymous_users_YYYYMMDD</b> — agregação por user_pseudo_id"))
story.append(p(
    "<b>Limitação importante:</b> só forward — não tem backfill. Se você linkou hoje, dados "
    "vêm de hoje em diante. Histórico só agregado via Data API (que é o que travou no "
    "Workspace OAuth)."))

story.append(PageBreak())


# ============================================================================
# 7. user_id — a costura final
# ============================================================================
story.append(h1("7. user_id no login — a costura entre GA4 e backend"))

story.append(h2("7.1. O problema"))
story.append(p(
    "GA4 identifica usuários por <b>user_pseudo_id</b> (cookie _ga). É anônimo, browser-specific, "
    "se o user troca de browser/device, vira <i>outro user</i> pra ele. Você não consegue "
    "saber que o user X que pagou ontem é o mesmo que viu 10 páginas anteontem em outro "
    "dispositivo."))
story.append(p(
    "Solução: depois que o user faz login, o front diz pro GA4 <i>'esse browser agora "
    "representa o user identificado X'</i>. Esse X tem que ser o mesmo ID que mora no seu "
    "backend (em <i>authentication.account.id</i>, no nosso caso)."))

story.append(img("user_identity", width=16))
story.append(caption("Diagrama 4 — Fluxo de identidade: cookie anônimo → user_id → join com backend"))

story.append(h2("7.2. Como implementar (uma linha de código)"))
story.append(p(
    "Depois do login bem-sucedido, o front roda:"))
story.append(code(
    "// JavaScript no front, após login OK\n"
    "gtag('config', 'G-XXXXXXXXXX', {\n"
    "  user_id: '<account_id_do_backend>'\n"
    "});"))
story.append(p(
    "É só isso. A partir desse momento, todos os events dessa sessão (e futuras quando o user "
    "estiver logado) vão ter <code>user_id</code> populado. No BQ, esse campo aparece direto "
    "como <code>user_id</code> na tabela events_*."))

story.append(h2("7.3. O que isso desbloqueia"))
story.append(p(
    "1. <b>Cross-device tracking:</b> o mesmo user_id em mobile e desktop vira o mesmo "
    "usuário no GA4. Funil cross-device deixa de ser ficção.<br/><br/>"
    "2. <b>Join trivial com backend:</b><br/>"))
story.append(code(
    "SELECT\n"
    "  e.event_name, e.geo.country,\n"
    "  s.is_paid, s.course_title\n"
    "FROM `...analytics_417136445.events_*` e\n"
    "JOIN `...marts.enrollment_summary` s\n"
    "  ON e.user_id = s.student_id"))
story.append(p(
    "3. <b>LTV real:</b> pra cada user_id, soma de purchase events ao longo do tempo. "
    "Sem isso, LTV é heurística.<br/><br/>"
    "4. <b>Audiência customizada no Google Ads:</b> exporta lista de user_ids que fizeram "
    "sign_up mas não compraram → vira audience de remarketing."))

story.append(h2("7.4. Pegadinhas (LGPD/GDPR)"))
story.append(p(
    "1. <b>user_id NÃO pode ser PII</b> (não use email, CPF). Sempre o UUID interno da sua "
    "auth.<br/>"
    "2. <b>Consent matters:</b> só envie user_id se o user aceitou o consent banner. "
    "Cookie consent ≠ analytics consent.<br/>"
    "3. <b>Não dá backfill</b> — começa contado a partir do dia que o front implementar. "
    "Históricos ficam órfãos."))

story.append(callout(
    "<b>Pra Elevify:</b> hoje 0% dos events têm user_id (analisei 1.7M events em 3 dias). "
    "Esse é provavelmente o item de maior impacto pra DS — destrava atribuição, retenção "
    "real, LTV por canal, e várias outras análises. Vale uma PR específica no front com isso."))

story.append(PageBreak())


# ============================================================================
# 8. Como tudo se conecta: a integração
# ============================================================================
story.append(h1("8. As integrações — o ecossistema na prática"))

story.append(h2("8.1. GA4 ↔ Google Ads"))
story.append(p(
    "Quando você liga as duas no admin do GA4 (<i>Admin → Product Links → Google Ads Links</i>):"))
story.append(p(
    "1. <b>Conversions importadas:</b> os 'key events' do GA4 viram conversões no Ads — "
    "permitem Target CPA, Target ROAS, etc. Sem isso, o Ads otimiza no escuro.<br/><br/>"
    "2. <b>Audiences:</b> qualquer audiência criada no GA4 (\"users que viram página X\") "
    "fica disponível como targeting no Ads.<br/><br/>"
    "3. <b>Google Ads data no GA4:</b> impressions, clicks, custo aparecem dentro do GA4 — "
    "permitindo calcular ROAS por canal no próprio GA4.<br/><br/>"
    "4. <b>Auto-tagging:</b> ativado por default — anúncios saem com gclid + UTM auto-preenchido."))

story.append(h2("8.2. GA4 ↔ Search Console"))
story.append(p(
    "Link mais limitado. Quando ligado:"))
story.append(p(
    "1. Dados de search aparecem em <i>Acquisition → Search Console reports</i> dentro do GA4.<br/>"
    "2. Permite cruzar queries de busca com comportamento no site (sessões, conversões).<br/>"
    "3. NÃO substitui o GSC nativo — é só um spell window do GSC dentro do GA4."))

story.append(h2("8.3. Google Ads ↔ Search Console"))
story.append(p(
    "Link interessante: mostra <i>'paid &amp; organic'</i> report — pra mesma query, "
    "quanto veio de Ads vs orgânico. Útil pra responder \"estou pagando por tráfego "
    "que viria de graça?\""))

story.append(h2("8.4. O fluxo idealizado"))
story.append(p(
    "1. <b>Pessoa pesquisa</b> \"curso de google ads\" → Search Console registra a impression.<br/>"
    "2. <b>Vê dois resultados</b>: nosso ad pago (Google Ads) + nosso resultado orgânico (GSC).<br/>"
    "3. <b>Clica no ad</b> → Google Ads cobra CPC + dispara gclid pra URL.<br/>"
    "4. <b>Chega na landing</b> elevify.com/?gclid=ABC...&utm_source=google&utm_medium=cpc&utm_campaign=enrollment_pt_br_icp2.<br/>"
    "5. <b>GA4 captura</b> a sessão, registra utm_*, vincula gclid à user_pseudo_id.<br/>"
    "6. <b>User faz sign_up</b> — GA4 registra evento. Backend cria account_id.<br/>"
    "7. <b>Front chama gtag setUserId</b> com account_id.<br/>"
    "8. <b>User faz purchase</b> — GA4 registra purchase_course com valor.<br/>"
    "9. <b>GA4 → Google Ads</b>: conversão exportada de volta via gclid, alimenta otimização.<br/>"
    "10. <b>GA4 → BQ</b>: tudo isso vira row em <code>events_YYYYMMDD</code>.<br/>"
    "11. <b>DS no BQ</b>: junta com <code>marts.enrollment_summary</code> via user_id, "
    "calcula CAC por campaign, LTV por ICP, etc."))

story.append(callout(
    "Steps 1-3 e 9 são <b>Google domain</b>. Steps 4-8 e 10-11 são <b>Elevify domain</b>. "
    "O que une os dois é: (a) gclid, (b) utm_*, (c) user_id. Faltando qualquer um, a corrente quebra."))

story.append(PageBreak())


# ============================================================================
# 9. Anatomia de uma campanha (passo a passo)
# ============================================================================
story.append(h1("9. Anatomia de uma campanha — passo a passo"))

story.append(p(
    "Cenário hipotético: queremos escalar matrículas pago pro <b>ICP 2</b> "
    "(profissionais 25-35 querendo upskill em ferramentas digitais) no <b>Brasil</b>."))

story.append(h3("Passo 1: Definir objetivo + KPI"))
story.append(p(
    "Objetivo: <i>maximizar matrículas pagas com CAC ≤ R$50</i>. KPI: cost-per-purchase. "
    "Métrica de feedback: CAC realizado em janela de 7d (não 30d, pois ciclo de compra é curto)."))

story.append(h3("Passo 2: Escolher campaign type"))
story.append(p(
    "Search ads — porque o user tá ativamente buscando (alta intent). "
    "PMax como complemento se houver budget extra."))

story.append(h3("Passo 3: Estruturar ad groups"))
story.append(p(
    "Cada ad group = um tema semântico. Pra cursos de ferramentas digitais:"))
story.append(p(
    "• AG-marketing: keywords \"curso marketing digital\", \"curso de marketing\", \"aula marketing\"<br/>"
    "• AG-design: \"curso photoshop\", \"curso figma\", \"aula design grafico\"<br/>"
    "• AG-dados: \"curso powerbi\", \"curso excel avançado\", \"curso sql\"<br/>"
    "• AG-ai: \"curso chatgpt\", \"curso ia\", \"prompt engineering\"<br/><br/>"
    "Cada AG tem ads próprios alinhados ao tema, e landing page que casa."))

story.append(h3("Passo 4: Keywords + match types"))
story.append(p(
    "<b>Exact match</b> [curso marketing digital] — só dispara em buscas idênticas.<br/>"
    "<b>Phrase match</b> \"curso marketing digital\" — dispara em queries que contém a frase.<br/>"
    "<b>Broad match</b> curso marketing digital — Google interpreta intenção (mais barulho, mais alcance).<br/><br/>"
    "Best practice: começar com exact + phrase pra controle, expandir pra broad com Target CPA quando o tracking estiver maduro."))

story.append(h3("Passo 5: Criativos (Responsive Search Ads — RSA)"))
story.append(p(
    "RSA é o formato moderno: você fornece 15 headlines + 4 descriptions, e o Google testa "
    "automaticamente combinações. Headlines de 30 chars cada, descriptions de 90."))
story.append(code(
    "Headlines (15):\n"
    "  - Curso de Marketing Digital Online\n"
    "  - Aprenda Marketing em 30 Dias\n"
    "  - Certificado Profissional\n"
    "  - Matricule-se Hoje · R$197/mês\n"
    "  - +50.000 alunos\n"
    "  ... (até 15)\n\n"
    "Descriptions (4):\n"
    "  - Curso 100% online com mentoria semanal. Conteúdo prático.\n"
    "  - Comece hoje. 7 dias grátis. Cancele quando quiser.\n"
    "  ..."))

story.append(h3("Passo 6: Bidding"))
story.append(p(
    "Início (sem conversões): Manual CPC com lance ~R$2-5.<br/>"
    "Após 30 conv/mês: Target CPA = R$50.<br/>"
    "Após 90 conv/mês com valor variável: Target ROAS = 200%."))

story.append(h3("Passo 7: Conversion goals"))
story.append(p(
    "No GA4 → Admin → Conversions, marcar <i>purchase_course</i> e <i>begin_checkout</i> como "
    "key events. No Google Ads, importar essas conversions via link com GA4. Atribuir valor "
    "monetário (importante pra Target ROAS)."))

story.append(h3("Passo 8: UTMs / auto-tagging"))
story.append(p(
    "Garantir <i>auto-tagging</i> ligado (default). Verificar que landing pages preservam "
    "gclid no JS pra cookie ser setado. Adicionar UTMs custom se precisar diferenciar criativos: "
    "<code>?utm_content=ad_v3_blue_cta</code>."))

story.append(h3("Passo 9: Launch + observação"))
story.append(p(
    "Budget conservador (R$50/dia) por 14 dias. Watchlist:"))
story.append(p(
    "• Impressions chegando? Se zero, lance baixo ou keywords sem volume.<br/>"
    "• CTR ≥ 5%? Se não, criativos fracos.<br/>"
    "• CPC dentro do esperado? Se alto, Quality Score baixo (revisar landing).<br/>"
    "• Conversion rate da landing ≥ 2%? Se não, página não bate com promessa do ad."))

story.append(h3("Passo 10: Iteração"))
story.append(p(
    "Toda semana, ciclo de:"))
story.append(p(
    "• <b>Pausar</b> keywords que gastaram mais que 2× o CAC sem conversão.<br/>"
    "• <b>Aumentar lance</b> em keywords com CAC < alvo e impression share &lt; 80%.<br/>"
    "• <b>Adicionar negative keywords</b> (queries que dispararam mas claramente não convertem — "
    "ex: \"grátis\", \"como fazer\").<br/>"
    "• <b>Rotacionar criativos</b> — RSA já faz isso, mas você revisita o pool de assets."))

story.append(tip(
    "<b>O loop virtuoso:</b> bidding inteligente precisa de conversion data limpo → "
    "conversion data limpo precisa de UTMs + gclid + user_id corretos → tracking correto "
    "precisa de implementação cuidadosa no front + GA4 admin bem configurado. "
    "Quebra qualquer elo e a otimização do Google vira chute."))

story.append(PageBreak())


# ============================================================================
# 10. Aplicação na Elevify
# ============================================================================
story.append(h1("10. Como tudo isso vira valor pra Elevify"))

story.append(h2("10.1. O estado atual"))
story.append(p(
    "✅ GA4 → BigQuery: <b>linkado</b> (forward-only, sem backfill ainda).<br/>"
    "🟡 Google Ads → BQ: <b>em progresso</b> via BQ Data Transfer Service (bloqueado por "
    "permissão Admin no Ads).<br/>"
    "🔴 Search Console → BQ: <b>não linkado</b>.<br/>"
    "🔴 user_id no GA4: <b>0% preenchido</b> — front não envia.<br/>"
    "🟡 UTMs do Google Ads: <b>auto-tagging ativo</b>, mas 50% das sessões "
    "ainda chegam como (direct) — perda de attribution."))

story.append(h2("10.2. O que dá pra fazer já hoje"))
story.append(p(
    "1. <b>Análise de funil GA4 puro</b> (já fiz — 23 páginas, [analysis/ga4_analysis.pdf]). "
    "Volumetria, source distribution, sign_up por curso/auth_method, conversion stages.<br/>"
    "2. <b>Identificar bots</b> (Singapore, 167k events / 84 users).<br/>"
    "3. <b>Comparar BQ × GA4 dashboard</b> — ver a magnitude do modeling do GA4.<br/>"
    "4. <b>Heurística de atribuição</b>: cruzar enrollment_summary com GA4 events por "
    "timestamp + country (não é preciso, mas dá pra estimar)."))

story.append(h2("10.3. O que se destrava em sequência"))
story.append(p(
    "<b>Quando o Admin no Google Ads for liberado:</b><br/>"
    "→ BQ DTS completa, temos spend + impressions + clicks por campaign em BQ.<br/>"
    "→ Posso calcular CAC, ROAS por campaign/ad_group.<br/>"
    "→ Cruzar com purchase_course events do GA4: CAC real por curso/ICP."))
story.append(p(
    "<b>Quando o front implementar setUserId:</b><br/>"
    "→ Join GA4 events × enrollment_summary fica trivial.<br/>"
    "→ Atribuição multi-touch sem heurística (vejo todos os touchpoints de cada paid user).<br/>"
    "→ LTV por canal de aquisição vira métrica real.<br/>"
    "→ Audiência de remarketing no Ads (\"users que fizeram sign_up mas não compraram em 14d\")."))
story.append(p(
    "<b>Quando o Search Console for linkado:</b><br/>"
    "→ Vejo se há queries onde estamos pagando E aparecendo organicamente "
    "(canibalização de spend).<br/>"
    "→ Mapear queries de alta posição com baixo CTR — oportunidades de otimização gratuita."))

story.append(h2("10.4. Arquitetura final esperada"))
story.append(p(
    "No warehouse, depois que tudo estiver plugado:"))
story.append(code(
    "raw.ga4_events_*        ← GA4 export\n"
    "raw.google_ads_*        ← BQ DTS export (Ads)\n"
    "raw.search_console_*    ← Search Console export\n"
    "raw.payment_*           ← MySQL sync (já temos)\n"
    "raw.enrollment_*        ← MySQL sync (já temos)\n"
    "\n"
    "analytics.ga4_sessions       ← agg de events em sessões\n"
    "analytics.ga4_users          ← agg por user_pseudo_id + user_id\n"
    "analytics.ads_performance    ← cost, clicks por campaign/day\n"
    "\n"
    "marts.attribution_journey    ← cada paid user × touchpoints\n"
    "marts.channel_cac_ltv        ← CAC + LTV por source/medium/campaign\n"
    "marts.icp_performance        ← conversão e revenue por ICP"))

story.append(h2("10.5. Próximos passos sugeridos (em ordem)"))
story.append(p(
    "1. <b>Solicitar Admin no Google Ads</b> pra paulo.junior — destrava BQ DTS.<br/>"
    "2. <b>PR no front pra setUserId</b> em pontos de login — sem isso nada cross-source funciona direito.<br/>"
    "3. <b>Plugar Search Console</b> — é tão simples quanto o GA4 (Settings → Bulk export).<br/>"
    "4. <b>Construir <code>marts.ga4_sessions</code></b> — agg pronto pra Metabase.<br/>"
    "5. <b>Backfill agregado GA4 via Data API</b> (quando OAuth Workspace for liberado) — recupera Janeiro a Maio.<br/>"
    "6. <b>Plataforma de experimentação</b> (GrowthBook) — começar a testar variações de campanha de forma rigorosa."))

story.append(PageBreak())


# ============================================================================
# 11. Glossário
# ============================================================================
story.append(h1("11. Glossário"))

gloss = [
    ("CAC", "Customer Acquisition Cost. Quanto você gastou em ads pra trazer 1 cliente pagante."),
    ("CTR", "Click-Through Rate. Cliques / Impressões. Mede atração."),
    ("CPC", "Cost Per Click. Quanto custou cada clique."),
    ("CPM", "Cost Per Mille. Custo por 1000 impressões."),
    ("CPA", "Cost Per Acquisition. Sinônimo de CAC, mais usado em ads."),
    ("ROAS", "Return On Ad Spend. Receita / Spend. Idealmente >100%."),
    ("LTV", "Lifetime Value. Quanto cada cliente gera no total ao longo da relação."),
    ("RSA", "Responsive Search Ad. Ad que mistura headlines/descriptions automaticamente."),
    ("MCC", "My Client Center / Manager Account. Conta-mãe no Ads."),
    ("Quality Score", "Nota 1-10 do Google pra cada keyword. Afeta CPC e posição."),
    ("Impression Share", "% das impressions disponíveis que você capturou. Baixo = espaço pra crescer."),
    ("SERP", "Search Engine Results Page. Página de resultados do Google."),
    ("SEO", "Search Engine Optimization. Trabalho pra subir em busca orgânica."),
    ("SEM", "Search Engine Marketing. Inclui SEO + ads pagos (SEA)."),
    ("Bid", "Lance. Quanto você se dispõe a pagar por evento (clique/impressão)."),
    ("Budget", "Orçamento diário ou mensal da campaign."),
    ("Match type", "Como Google interpreta a keyword (exact, phrase, broad)."),
    ("Negative keyword", "Palavra que IMPEDE seu ad de aparecer (ex: 'grátis')."),
    ("gclid", "Google Click ID. Token único de cada clique de Ads. Costura ad → GA4."),
    ("fbclid", "Mesmo conceito, mas pra Meta (Facebook/Instagram)."),
    ("Auto-tagging", "Google Ads preenche UTMs e gclid automaticamente nas URLs."),
    ("Event", "Em GA4, qualquer interação rastreada (page_view, click, sign_up)."),
    ("Key event", "Event marcado como 'conversion' no GA4."),
    ("user_pseudo_id", "ID anônimo do GA4, baseado em cookie. Browser-specific."),
    ("user_id", "ID custom do app, setado pelo dev no login. Identidade real."),
    ("Session", "Conjunto de eventos de um user delimitado por 30min de inatividade ou meia-noite."),
    ("Bounce rate", "% de sessões com 1 evento só. Em GA4: 1 - engagement_rate."),
    ("Engagement rate", "% de sessões com ≥10s ou ≥2 pageviews ou ≥1 key event."),
    ("Attribution model", "Como o GA4 atribui crédito a touchpoints (last click, data-driven, etc.)."),
    ("Audience", "Segmento de users definido por regras (visitou X, comprou Y)."),
    ("Funnel", "Sequência de eventos esperados (page_view → sign_up → purchase)."),
    ("Conversion rate", "% que completou o funil até o evento alvo."),
]
gloss_data = [["Termo", "O que é"]] + gloss
t3 = Table(gloss_data, colWidths=[3.5*cm, 13*cm])
t3.setStyle(TableStyle([
    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1e293b")),
    ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
    ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ("FONTSIZE", (0, 0), (-1, -1), 9),
    ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ("ALIGN", (0, 0), (0, -1), "LEFT"),
    ("FONTNAME", (0, 1), (0, -1), "Courier-Bold"),
    ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
    ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#cbd5e1")),
    ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ("TOPPADDING", (0, 0), (-1, -1), 4),
]))
story.append(t3)

story.append(PageBreak())


# ============================================================================
# 12. Leituras recomendadas
# ============================================================================
story.append(h1("12. Pra ir mais fundo"))

story.append(h2("Documentação oficial"))
story.append(p(
    "• <a href='https://support.google.com/analytics/answer/9355681'>GA4 Help Center</a> — denso mas é o source of truth.<br/>"
    "• <a href='https://support.google.com/analytics/answer/7029846'>GA4 BQ Export schema</a> — bookmark obrigatório pra qualquer query.<br/>"
    "• <a href='https://support.google.com/google-ads/topic/3119071'>Google Ads Help</a> — basics de campaign types e bidding."))

story.append(h2("Livros / cursos"))
story.append(p(
    "• <b>Measuring Marketing</b> — Stéphane Hamel: framework de atribuição.<br/>"
    "• <b>Marketing Analytics</b> — Wayne Winston: do básico ao avançado (ROAS modeling, MMM).<br/>"
    "• <a href='https://analytics.google.com/analytics/academy/'>Google Analytics Academy</a> — gratuito, oficial."))

story.append(h2("Pra Data Science especificamente"))
story.append(p(
    "• Estudo de atribuição multi-touch (Markov chains, Shapley values aplicados a marketing).<br/>"
    "• <b>Marketing Mix Modeling (MMM)</b> — abordagem regressão pra atribuir vendas a canais "
    "quando user-level tracking é pobre/impossível (privacy era).<br/>"
    "• <b>Causal inference em marketing</b>: synthetic control, diff-in-diff pra avaliar incrementalidade de campanhas."))

story.append(SP(20))
story.append(Paragraph(
    "<i>Esse documento é vivo — qualquer dúvida que sobrar, vira issue ou pergunta no fórum de DS. "
    "A ideia é construir essa cultura junto, não que cada um saiba tudo isolado.</i>",
    ParagraphStyle("end", parent=st_body, fontSize=10, alignment=TA_CENTER,
                   textColor=colors.HexColor("#64748b"))))


# ============================================================================
# Build
# ============================================================================
doc = SimpleDocTemplate(
    str(PDF), pagesize=A4,
    leftMargin=2*cm, rightMargin=2*cm,
    topMargin=2*cm, bottomMargin=2*cm,
    title="Ecossistema GA4 / Ads / Search Console - Guia conceitual",
    author="data-platform",
)


def _footer(canvas, doc):
    canvas.saveState()
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(colors.HexColor("#94a3b8"))
    canvas.drawCentredString(A4[0]/2, 12*mm, f"Página {doc.page}")
    canvas.restoreState()


print("Compondo PDF...")
doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
print(f"\n✓ PDF gerado: {PDF}  ({PDF.stat().st_size/1024:.0f} KB)")
