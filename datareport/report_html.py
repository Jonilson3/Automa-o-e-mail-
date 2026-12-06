"""Dashboard HTML interativo (Plotly + DataTables)."""
import json
from datetime import datetime
from typing import Any

import markdown as md_lib
import pandas as pd

from .analysis import column_profile
from .config import LOGO_B64


def build_html_interactive(
    data: dict[str, Any],
    title: str,
    insights: list[str],
    empresa: str,
    score: int,
    grade: str,
    grade_color: str,
) -> str:
    """Gera um HTML interativo com Plotly e DataTables — abre direto no navegador."""
    df  = data["_df"]
    n   = data["n_rows"]
    now = datetime.now().strftime("%d/%m/%Y às %H:%M")
    ts  = datetime.now().strftime("%d/%m/%Y")

    # ── KPIs ──────────────────────────────────────────────────────────────────
    compl     = data["completeness"]
    dupes     = data["n_duplicates"]
    dupes_pct = round(dupes / n * 100, 1)

    kpis = [
        ("Registros",         f"{n:,}",               "#f59e0b"),
        ("Colunas",           str(data["n_cols"]),     "#10b981"),
        ("Completude",        f"{compl}%",             "#16a34a" if compl >= 95 else "#d97706"),
        ("Duplicatas",        f"{dupes} ({dupes_pct}%)","#16a34a" if dupes == 0 else "#ef4444"),
        ("Qualidade",         f"{grade} ({score}/100)", grade_color),
        ("Cols. Numéricas",   str(len(data["numeric_cols"])), "#8b5cf6"),
    ]

    kpi_html = "".join(f"""
        <div class="kpi-card">
            <div class="kpi-val" style="color:{c}">{v}</div>
            <div class="kpi-lbl">{l}</div>
        </div>""" for l, v, c in kpis)

    # ── Insights ──────────────────────────────────────────────────────────────
    insights_html = "".join(
        f'<li>{md_lib.markdown(i).replace("<p>","").replace("</p>","")}</li>'
        for i in insights
    )

    # ── Tabela de dados ───────────────────────────────────────────────────────
    df_preview = df.head(1000)
    th_cols = "".join(f"<th>{c}</th>" for c in df_preview.columns)
    td_rows = "".join(
        "<tr>" + "".join(f"<td>{v}</td>" for v in row) + "</tr>"
        for row in df_preview.values.tolist()
    )

    # ── Gráficos Plotly ────────────────────────────────────────────────────────
    plotly_charts = []
    PCOLORS = ["#f59e0b","#ef4444","#10b981","#3b82f6","#8b5cf6","#ec4899","#06b6d4","#84cc16"]

    # Histogramas interativos para colunas numéricas
    for i, col in enumerate(data["numeric_cols"]):
        s = df[col].dropna().tolist()
        color = PCOLORS[i % len(PCOLORS)]
        chart = {
            "id": f"chart_hist_{i}",
            "title": f"Distribuição — {col}",
            "data": json.dumps([{
                "type": "histogram",
                "x": s,
                "marker": {"color": color, "line": {"color": "#1a1a2e", "width": 1}},
                "name": col,
                "hovertemplate": "Valor: %{x}<br>Contagem: %{y}<extra></extra>",
            }]),
            "layout": json.dumps({
                "paper_bgcolor": "#1a1a2e",
                "plot_bgcolor": "#16213e",
                "font": {"color": "#cccccc"},
                "xaxis": {"gridcolor": "#333355", "title": col},
                "yaxis": {"gridcolor": "#333355", "title": "Contagem"},
                "margin": {"t": 40, "b": 40, "l": 50, "r": 20},
                "showlegend": False,
            }),
        }
        plotly_charts.append(chart)

    # Gráficos de barras/pizza para colunas categóricas
    for i, (col, counts) in enumerate(data.get("distributions", {}).items()):
        lbls = list(counts.keys())
        vals = list(counts.values())
        color = PCOLORS[i % len(PCOLORS)]
        if len(lbls) <= 6:
            chart_data = json.dumps([{
                "type": "pie",
                "labels": lbls,
                "values": vals,
                "marker": {"colors": PCOLORS[:len(lbls)]},
                "hole": 0.4,
                "hovertemplate": "%{label}<br>%{value} (%{percent})<extra></extra>",
            }])
            chart_layout = json.dumps({
                "paper_bgcolor": "#1a1a2e",
                "font": {"color": "#cccccc"},
                "margin": {"t": 40, "b": 20, "l": 20, "r": 20},
                "showlegend": True,
                "legend": {"font": {"color": "#cccccc"}},
            })
        else:
            chart_data = json.dumps([{
                "type": "bar",
                "x": vals,
                "y": lbls,
                "orientation": "h",
                "marker": {"color": PCOLORS[:len(lbls)] * (len(lbls)//len(PCOLORS)+1)},
                "hovertemplate": "%{y}: %{x}<extra></extra>",
            }])
            chart_layout = json.dumps({
                "paper_bgcolor": "#1a1a2e",
                "plot_bgcolor": "#16213e",
                "font": {"color": "#cccccc"},
                "xaxis": {"gridcolor": "#333355"},
                "yaxis": {"automargin": True},
                "margin": {"t": 40, "b": 40, "l": 120, "r": 40},
                "showlegend": False,
            })
        plotly_charts.append({
            "id": f"chart_cat_{i}",
            "title": f"Distribuição — {col}",
            "data": chart_data,
            "layout": chart_layout,
        })

    # Heatmap de correlação interativo
    if "correlation" in data:
        corr = data["correlation"]
        cols = list(corr.columns)
        z    = corr.values.tolist()
        text = [[f"{v:.2f}" for v in row] for row in z]
        plotly_charts.append({
            "id": "chart_corr",
            "title": "Correlação entre Variáveis",
            "data": json.dumps([{
                "type": "heatmap",
                "z": z,
                "x": cols,
                "y": cols,
                "text": text,
                "texttemplate": "%{text}",
                "colorscale": "Plasma",
                "zmin": -1, "zmax": 1,
                "hovertemplate": "%{x} × %{y}: %{z:.2f}<extra></extra>",
            }]),
            "layout": json.dumps({
                "paper_bgcolor": "#1a1a2e",
                "plot_bgcolor": "#1a1a2e",
                "font": {"color": "#cccccc"},
                "margin": {"t": 40, "b": 80, "l": 80, "r": 20},
                "xaxis": {"tickangle": -35},
            }),
        })

    charts_html = "".join(f"""
        <div class="chart-card">
            <div class="chart-title">{c['title']}</div>
            <div id="{c['id']}"></div>
            <script>
                Plotly.newPlot('{c['id']}', {c['data']}, {c['layout']},
                    {{responsive: true, displayModeBar: false}});
            </script>
        </div>""" for c in plotly_charts)

    # ── Perfil de colunas ──────────────────────────────────────────────────────
    profile_rows = "".join(
        "<tr>" + "".join(f"<td>{c}</td>" for c in row) + "</tr>"
        for row in column_profile(df, data)
    )

    return f"""<!DOCTYPE html>
<html lang="pt-BR">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title} — {empresa}</title>
<script src="https://cdn.plot.ly/plotly-2.27.0.min.js"></script>
<link rel="stylesheet" href="https://cdn.datatables.net/1.13.6/css/jquery.dataTables.min.css">
<script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
<script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; background: #0f0f1a; color: #e0e0e0; }}

  /* Header */
  .header {{ background: linear-gradient(135deg, #000000 0%, #1a1a2e 60%, #2d2d2d 100%);
             padding: 32px 48px; display: flex; align-items: center; gap: 20px;
             border-bottom: 2px solid #333355; }}
  .header-logo {{ width: 56px; height: 56px; object-fit: contain;
                  border-radius: 10px; background: rgba(255,255,255,0.08); padding: 6px; }}
  .header-text h1 {{ font-size: 22px; font-weight: 700; color: #ffffff; }}
  .header-text p  {{ font-size: 13px; color: #888; margin-top: 4px; }}
  .header-badge {{ margin-left: auto; background: {grade_color}22;
                   border: 1px solid {grade_color}; border-radius: 8px;
                   padding: 10px 20px; text-align: center; }}
  .header-badge .grade {{ font-size: 28px; font-weight: 700; color: {grade_color}; }}
  .header-badge .grade-lbl {{ font-size: 11px; color: #888; text-transform: uppercase; }}

  /* Nav */
  .nav {{ background: #111122; border-bottom: 1px solid #222244;
          padding: 0 48px; display: flex; gap: 4px; overflow-x: auto; }}
  .nav a {{ display: block; padding: 14px 18px; color: #888; text-decoration: none;
             font-size: 13px; white-space: nowrap; border-bottom: 2px solid transparent;
             transition: all .2s; }}
  .nav a:hover, .nav a.active {{ color: #f59e0b; border-bottom-color: #f59e0b; }}

  /* Content */
  .content {{ max-width: 1400px; margin: 0 auto; padding: 32px 48px; }}
  .section {{ margin-bottom: 48px; }}
  .section-title {{ font-size: 15px; font-weight: 700; color: #ffffff;
                    background: #1a1a2e; border-left: 4px solid #f59e0b;
                    padding: 10px 16px; margin-bottom: 20px; border-radius: 0 6px 6px 0; }}

  /* KPIs */
  .kpi-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
               gap: 16px; margin-bottom: 32px; }}
  .kpi-card {{ background: #1a1a2e; border: 1px solid #333355; border-radius: 10px;
               padding: 20px; text-align: center; }}
  .kpi-val  {{ font-size: 24px; font-weight: 700; margin-bottom: 6px; }}
  .kpi-lbl  {{ font-size: 11px; color: #888; text-transform: uppercase; letter-spacing: .05em; }}

  /* Insights */
  .insights-list {{ list-style: none; padding: 0; }}
  .insights-list li {{ background: #1a1a2e; border: 1px solid #333355; border-radius: 8px;
                       padding: 14px 18px; margin-bottom: 10px; font-size: 13px;
                       line-height: 1.6; border-left: 3px solid #f59e0b; }}
  .insights-list li strong {{ color: #f59e0b; }}
  .insights-list li em {{ color: #10b981; font-style: normal; }}

  /* Charts grid */
  .charts-grid {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
                  gap: 20px; }}
  .chart-card {{ background: #1a1a2e; border: 1px solid #333355; border-radius: 10px;
                 padding: 16px; }}
  .chart-title {{ font-size: 13px; font-weight: 600; color: #cccccc;
                  margin-bottom: 12px; padding-bottom: 8px;
                  border-bottom: 1px solid #333355; }}

  /* Tables */
  .styled-table {{ width: 100%; border-collapse: collapse; font-size: 12px; }}
  .styled-table th {{ background: #111111; color: #ffffff; padding: 10px 14px;
                      text-align: left; font-weight: 600; }}
  .styled-table td {{ padding: 8px 14px; border-bottom: 1px solid #222244; color: #cccccc; }}
  .styled-table tr:nth-child(even) td {{ background: #16213e; }}
  .styled-table tr:hover td {{ background: #1e2a4a; }}

  /* DataTables overrides */
  .dataTables_wrapper {{ color: #cccccc; }}
  .dataTables_wrapper input, .dataTables_wrapper select {{
    background: #1a1a2e; color: #cccccc; border: 1px solid #333355;
    border-radius: 4px; padding: 4px 8px; }}
  .dataTables_wrapper .dataTables_paginate .paginate_button {{
    color: #888 !important; }}
  .dataTables_wrapper .dataTables_paginate .paginate_button.current {{
    background: #f59e0b !important; color: #000 !important;
    border-color: #f59e0b !important; border-radius: 4px; }}
  table.dataTable thead th {{
    background: #111111 !important; color: #ffffff !important;
    border-bottom: 2px solid #f59e0b !important; }}
  table.dataTable tbody tr {{ background: #1a1a2e !important; }}
  table.dataTable tbody tr:nth-child(even) {{ background: #16213e !important; }}
  table.dataTable tbody tr:hover {{ background: #1e2a4a !important; }}
  table.dataTable tbody td {{ color: #cccccc; border-color: #222244; }}

  /* Footer */
  .footer {{ text-align: center; padding: 24px; color: #444; font-size: 12px;
             border-top: 1px solid #222244; margin-top: 48px; }}

  @media (max-width: 768px) {{
    .header, .content, .nav {{ padding-left: 16px; padding-right: 16px; }}
    .charts-grid {{ grid-template-columns: 1fr; }}
    .kpi-grid {{ grid-template-columns: repeat(2, 1fr); }}
  }}
</style>
</head>
<body>

<!-- Header -->
<div class="header">
  <img src="data:image/png;base64,{LOGO_B64}" class="header-logo" alt="Logo">
  <div class="header-text">
    <h1>{title}</h1>
    <p>{empresa} · Gerado em {now}</p>
  </div>
  <div class="header-badge">
    <div class="grade">{grade}</div>
    <div class="grade-lbl">Qualidade {score}/100</div>
  </div>
</div>

<!-- Nav -->
<nav class="nav">
  <a href="#resumo" class="active">Resumo</a>
  <a href="#insights">Insights</a>
  <a href="#graficos">Gráficos</a>
  <a href="#perfil">Perfil</a>
  <a href="#dados">Dados</a>
</nav>

<div class="content">

  <!-- Resumo -->
  <div class="section" id="resumo">
    <div class="section-title">📊 Resumo Executivo</div>
    <div class="kpi-grid">{kpi_html}</div>
  </div>

  <!-- Insights -->
  <div class="section" id="insights">
    <div class="section-title">💡 Insights Automáticos</div>
    <ul class="insights-list">{insights_html}</ul>
  </div>

  <!-- Gráficos -->
  <div class="section" id="graficos">
    <div class="section-title">📈 Gráficos Interativos</div>
    <div class="charts-grid">{charts_html}</div>
  </div>

  <!-- Perfil das colunas -->
  <div class="section" id="perfil">
    <div class="section-title">🔍 Perfil das Colunas</div>
    <div style="overflow-x:auto;">
      <table class="styled-table">
        <thead><tr><th>Coluna</th><th>Tipo</th><th>Completude</th><th>Únicos</th><th>Referência</th></tr></thead>
        <tbody>{profile_rows}</tbody>
      </table>
    </div>
  </div>

  <!-- Dados completos -->
  <div class="section" id="dados">
    <div class="section-title">📋 Dados{" (primeiros 1.000 registros)" if n > 1000 else ""}</div>
    <div style="overflow-x:auto;">
      <table id="dataTable" class="display" style="width:100%">
        <thead><tr>{th_cols}</tr></thead>
        <tbody>{td_rows}</tbody>
      </table>
    </div>
  </div>

</div>

<div class="footer">Gerado por DataReport CLI · {empresa} · {now}</div>

<script>
  // DataTable
  $(document).ready(function() {{
    $('#dataTable').DataTable({{
      pageLength: 25,
      language: {{
        search: "Buscar:",
        lengthMenu: "Mostrar _MENU_ registros",
        info: "Mostrando _START_ a _END_ de _TOTAL_ registros",
        paginate: {{ first: "«", last: "»", next: "›", previous: "‹" }},
        zeroRecords: "Nenhum registro encontrado",
      }},
      order: [],
    }});
  }});

  // Nav active
  const sections = document.querySelectorAll('.section');
  const navLinks = document.querySelectorAll('.nav a');
  window.addEventListener('scroll', () => {{
    let current = '';
    sections.forEach(s => {{
      if (window.scrollY >= s.offsetTop - 100) current = s.id;
    }});
    navLinks.forEach(a => {{
      a.classList.toggle('active', a.getAttribute('href') === '#' + current);
    }});
  }});
</script>

</body>
</html>"""

# ─────────────────────────────────────────────────────────────────────────────
# Interface de linha de comando
# ─────────────────────────────────────────────────────────────────────────────
