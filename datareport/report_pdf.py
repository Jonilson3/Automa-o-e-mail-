"""HTML + CSS do PDF e exportação via weasyprint (v2)."""
from datetime import datetime
from typing import Any

import markdown as md_lib
from weasyprint import CSS, HTML

from .charts import chart_bar, chart_line, chart_pie, chart_trend
from .config import LOGO_B64


def _html_table(headers: list[str], rows: list[list]) -> str:
    ths = "".join(f"<th>{h}</th>" for h in headers)
    trs = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
        for row in rows
    )
    return f"<table><thead><tr>{ths}</tr></thead><tbody>{trs}</tbody></table>"


def _img_block(b64: str, caption: str = "") -> str:
    cap = f'<p class="caption">{caption}</p>' if caption else ""
    return (f'<img src="data:image/png;base64,{b64}" '
            f'style="max-width:100%;display:block;margin:10px auto;">{cap}')


def build_html(
    data: dict[str, Any],
    title: str,
    insights: list[str],
    empresa: str,
    score: int,
    grade: str,
    grade_color: str,
) -> str:
    """Monta o HTML completo: capa → índice → resumo executivo → seções de análise."""
    df:  pd.DataFrame = data["_df"]
    n    = data["n_rows"]
    ts   = datetime.now().strftime("%d/%m/%Y")
    now  = datetime.now().strftime("%d/%m/%Y às %H:%M")
    body: list[str] = []

    # ── 1. Capa ───────────────────────────────────────────────────────────────
    body.append(f"""
    <div class="cover">
      <div class="cover-top">
        <img src="data:image/png;base64,{LOGO_B64}" class="cover-logo" alt="Logo">
        <div class="cover-brand">{empresa}</div>
      </div>
      <div class="cover-spacer"></div>
      <div class="cover-title">{title}</div>
      <div class="cover-subtitle">Relatório Analítico de Dados</div>
      <div class="cover-meta">
        <div class="cover-meta-item"><span>Data</span>{ts}</div>
        <div class="cover-meta-item"><span>Registros</span>{n:,}</div>
        <div class="cover-meta-item"><span>Colunas</span>{data['n_cols']}</div>
        <div class="cover-meta-item"><span>Qualidade</span>{grade} ({score}/100)</div>
      </div>
      <div class="cover-footer">Gerado por DataReport CLI · {empresa}</div>
    </div>
    <div style="page-break-after:always;"></div>
    <div class="page-content">
    """)

    # ── 2. Índice ─────────────────────────────────────────────────────────────
    toc_items = [
        "1. Resumo Executivo",
        "2. Visão Geral",
        "3. Perfil das Colunas",
        "4. Insights Automáticos",
    ]
    if data["null_summary"]:
        toc_items.append("5. Dados Ausentes")
    if data.get("stats"):
        toc_items.append("6. Estatísticas Numéricas")
    if data.get("correlation") is not None:
        toc_items.append("7. Correlação entre Variáveis")
    if data.get("distributions"):
        toc_items.append("8. Distribuição por Categoria")
    if data.get("date_ranges"):
        toc_items.append("9. Análise Temporal")

    toc_rows = "".join(f'<li>{item}</li>' for item in toc_items)
    body.append(f"""
    <h2 style="margin-top:50px;">Índice</h2>
    <ul class="toc">{toc_rows}</ul>
    <div style="page-break-after:always;"></div>
    """)

    # ── 3. Resumo executivo ───────────────────────────────────────────────────
    compl       = data["completeness"]
    dupes       = data["n_duplicates"]
    dupes_pct   = round(dupes / n * 100, 1)
    top3        = insights[:3]

    kpis = [
        ("Registros",        f"{n:,}",        "#111111"),
        ("Colunas",          str(data["n_cols"]), "#111111"),
        ("Completude",       f"{compl}%",     "#16a34a" if compl >= 95 else "#d97706"),
        ("Duplicatas",       f"{dupes} ({dupes_pct}%)",
                             "#16a34a" if dupes == 0 else "#dc2626"),
        ("Nota de Qualidade",f"{grade} ({score}/100)", grade_color),
        ("Colunas Numéricas",str(len(data["numeric_cols"])), "#111111"),
    ]

    kpi_cells = "".join(
        f'<td class="kpi-cell">'
        f'<div class="kpi-value" style="color:{color};">{value}</div>'
        f'<div class="kpi-label">{label}</div></td>'
        for label, value, color in kpis
    )

    top3_html = "".join(
        f"<li>{md_lib.markdown(i).replace('<p>', '').replace('</p>', '')}</li>"
        for i in top3
    )

    body.append(f"""
    <h2>Resumo Executivo</h2>
    <table class="kpi-table"><tr>{kpi_cells}</tr></table>
    <h3>Principais Observações</h3>
    <ul class="insights">{top3_html}</ul>
    <div style="page-break-after:always;"></div>
    """)

    # ── 4. Visão geral — resumida e direta ───────────────────────────────────
    body.append("<h2>Visão Geral dos Dados</h2>")
    body.append(_html_table(
        ["Informação", "Valor"],
        [
            ["Total de registros",      f"{n:,}"],
            ["Qualidade dos dados",     f"{grade} ({score}/100)"],
            ["Completude",              f"{compl}%"],
            ["Registros duplicados",    str(dupes) if dupes > 0 else "Nenhum"],
            ["Campos com dados vazios", str(len(data["null_summary"])) if data["null_summary"] else "Nenhum"],
        ],
    ))

    # ── 5. Perfil das colunas — removido, muito técnico ──────────────────────
    pass

    # ── 6. Insights ───────────────────────────────────────────────────────────
    body.append("<h2>Insights Automáticos</h2>")
    body.append('<ul class="insights">')
    for insight in insights:
        html_i = md_lib.markdown(insight).replace("<p>", "").replace("</p>", "")
        body.append(f"<li>{html_i}</li>")
    body.append("</ul>")

    # ── 7. Dados ausentes ─────────────────────────────────────────────────────
    if data["null_summary"]:
        body.append("<h2>Dados Ausentes</h2>")
        body.append(_html_table(
            ["Coluna", "Nulos", "% do Total"],
            [[col, str(cnt), f"{cnt/n*100:.1f}%"]
             for col, cnt in data["null_summary"].items()],
        ))

    # ── 8. Estatísticas numéricas — simplificadas, sem boxplot/histograma ────
    _ID_KEYWORDS = ("id", "código", "codigo", "num", "número", "numero", "seq")
    _skip_cols = [
        c for c in data.get("numeric_cols", [])
        if any(k in c.lower() for k in _ID_KEYWORDS)
        and data["_df"][c].nunique() == len(data["_df"])
    ]
    _stat_cols  = [c for c in data.get("numeric_cols", []) if c not in _skip_cols]
    _num_useful = [c for c in data.get("numeric_cols", []) if c not in _skip_cols]

    if _stat_cols and "stats" in data:
        # Montar tabela única com todas as colunas lado a lado
        body.append("<h2>Estatísticas por Coluna</h2>")
        headers = [""] + _stat_cols
        metric_keys = [
            ("mean",  "Média"),
            ("min",   "Mínimo"),
            ("50%",   "Mediana"),
            ("max",   "Máximo"),
            ("mode",  "Mais comum"),
        ]
        rows = []
        for key, label in metric_keys:
            row = [label]
            for col in _stat_cols:
                v = data["stats"].get(col, {}).get(key)
                row.append(str(round(float(v), 2)) if v is not None else "—")
            rows.append(row)
        body.append(_html_table(headers, rows))

        # Gráfico de barras simples para colunas mais relevantes (max 3)
        for col in _stat_cols[:3]:
            body.append(_img_block(
                chart_line(df[col], f"Evolução — {col}"),
                f"Evolução dos valores de {col}",
            ))

    # ── 9. Correlação — removida, muito técnica para cliente final ───────────
    pass

    # ── 10. Distribuições categóricas — sem %, com valores reais ─────────────
    # Colunas técnicas que não precisam aparecer
    _SKIP_DIST = ("id", "código", "codigo", "data", "date", "observ", "descri")
    if "distributions" in data:
        body.append("<h2>Análise por Categoria</h2>")
        for col, counts in data["distributions"].items():
            # Pular colunas técnicas
            if any(k in col.lower() for k in _SKIP_DIST):
                continue
            body.append(f"<h3>{col}</h3>")
            # Tabela com quantidade e total se houver coluna numérica relevante
            if _num_useful:
                # Montar tabela: categoria | qtd pedidos | total da col numérica principal
                main_num = _num_useful[0]
                rows_dist = []
                for v, q in counts.items():
                    mask = df[col].astype(str) == str(v)
                    total_val = df.loc[mask, main_num].sum() if mask.any() else 0
                    rows_dist.append([
                        str(v),
                        str(q),
                        f"{total_val:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
                    ])
                body.append(_html_table(
                    [col, "Quantidade de registros", f"Total — {main_num}"],
                    rows_dist
                ))
            else:
                body.append(_html_table(
                    [col, "Quantidade"],
                    [[str(v), str(q)] for v, q in counts.items()]
                ))
            lbls = list(counts.keys())
            vals = list(counts.values())
            if len(lbls) <= 6:
                body.append(_img_block(
                    chart_pie(lbls, vals, f"{col}"),
                ))
            else:
                body.append(_img_block(
                    chart_bar(lbls, vals, f"Ranking — {col}"),
                ))

    # ── 11. Análise temporal ──────────────────────────────────────────────────
    if "date_ranges" in data:
        body.append("<h2>Análise Temporal</h2>")
        body.append(_html_table(
            ["Coluna", "Início", "Fim", "Duração"],
            [[col, info["min"], info["max"], f"{info['span_days']} dias"]
             for col, info in data["date_ranges"].items()],
        ))
        for col in data["date_cols"]:
            b64 = chart_trend(df, col, f"Registros por mês — {col}")
            if b64:
                body.append(_img_block(b64, f"Evolução temporal de {col}"))

    body.append(
        f'<div class="report-footer">Gerado por DataReport CLI · {empresa} · {now}</div>'
    )
    body.append("</div>  <!-- /page-content -->")

    return (
        f'<!DOCTYPE html><html lang="pt-BR">'
        f'<head><meta charset="UTF-8"><title>{title}</title></head>'
        f'<body>{"".join(body)}</body></html>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# CSS do PDF


# ─────────────────────────────────────────────────────────────────────────────
# CSS do PDF (v2: sem gap() e sem calc() — o weasyprint ignora os dois)
# ─────────────────────────────────────────────────────────────────────────────
# Antes: "gap: 18px" na capa, "gap: 40px" nos metadados e
# "width: calc(100% - 110px)" nas tabelas/imagens eram ignorados e o
# layout caía no padrão do navegador. Agora: espaçamento com margin /
# padding e células de tabela (display: table-cell), e uma única margem
# lateral no wrapper .page-content.

_PDF_CSS = CSS(string="""
    @page {
        size: A4;
        margin: 18mm 14mm 14mm 14mm;
        @bottom-center {
            content: "Página " counter(page) " de " counter(pages);
            font-size: 9px; color: #9ca3af;
            font-family: Arial, sans-serif;
        }
    }
    @page:first { margin: 0; @bottom-center { content: none; } }

    body { font-family: Arial, Helvetica, sans-serif; font-size: 12px;
           color: #1e1e2e; margin: 0; }

    /* Conteudo das paginas (exceto capa): margem lateral unica */
    .page-content { padding: 0 55px; }

    /* Capa */
    .cover { width: 100%; height: 297mm;
             background: linear-gradient(155deg,#000000 0%,#1a1a1a 60%,#2d2d2d 100%);
             display: flex; flex-direction: column;
             padding: 60px 70px; box-sizing: border-box; color: white; }
    .cover-top     { display: flex; align-items: center; }
    .cover-logo    { width: 64px; height: 64px; object-fit: contain;
                     border-radius: 12px; background: rgba(255,255,255,0.08);
                     padding: 6px; margin-right: 18px; }
    .cover-brand   { font-size: 13px; font-weight: 700; letter-spacing:.12em;
                     text-transform: uppercase; color: #cccccc; }
    .cover-spacer  { flex: 1; }
    .cover-title   { font-size: 34px; font-weight: 700; line-height: 1.2; margin-bottom: 12px; }
    .cover-subtitle{ font-size: 16px; color: #aaaaaa; margin-bottom: 50px; }
    .cover-meta    { display: table; width: 100%; margin-bottom: 60px; }
    .cover-meta-item { display: table-cell; padding-right: 40px; }
    .cover-meta-item span { display: block; font-size: 10px; text-transform: uppercase;
                            letter-spacing:.08em; color:#999999; margin-bottom: 4px; }
    .cover-footer  { font-size: 11px; color: #888888; }

    /* Índice */
    .toc { margin: 10px 0 16px 0; padding-left: 20px; }
    .toc li { padding: 5px 0; font-size: 12px; color: #1e1e2e;
              border-bottom: 1px dotted #d1d5db; }

    /* KPI grid */
    .kpi-table { width: 100%; border-collapse: collapse;
                 margin: 12px 0 20px 0; }
    .kpi-cell  { text-align: center; padding: 14px 10px;
                 border: 1px solid #e5e7eb; background: #f8faff;
                 border-radius: 4px; }
    .kpi-value { font-size: 20px; font-weight: 700; margin-bottom: 4px; }
    .kpi-label { font-size: 10px; color: #6b7280; text-transform: uppercase;
                 letter-spacing: .05em; }

    /* Títulos */
    h2 { font-size: 13.5px; font-weight: 700; color: #111111;
         background-color: #f2f2f2; border-left: 4px solid #111111;
         padding: 7px 12px; margin: 32px 0 12px 0; }
    h3 { font-size: 12.5px; font-weight: 600; color: #333333;
         margin: 20px 0 6px 0; }

    /* Tabelas */
    table { width: 100%; border-collapse: collapse;
            margin: 0 0 18px 0; font-size: 11px; }
    th { background-color: #111111; color: white; font-weight: 600;
         padding: 8px 12px; text-align: left; }
    td { padding: 6px 12px; border-bottom: 1px solid #e5e7eb; color: #374151; }
    tr:nth-child(even) td { background-color: #f5f5f5; }
    tr:last-child td { border-bottom: 2px solid #111111; }

    /* Insights */
    ul.insights { margin: 0 0 16px 0; padding-left: 18px; }
    ul.insights li { margin-bottom: 8px; font-size: 11.5px; line-height: 1.65; }
    ul.insights li strong { color: #111111; }
    ul.insights li em { font-style: italic; color: #555; }

    /* Imagens */
    img { display: block; max-width: 100%; margin: 10px auto; }
    .caption { text-align: center; font-size: 10px; color: #888;
               margin: 2px 0 12px; }

    .report-footer { font-size: 10px; color: #9ca3af; text-align: center;
                     margin: 30px 0 20px; }

""")


def export_pdf(html: str, output_path: str) -> None:
    """Converte HTML para PDF com estilo corporativo."""
    HTML(string=html).write_pdf(output_path, stylesheets=[_PDF_CSS])
