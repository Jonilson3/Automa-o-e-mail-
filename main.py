#!/usr/bin/env python3
"""
DataReport CLI
==============
Ferramenta enterprise de análise e geração de relatórios a partir de arquivos CSV.
Gera PDF (com capa, índice, gráficos e resumo executivo), Markdown e Excel formatado.

Uso:
    python main.py <arquivo.csv> [opções]

Exemplos:
    python main.py dados.csv
    python main.py vendas.csv --titulo "Relatório Q1 2025" --empresa "Acme Corp"
    python main.py dados.csv --out-pdf relatorio.pdf --out-xlsx relatorio.xlsx
"""

import argparse
import base64
import io
import logging
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import markdown as md_lib
import numpy as np
import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from weasyprint import CSS, HTML

# ─────────────────────────────────────────────────────────────────────────────
# Configuração
# ─────────────────────────────────────────────────────────────────────────────

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("datareport")

UNIQUE_RATIO_THRESHOLD = 0.85
TOP_N_CATEGORIES       = 8
CHART_DPI              = 130
CORR_THRESHOLD         = 0.5
OUTLIER_SIGMA          = 3.0

_PALETTE = ["#2563eb", "#3b82f6", "#60a5fa", "#93c5fd",
            "#1e40af", "#1d4ed8", "#bfdbfe", "#dbeafe"]

_STAT_LABELS: dict[str, str] = {
    "count": "Contagem",         "mean":  "Média",
    "std":   "Desvio Padrão",    "min":   "Mínimo",
    "5%":    "Percentil 5%",     "25%":   "1º Quartil (25%)",
    "50%":   "Mediana (50%)",    "75%":   "3º Quartil (75%)",
    "95%":   "Percentil 95%",    "max":   "Máximo",
    "skew":  "Assimetria",       "kurt":  "Curtose",
    "mode":  "Moda",
}

# Nota de qualidade: (pontuação mínima, letra, cor)
_QUALITY_GRADES = [
    (90, "A", "#16a34a"), (75, "B", "#2563eb"),
    (60, "C", "#d97706"), (40, "D", "#ea580c"), (0, "F", "#dc2626"),
]


# ─────────────────────────────────────────────────────────────────────────────
# Leitura inteligente de CSV
# ─────────────────────────────────────────────────────────────────────────────

def _read_csv_smart(path: Path) -> pd.DataFrame:
    """Detecta automaticamente separador (,  ;  \\t  |) e encoding (utf-8 / latin-1)."""
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        for sep in (",", ";", "\t", "|"):
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc, engine="python")
                if len(df.columns) > 1:
                    log.info("CSV detectado: separador=%r  encoding=%s", sep, enc)
                    return df
            except Exception:
                continue
    raise ValueError("Não foi possível ler o CSV. Verifique o formato do arquivo.")


# ─────────────────────────────────────────────────────────────────────────────
# Análise de dados
# ─────────────────────────────────────────────────────────────────────────────

def analyze(df: pd.DataFrame) -> dict[str, Any]:
    """
    Analisa o DataFrame com estatísticas estendidas (P5, P95, assimetria, curtose, moda)
    e detecta duplicatas, datas e colunas de alta cardinalidade.
    """
    n = len(df)

    # Detecta colunas de data/hora
    date_cols: list[str] = []
    for col in df.select_dtypes(exclude="number").columns:
        try:
            converted = pd.to_datetime(df[col], infer_datetime_format=True)
            if converted.notna().sum() > n * 0.5:
                df[col] = converted
                date_cols.append(col)
        except Exception:
            pass

    numeric_cols = df.select_dtypes("number").columns.tolist()
    categorical_cols = [
        col for col in df.select_dtypes(exclude=["number", "datetime64"]).columns
        if (df[col].nunique() / n) < UNIQUE_RATIO_THRESHOLD
    ]
    skipped_cols = [
        col for col in df.select_dtypes(exclude=["number", "datetime64"]).columns
        if (df[col].nunique() / n) >= UNIQUE_RATIO_THRESHOLD
    ]
    null_summary  = {col: int(c) for col, c in df.isnull().sum().items() if c > 0}
    n_duplicates  = int(df.duplicated().sum())
    total_nulls   = sum(null_summary.values())
    completeness  = round((1 - total_nulls / (n * len(df.columns))) * 100, 1) if n > 0 else 100.0

    result: dict[str, Any] = {
        "n_rows":           n,
        "n_cols":           len(df.columns),
        "columns":          list(df.columns),
        "numeric_cols":     numeric_cols,
        "categorical_cols": categorical_cols,
        "date_cols":        date_cols,
        "skipped_cols":     skipped_cols,
        "null_summary":     null_summary,
        "n_duplicates":     n_duplicates,
        "completeness":     completeness,
        "_df":              df,
    }

    # Estatísticas estendidas
    if numeric_cols:
        base = df[numeric_cols].describe(percentiles=[.05, .25, .5, .75, .95]).round(2)
        ext: dict[str, dict] = {}
        for col in numeric_cols:
            s = df[col].dropna()
            ext[col] = base[col].to_dict()
            ext[col]["skew"] = round(float(s.skew()), 2) if len(s) > 2 else None
            ext[col]["kurt"] = round(float(s.kurt()), 2) if len(s) > 2 else None
            modes = s.mode()
            ext[col]["mode"] = round(float(modes.iloc[0]), 2) if len(modes) > 0 else None
        result["stats"] = ext

    if categorical_cols:
        result["distributions"] = {
            col: df[col].value_counts().head(TOP_N_CATEGORIES).to_dict()
            for col in categorical_cols
        }

    if len(numeric_cols) > 1:
        result["correlation"] = df[numeric_cols].corr().round(2)

    if date_cols:
        result["date_ranges"] = {
            col: {
                "min":       str(df[col].min().date()),
                "max":       str(df[col].max().date()),
                "span_days": (df[col].max() - df[col].min()).days,
            }
            for col in date_cols
        }

    return result


# ─────────────────────────────────────────────────────────────────────────────
# Nota de qualidade dos dados
# ─────────────────────────────────────────────────────────────────────────────

def quality_score(df: pd.DataFrame, data: dict[str, Any]) -> tuple[int, str, str]:
    """
    Calcula a nota de qualidade dos dados (0–100) com base em:
        - Completude  (60%): proporção de células não nulas
        - Unicidade   (25%): ausência de linhas duplicadas
        - Consistência(15%): ausência de colunas com assimetria extrema (|skew| > 2)

    Retorna:
        (pontuação, letra, cor_hex)
    """
    n_cells       = data["n_rows"] * data["n_cols"]
    total_nulls   = sum(data["null_summary"].values())
    completeness  = 1 - (total_nulls / n_cells) if n_cells > 0 else 1.0
    uniqueness    = 1 - (data["n_duplicates"] / data["n_rows"]) if data["n_rows"] > 0 else 1.0

    skewed = sum(
        1 for col in data["numeric_cols"]
        if data["stats"].get(col, {}).get("skew") is not None
        and abs(data["stats"][col]["skew"]) > 2
    ) if data["numeric_cols"] else 0
    n_num        = len(data["numeric_cols"]) or 1
    consistency  = 1 - (skewed / n_num)

    score = int(round(completeness * 60 + uniqueness * 25 + consistency * 15))
    score = max(0, min(100, score))

    for threshold, grade, color in _QUALITY_GRADES:
        if score >= threshold:
            return score, grade, color
    return score, "F", "#dc2626"


# ─────────────────────────────────────────────────────────────────────────────
# Perfil de colunas
# ─────────────────────────────────────────────────────────────────────────────

def column_profile(df: pd.DataFrame, data: dict[str, Any]) -> list[list[str]]:
    """
    Retorna uma tabela de perfil por coluna:
    Nome | Tipo | Completude | Valores Únicos | Referência
    """
    n    = data["n_rows"]
    rows = []
    for col in df.columns:
        dtype = str(df[col].dtype)
        if col in data["date_cols"]:
            tipo = "Data/Hora"
        elif any(t in dtype for t in ("int", "float")):
            tipo = "Numérico"
        else:
            tipo = "Texto"

        nulls     = int(df[col].isnull().sum())
        complete  = f"{(1 - nulls / n) * 100:.1f}%"
        unique    = str(df[col].nunique())

        if col in data["date_cols"]:
            ref = f"{df[col].min().date()} → {df[col].max().date()}"
        elif tipo == "Numérico":
            ref = f"Média: {df[col].mean():.2f}"
        else:
            vc  = df[col].value_counts()
            ref = f"{vc.index[0]} ({vc.iloc[0]}×)" if len(vc) > 0 else "—"

        rows.append([col, tipo, complete, unique, ref])
    return rows


# ─────────────────────────────────────────────────────────────────────────────
# Motor de insights automáticos
# ─────────────────────────────────────────────────────────────────────────────

def generate_insights(data: dict[str, Any]) -> list[str]:
    """Gera observações automáticas com base nos dados analisados."""
    insights: list[str] = []
    df: pd.DataFrame = data["_df"]
    n = data["n_rows"]

    # Duplicatas
    if data["n_duplicates"] > 0:
        pct = data["n_duplicates"] / n * 100
        insights.append(
            f"**{data['n_duplicates']} linha(s) duplicada(s)** detectada(s) "
            f"({pct:.1f}% do total) — considere removê-las antes de análises."
        )

    # Dados ausentes críticos
    for col, count in data["null_summary"].items():
        pct = count / n * 100
        if pct > 20:
            insights.append(
                f"**Atenção:** *{col}* possui **{pct:.0f}%** de dados ausentes "
                f"— revise ou remova essa coluna."
            )

    # Outliers e amplitude extrema
    for col in data["numeric_cols"]:
        s     = df[col].dropna()
        stats = data.get("stats", {}).get(col, {})
        if not stats:
            continue
        mean, std = s.mean(), s.std()
        outliers  = int(((s < mean - OUTLIER_SIGMA * std) |
                          (s > mean + OUTLIER_SIGMA * std)).sum())
        if outliers:
            insights.append(
                f"*{col}*: **{outliers} outlier(s)** detectado(s) "
                f"(além de {OUTLIER_SIGMA:.0f}σ da média)."
            )

        skew_val = stats.get("skew")
        if skew_val is not None and abs(skew_val) > 1:
            direction = "direita (cauda longa positiva)" if skew_val > 0 else "esquerda (cauda longa negativa)"
            intensity = "muito" if abs(skew_val) > 2 else "moderadamente"
            insights.append(
                f"*{col}* é **{intensity} assimétrica** para a {direction} "
                f"(assimetria = {skew_val:.2f})."
            )

    # Dominância categórica
    for col, counts in data.get("distributions", {}).items():
        top_val = list(counts.keys())[0]
        top_qty = list(counts.values())[0]
        top_pct = top_qty / n * 100
        if top_pct > 40:
            insights.append(
                f"Em *{col}*, **'{top_val}'** representa **{top_pct:.0f}%** "
                f"dos registros ({top_qty:,} de {n:,})."
            )

    # Correlações relevantes
    corr = data.get("correlation")
    if corr is not None:
        cols = list(corr.columns)
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                if abs(val) >= CORR_THRESHOLD:
                    dir_  = "positiva" if val > 0 else "negativa"
                    intens = "forte" if abs(val) >= 0.8 else "moderada"
                    insights.append(
                        f"Correlação {intens} {dir_} (**{val:.2f}**) entre "
                        f"*{cols[i]}* e *{cols[j]}*."
                    )

    # Intervalos temporais
    for col, info in data.get("date_ranges", {}).items():
        insights.append(
            f"*{col}* cobre de **{info['min']}** a **{info['max']}** "
            f"({info['span_days']} dias)."
        )

    if not insights:
        insights.append(
            "Nenhuma anomalia detectada. Os dados estão consistentes e completos."
        )

    return insights


# ─────────────────────────────────────────────────────────────────────────────
# Geração de gráficos
# ─────────────────────────────────────────────────────────────────────────────

def _fig_to_base64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=CHART_DPI, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()


def chart_bar(labels: list, values: list, title: str) -> str:
    """Gráfico de barras horizontal para distribuição categórica."""
    n      = len(labels)
    colors = (_PALETTE * ((n // len(_PALETTE)) + 1))[:n]
    fig, ax = plt.subplots(figsize=(7, max(2.8, n * 0.55)))
    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1])
    ax.set_title(title, fontsize=11, fontweight="bold", pad=10, color="#0d1b4b")
    ax.set_xlabel("Quantidade", fontsize=9, color="#666")
    ax.spines[["top", "right"]].set_visible(False)
    ax.tick_params(axis="y", labelsize=9)
    mx = max(values) if values else 1
    for bar in bars:
        w = bar.get_width()
        ax.text(w + mx * 0.01, bar.get_y() + bar.get_height() / 2,
                str(int(w)), va="center", fontsize=8, color="#444")
    fig.tight_layout()
    return _fig_to_base64(fig)


def chart_hist_box(series: pd.Series, title: str) -> str:
    """Histograma + Boxplot lado a lado para análise de distribuição."""
    data = series.dropna()
    fig  = plt.figure(figsize=(9, 3.6), constrained_layout=True)
    gs   = gridspec.GridSpec(1, 2, width_ratios=[3, 1], wspace=0.28, figure=fig)
    ax_h = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    # Histograma
    ax_h.hist(data, bins=min(20, series.nunique()), color=_PALETTE[0],
              alpha=0.85, edgecolor="white")
    mean_v = data.mean()
    std_v  = data.std()
    ax_h.axvline(mean_v, color="#ef4444", linestyle="--", lw=1.8,
                 label=f"Média: {mean_v:.2f}")
    ax_h.axvline(mean_v + std_v, color="#f59e0b", linestyle=":", lw=1.2,
                 label=f"+1σ: {mean_v + std_v:.2f}")
    ax_h.axvline(mean_v - std_v, color="#f59e0b", linestyle=":", lw=1.2,
                 label=f"−1σ: {mean_v - std_v:.2f}")
    ax_h.set_title("Histograma", fontsize=10, fontweight="bold",
                   pad=6, color="#0d1b4b")
    ax_h.spines[["top", "right"]].set_visible(False)
    ax_h.legend(fontsize=7.5)

    # Boxplot
    bp = ax_b.boxplot(
        data, patch_artist=True, widths=0.55,
        boxprops=dict(facecolor=_PALETTE[1], color=_PALETTE[0]),
        medianprops=dict(color="#ef4444", linewidth=2.2),
        whiskerprops=dict(color=_PALETTE[0], linewidth=1.2),
        capprops=dict(color=_PALETTE[0], linewidth=1.2),
        flierprops=dict(marker="o", markerfacecolor="#ef4444",
                        markersize=4, alpha=0.5, linestyle="none"),
    )
    ax_b.set_title("Boxplot", fontsize=10, fontweight="bold",
                   pad=6, color="#0d1b4b")
    ax_b.set_xticks([])
    ax_b.spines[["top", "right"]].set_visible(False)

    fig.suptitle(title, fontsize=11, fontweight="bold", color="#0d1b4b")
    return _fig_to_base64(fig)


def chart_correlation(df_num: pd.DataFrame) -> str:
    """Mapa de calor de correlações (heatmap)."""
    corr = df_num.corr().round(2)
    size = max(4.5, len(corr) * 1.3)
    fig, ax = plt.subplots(figsize=(size, size * 0.85))
    im = ax.imshow(corr.values, cmap="RdYlBu_r", vmin=-1, vmax=1, aspect="auto")
    plt.colorbar(im, ax=ax, fraction=0.035, pad=0.04)
    labels = list(corr.columns)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=9)
    ax.set_yticklabels(labels, fontsize=9)
    for i in range(len(labels)):
        for j in range(len(labels)):
            val = corr.iloc[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(val) > 0.6 else "#333")
    ax.set_title("Correlação entre Variáveis Numéricas",
                 fontsize=11, fontweight="bold", pad=10, color="#0d1b4b")
    fig.tight_layout()
    return _fig_to_base64(fig)


def chart_trend(df: pd.DataFrame, date_col: str, title: str) -> str | None:
    """Gráfico de tendência: registros por mês ao longo do tempo."""
    try:
        tmp = df.copy()
        tmp["_periodo"] = tmp[date_col].dt.to_period("M").astype(str)
        monthly = tmp.groupby("_periodo").size().reset_index(name="qtd")
        if len(monthly) < 2:
            return None
        x = range(len(monthly))
        fig, ax = plt.subplots(figsize=(9, 3.4))
        ax.plot(x, monthly["qtd"], color=_PALETTE[0], lw=2.5,
                marker="o", markersize=5, zorder=3)
        ax.fill_between(x, monthly["qtd"], alpha=0.12, color=_PALETTE[0])
        ax.set_xticks(list(x))
        ax.set_xticklabels(monthly["_periodo"], rotation=30,
                           ha="right", fontsize=8)
        ax.set_ylabel("Registros", fontsize=9, color="#666")
        ax.set_title(title, fontsize=11, fontweight="bold",
                     pad=8, color="#0d1b4b")
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", linestyle="--", alpha=0.4)
        fig.tight_layout()
        return _fig_to_base64(fig)
    except Exception:
        return None


# ─────────────────────────────────────────────────────────────────────────────
# Construção do HTML (PDF)
# ─────────────────────────────────────────────────────────────────────────────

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
      <div class="cover-brand">{empresa}</div>
      <div class="cover-spacer"></div>
      <div class="cover-title">{title}</div>
      <div class="cover-subtitle">Relatório Analítico de Dados</div>
      <div class="cover-meta">
        <div class="cover-meta-item"><span>Data</span>{ts}</div>
        <div class="cover-meta-item"><span>Registros</span>{n:,}</div>
        <div class="cover-meta-item"><span>Colunas</span>{data['n_cols']}</div>
        <div class="cover-meta-item"><span>Qualidade</span>{grade} ({score}/100)</div>
      </div>
      <div class="cover-footer">Gerado por DataReport CLI</div>
    </div>
    <div style="page-break-after:always;"></div>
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
        ("Registros",        f"{n:,}",        "#2563eb"),
        ("Colunas",          str(data["n_cols"]), "#2563eb"),
        ("Completude",       f"{compl}%",     "#16a34a" if compl >= 95 else "#d97706"),
        ("Duplicatas",       f"{dupes} ({dupes_pct}%)",
                             "#16a34a" if dupes == 0 else "#dc2626"),
        ("Nota de Qualidade",f"{grade} ({score}/100)", grade_color),
        ("Colunas Numéricas",str(len(data["numeric_cols"])), "#2563eb"),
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

    # ── 4. Visão geral ────────────────────────────────────────────────────────
    body.append("<h2>Visão Geral</h2>")
    body.append(_html_table(
        ["Métrica", "Valor"],
        [
            ["Total de registros",             f"{n:,}"],
            ["Total de colunas",               str(data["n_cols"])],
            ["Colunas numéricas",              str(len(data["numeric_cols"]))],
            ["Colunas categóricas analisadas", str(len(data["categorical_cols"]))],
            ["Colunas de data/hora",           str(len(data["date_cols"]))],
            ["Completude dos dados",           f"{compl}%"],
            ["Linhas duplicadas",              str(dupes)],
            ["Colunas com dados ausentes",     str(len(data["null_summary"]))],
        ],
    ))

    # ── 5. Perfil das colunas ─────────────────────────────────────────────────
    body.append("<h2>Perfil das Colunas</h2>")
    body.append(_html_table(
        ["Coluna", "Tipo", "Completude", "Únicos", "Referência"],
        column_profile(df, data),
    ))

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

    # ── 8. Estatísticas numéricas ─────────────────────────────────────────────
    if "stats" in data:
        body.append("<h2>Estatísticas Numéricas</h2>")
        for col, metrics in data["stats"].items():
            body.append(f"<h3>{col}</h3>")
            rows = [
                [_STAT_LABELS.get(k, k), str(v) if v is not None else "—"]
                for k, v in metrics.items()
            ]
            body.append(_html_table(["Métrica", "Valor"], rows))
            body.append(_img_block(
                chart_hist_box(df[col], f"Distribuição — {col}"),
                f"Histograma e boxplot de {col}",
            ))

    # ── 9. Correlação ─────────────────────────────────────────────────────────
    if "correlation" in data:
        body.append("<h2>Correlação entre Variáveis Numéricas</h2>")
        body.append(_img_block(
            chart_correlation(df[data["numeric_cols"]]),
            "Escala: −1 = correlação negativa perfeita · +1 = correlação positiva perfeita",
        ))

    # ── 10. Distribuições categóricas ─────────────────────────────────────────
    if "distributions" in data:
        body.append("<h2>Distribuição por Categoria</h2>")
        for col, counts in data["distributions"].items():
            body.append(f"<h3>{col}</h3>")
            body.append(_html_table(
                ["Valor", "Quantidade", "Participação"],
                [[str(v), str(q), f"{q/n*100:.1f}%"] for v, q in counts.items()],
            ))
            body.append(_img_block(
                chart_bar(list(counts.keys()), list(counts.values()),
                          f"Top {len(counts)} — {col}"),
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

    return (
        f'<!DOCTYPE html><html lang="pt-BR">'
        f'<head><meta charset="UTF-8"><title>{title}</title></head>'
        f'<body>{"".join(body)}</body></html>'
    )


# ─────────────────────────────────────────────────────────────────────────────
# CSS do PDF
# ─────────────────────────────────────────────────────────────────────────────

_PDF_CSS = CSS(string="""
    @page {
        size: A4;
        margin: 0;
        @bottom-center {
            content: "DataReport  ·  Página " counter(page) " de " counter(pages);
            font-size: 10px; color: #9ca3af;
            font-family: Arial, sans-serif; margin-bottom: 14px;
        }
    }
    @page:first { @bottom-center { content: none; } }

    body { font-family: Arial, Helvetica, sans-serif; font-size: 12px;
           color: #1e1e2e; margin: 0; }

    /* Capa */
    .cover { width: 100%; height: 297mm;
             background: linear-gradient(155deg,#0d1b4b 0%,#1e40af 55%,#2563eb 100%);
             display: flex; flex-direction: column;
             padding: 60px 70px; box-sizing: border-box; color: white; }
    .cover-brand   { font-size: 13px; font-weight: 700; letter-spacing:.12em;
                     text-transform: uppercase; color: #93c5fd; }
    .cover-spacer  { flex: 1; }
    .cover-title   { font-size: 34px; font-weight: 700; line-height: 1.2; margin-bottom: 12px; }
    .cover-subtitle{ font-size: 16px; color: #bfdbfe; margin-bottom: 50px; }
    .cover-meta    { display: flex; gap: 40px; margin-bottom: 60px; }
    .cover-meta-item { display: flex; flex-direction: column; }
    .cover-meta-item span { font-size: 10px; text-transform: uppercase;
                            letter-spacing:.08em; color:#93c5fd; margin-bottom: 4px; }
    .cover-footer  { font-size: 11px; color: #93c5fd; }

    /* Índice */
    .toc { margin: 10px 55px 16px 55px; padding-left: 20px; }
    .toc li { padding: 5px 0; font-size: 12px; color: #1e1e2e;
              border-bottom: 1px dotted #d1d5db; }

    /* KPI grid */
    .kpi-table { width: calc(100% - 110px); border-collapse: collapse;
                 margin: 12px 55px 20px 55px; }
    .kpi-cell  { text-align: center; padding: 14px 10px;
                 border: 1px solid #e5e7eb; background: #f8faff;
                 border-radius: 4px; }
    .kpi-value { font-size: 20px; font-weight: 700; margin-bottom: 4px; }
    .kpi-label { font-size: 10px; color: #6b7280; text-transform: uppercase;
                 letter-spacing: .05em; }

    /* Títulos */
    h2 { font-size: 13.5px; font-weight: 700; color: #0d1b4b;
         background-color: #eef3ff; border-left: 4px solid #2563eb;
         padding: 7px 12px; margin: 32px 55px 12px 55px; }
    h3 { font-size: 12.5px; font-weight: 600; color: #2563eb;
         margin: 20px 55px 6px 55px; }

    /* Tabelas */
    table { width: calc(100% - 110px); border-collapse: collapse;
            margin: 0 55px 18px 55px; font-size: 11px; }
    th { background-color: #1e40af; color: white; font-weight: 600;
         padding: 8px 12px; text-align: left; }
    td { padding: 6px 12px; border-bottom: 1px solid #e5e7eb; color: #374151; }
    tr:nth-child(even) td { background-color: #f0f4ff; }
    tr:last-child td { border-bottom: 2px solid #2563eb; }

    /* Insights */
    ul.insights { margin: 0 55px 16px 55px; padding-left: 18px; }
    ul.insights li { margin-bottom: 8px; font-size: 11.5px; line-height: 1.65; }
    ul.insights li strong { color: #1e40af; }
    ul.insights li em { font-style: italic; color: #555; }

    /* Imagens */
    img { display: block; max-width: calc(100% - 110px); margin: 10px 55px; }
    .caption { text-align: center; font-size: 10px; color: #888;
               margin: 2px 55px 12px; }

    .report-footer { font-size: 10px; color: #9ca3af; text-align: center;
                     margin: 30px 0 20px; }
""")


def export_pdf(html: str, output_path: str) -> None:
    """Converte HTML para PDF com estilo corporativo."""
    HTML(string=html).write_pdf(output_path, stylesheets=[_PDF_CSS])


# ─────────────────────────────────────────────────────────────────────────────
# Construção do Markdown
# ─────────────────────────────────────────────────────────────────────────────

def _md_table(headers: list[str], rows: list[list]) -> list[str]:
    sep = "| " + " | ".join(["---"] * len(headers)) + " |"
    return (
        ["| " + " | ".join(headers) + " |", sep]
        + ["| " + " | ".join(str(c) for c in row) + " |" for row in rows]
    )


def build_markdown(
    data: dict[str, Any],
    title: str,
    insights: list[str],
    score: int,
    grade: str,
) -> str:
    """Gera versão Markdown do relatório (sem gráficos)."""
    n   = data["n_rows"]
    now = datetime.now().strftime("%d/%m/%Y às %H:%M")
    out: list[str] = []

    out += [f"# {title}", f"*Gerado em {now}*", "", "---", ""]

    out += [f"## Resumo Executivo", "",
            f"**Nota de Qualidade:** {grade} ({score}/100)",
            f"**Completude:** {data['completeness']}%",
            f"**Duplicatas:** {data['n_duplicates']}",
            ""]

    out += ["## Visão Geral", "", *_md_table(
        ["Métrica", "Valor"],
        [
            ["Total de registros",             f"{n:,}"],
            ["Total de colunas",               str(data["n_cols"])],
            ["Colunas numéricas",              str(len(data["numeric_cols"]))],
            ["Colunas categóricas analisadas", str(len(data["categorical_cols"]))],
            ["Completude",                     f"{data['completeness']}%"],
            ["Linhas duplicadas",              str(data["n_duplicates"])],
        ],
    ), ""]

    out += ["## Perfil das Colunas", "", *_md_table(
        ["Coluna", "Tipo", "Completude", "Únicos", "Referência"],
        column_profile(data["_df"], data),
    ), ""]

    out += ["## Insights Automáticos", ""]
    out += [f"- {i}" for i in insights]
    out.append("")

    if data["null_summary"]:
        out += ["## Dados Ausentes", "", *_md_table(
            ["Coluna", "Nulos", "% do Total"],
            [[col, str(c), f"{c/n*100:.1f}%"]
             for col, c in data["null_summary"].items()],
        ), ""]

    if "stats" in data:
        out += ["## Estatísticas Numéricas", ""]
        for col, metrics in data["stats"].items():
            rows = [[_STAT_LABELS.get(k, k), str(v) if v is not None else "—"]
                    for k, v in metrics.items()]
            out += [f"### {col}", "", *_md_table(["Métrica", "Valor"], rows), ""]

    if "distributions" in data:
        out += ["## Distribuição por Categoria", ""]
        for col, counts in data["distributions"].items():
            out += [f"### {col}", "", *_md_table(
                ["Valor", "Quantidade", "Participação"],
                [[str(v), str(q), f"{q/n*100:.1f}%"] for v, q in counts.items()],
            ), ""]

    out += ["---", "", "*Gerado por DataReport CLI*"]
    return "\n".join(out)


# ─────────────────────────────────────────────────────────────────────────────
# Exportação Excel (formatado)
# ─────────────────────────────────────────────────────────────────────────────

def _xl_header_style() -> tuple[PatternFill, Font, Alignment]:
    fill = PatternFill("solid", fgColor="1E40AF")
    font = Font(bold=True, color="FFFFFF", size=10)
    align = Alignment(horizontal="center", vertical="center", wrap_text=True)
    return fill, font, align


def _xl_auto_width(ws) -> None:
    for col in ws.columns:
        max_len = max(
            (len(str(cell.value)) for cell in col if cell.value is not None),
            default=8,
        )
        ws.column_dimensions[get_column_letter(col[0].column)].width = min(max_len + 4, 50)


def _xl_style_header(ws, n_cols: int) -> None:
    fill, font, align = _xl_header_style()
    thin = Side(style="thin", color="CBD5E1")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for cell in ws[1][:n_cols]:
        cell.fill, cell.font, cell.alignment, cell.border = fill, font, align, border


def export_excel(
    df: pd.DataFrame,
    data: dict[str, Any],
    insights: list[str],
    score: int,
    grade: str,
    path: str,
) -> None:
    """
    Exporta o relatório para Excel com abas formatadas:
        - Resumo: nota de qualidade e insights
        - Dados Completos: dataset original
        - Estatísticas: métricas por coluna numérica
        - Distribuição_<coluna>: top categorias
        - Correlação: matriz de correlação (se disponível)
    """
    with pd.ExcelWriter(path, engine="openpyxl") as writer:

        # Aba Resumo
        resumo_data = {
            "Métrica": [
                "Nota de Qualidade", "Pontuação", "Completude (%)",
                "Total de Registros", "Total de Colunas", "Linhas Duplicadas",
                "Colunas com Nulos", "Data de Geração",
            ],
            "Valor": [
                grade, score, data["completeness"],
                data["n_rows"], data["n_cols"], data["n_duplicates"],
                len(data["null_summary"]),
                datetime.now().strftime("%d/%m/%Y %H:%M"),
            ],
        }
        pd.DataFrame(resumo_data).to_excel(writer, sheet_name="Resumo", index=False)
        ws = writer.sheets["Resumo"]
        _xl_style_header(ws, 2)

        # Insights na aba Resumo
        row_start = len(resumo_data["Métrica"]) + 3
        ws.cell(row=row_start, column=1, value="Insights Automáticos").font = Font(
            bold=True, size=11, color="0D1B4B"
        )
        for i, insight in enumerate(insights, start=row_start + 1):
            ws.cell(row=i, column=1, value=f"• {insight}")
        _xl_auto_width(ws)

        # Dados completos
        df.to_excel(writer, sheet_name="Dados Completos", index=False)
        ws = writer.sheets["Dados Completos"]
        _xl_style_header(ws, len(df.columns))
        _xl_auto_width(ws)

        # Estatísticas
        if "stats" in data:
            stats_df = pd.DataFrame(data["stats"]).rename(index=_STAT_LABELS)
            stats_df.to_excel(writer, sheet_name="Estatísticas")
            ws = writer.sheets["Estatísticas"]
            _xl_style_header(ws, len(stats_df.columns) + 1)
            _xl_auto_width(ws)

        # Distribuições
        for col, counts in data.get("distributions", {}).items():
            dist_df = pd.DataFrame(counts.items(), columns=["Valor", "Quantidade"])
            dist_df["Participação (%)"] = (
                dist_df["Quantidade"] / data["n_rows"] * 100
            ).round(1)
            sheet_name = col[:31]
            dist_df.to_excel(writer, sheet_name=sheet_name, index=False)
            ws = writer.sheets[sheet_name]
            _xl_style_header(ws, 3)
            _xl_auto_width(ws)

        # Correlação
        if "correlation" in data:
            data["correlation"].to_excel(writer, sheet_name="Correlação")
            ws = writer.sheets["Correlação"]
            _xl_style_header(ws, len(data["correlation"].columns) + 1)
            _xl_auto_width(ws)


# ─────────────────────────────────────────────────────────────────────────────
# Interface de linha de comando
# ─────────────────────────────────────────────────────────────────────────────

def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="datareport",
        description=(
            "Ferramenta enterprise de análise de dados. "
            "Gera PDF (com gráficos e resumo executivo), Markdown e Excel formatado."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=(
            "Exemplos:\n"
            "  python main.py dados.csv\n"
            "  python main.py vendas.csv --titulo 'Relatório Q1 2025' --empresa 'Acme Corp'\n"
            "  python main.py dados.csv --out-pdf relatorio.pdf --out-xlsx relatorio.xlsx\n"
        ),
    )
    parser.add_argument("csv",
        help="Caminho para o arquivo CSV de entrada")
    parser.add_argument("--titulo", default="Relatório de Dados", metavar="TITULO",
        help="Título exibido no relatório")
    parser.add_argument("--empresa", default="DataReport", metavar="NOME",
        help="Nome da empresa exibido na capa e rodapé")
    parser.add_argument("--out-md",   default="relatorio.md",   metavar="ARQUIVO",
        help="Saída Markdown  (padrão: relatorio.md)")
    parser.add_argument("--out-pdf",  default="relatorio.pdf",  metavar="ARQUIVO",
        help="Saída PDF       (padrão: relatorio.pdf)")
    parser.add_argument("--out-xlsx", default="relatorio.xlsx", metavar="ARQUIVO",
        help="Saída Excel     (padrão: relatorio.xlsx)")
    return parser.parse_args()


def main() -> None:
    args     = _parse_args()
    csv_path = Path(args.csv)

    if not csv_path.exists():
        log.error("Arquivo não encontrado: %s", csv_path)
        sys.exit(1)

    log.info("Lendo arquivo: %s", csv_path)
    try:
        df = _read_csv_smart(csv_path)
    except Exception as exc:
        log.error("Falha ao ler o CSV: %s", exc)
        sys.exit(1)

    if df.empty:
        log.error("O arquivo CSV está vazio.")
        sys.exit(1)

    log.info("Dados carregados — %d registros, %d colunas", len(df), len(df.columns))

    log.info("Analisando dados...")
    data = analyze(df)
    if data["skipped_cols"]:
        log.info("Colunas ignoradas (alta cardinalidade): %s",
                 ", ".join(data["skipped_cols"]))

    log.info("Calculando nota de qualidade...")
    score, grade, grade_color = quality_score(df, data)
    log.info("Qualidade dos dados: %s (%d/100)", grade, score)

    log.info("Gerando insights automáticos...")
    insights = generate_insights(data)
    log.info("%d insight(s) detectado(s)", len(insights))

    log.info("Gerando Markdown...")
    md_text = build_markdown(data, args.titulo, insights, score, grade)
    Path(args.out_md).write_text(md_text, encoding="utf-8")
    log.info("Markdown salvo em: %s", args.out_md)

    log.info("Gerando PDF com gráficos...")
    html = build_html(data, args.titulo, insights, args.empresa, score, grade, grade_color)
    export_pdf(html, args.out_pdf)
    log.info("PDF salvo em: %s", args.out_pdf)

    log.info("Gerando Excel formatado...")
    export_excel(df, data, insights, score, grade, args.out_xlsx)
    log.info("Excel salvo em: %s", args.out_xlsx)

    log.info("Concluído com sucesso.")


if __name__ == "__main__":
    main()
