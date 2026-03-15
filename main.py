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
import json
import requests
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

_PALETTE = ["#f59e0b", "#ef4444", "#10b981", "#3b82f6",
            "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"]


# Logo da empresa em base64
_LOGO_B64 = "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"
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

MAX_ROWS_FULL   = 50_000   # acima disso, usa amostragem
SAMPLE_ROWS     = 10_000   # tamanho da amostra para CSVs grandes

def _read_csv_smart(path: Path) -> pd.DataFrame:
    """Detecta automaticamente o formato do arquivo (CSV ou Excel).
    Para arquivos muito grandes, usa amostragem aleatória (max 10k linhas)."""
    suffix = path.suffix.lower()

    # ── Excel (.xlsx / .xls) ──────────────────────────────────────────────────
    if suffix in (".xlsx", ".xls"):
        log.info("Excel detectado: %s", path.name)
        try:
            xl = pd.ExcelFile(path)
            # Se tiver múltiplas abas, usa a primeira não vazia
            df_full = None
            for sheet in xl.sheet_names:
                df_tmp = xl.parse(sheet)
                if not df_tmp.empty and len(df_tmp.columns) > 1:
                    df_full = df_tmp
                    log.info("Aba selecionada: '%s'", sheet)
                    break
            if df_full is None:
                raise ValueError("Nenhuma aba válida encontrada no Excel.")
        except Exception as e:
            raise ValueError(f"Não foi possível ler o Excel: {e}")

        if len(df_full) > MAX_ROWS_FULL:
            log.warning(
                "Excel grande (%d linhas) — usando amostra de %d linhas.",
                len(df_full), SAMPLE_ROWS
            )
            df_full = df_full.sample(n=SAMPLE_ROWS, random_state=42)
            df_full = df_full.reset_index(drop=True)
        return df_full

    # ── CSV ───────────────────────────────────────────────────────────────────
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        for sep in (",", ";", "\t", "|"):
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc, engine="python",
                                 nrows=5)
                if len(df.columns) > 1:
                    log.info("CSV detectado: separador=%r  encoding=%s", sep, enc)
                    df_full = pd.read_csv(path, sep=sep, encoding=enc,
                                          engine="python")
                    if len(df_full) > MAX_ROWS_FULL:
                        log.warning(
                            "CSV grande (%d linhas) — usando amostra de %d linhas.",
                            len(df_full), SAMPLE_ROWS
                        )
                        df_full = df_full.sample(n=SAMPLE_ROWS, random_state=42)
                        df_full = df_full.reset_index(drop=True)
                    return df_full
            except Exception:
                continue
    raise ValueError("Não foi possível ler o arquivo. Verifique o formato.")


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
    """Gera observações automáticas com linguagem simples para o cliente final."""
    insights: list[str] = []
    df: pd.DataFrame = data["_df"]
    n = data["n_rows"]

    # Duplicatas
    if data["n_duplicates"] > 0:
        pct = data["n_duplicates"] / n * 100
        insights.append(
            f"**{data['n_duplicates']} registro(s) duplicado(s)** encontrado(s) "
            f"({pct:.1f}% do total) — recomendamos revisar esses dados."
        )

    # Dados ausentes críticos
    for col, count in data["null_summary"].items():
        pct = count / n * 100
        if pct > 20:
            insights.append(
                f"**Atenção:** a coluna *{col}* está com **{pct:.0f}%** dos dados vazios "
                f"— isso pode afetar a qualidade da análise."
            )

    # Outliers — linguagem simples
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
                f"A coluna *{col}* possui **{outliers} valor(es) muito fora do padrão** "
                f"— podem ser erros de digitação ou casos especiais que merecem atenção."
            )

        # Variabilidade alta — linguagem simples
        if mean != 0:
            cv = abs(std / mean) * 100
            if cv > 80:
                insights.append(
                    f"Os valores de *{col}* variam bastante "
                    f"(de {s.min():.2f} a {s.max():.2f}) — há grande diversidade nessa coluna."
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

    # Correlações — apenas as mais úteis e em linguagem simples
    corr = data.get("correlation")
    if corr is not None:
        cols = list(corr.columns)
        seen = set()
        for i in range(len(cols)):
            for j in range(i + 1, len(cols)):
                val = corr.iloc[i, j]
                # Ignora correlações óbvias (preço e custo, id sequencial, etc.)
                pair = tuple(sorted([cols[i], cols[j]]))
                if pair in seen:
                    continue
                seen.add(pair)
                if abs(val) >= 0.8 and val != 1.0:
                    dir_ = "aumenta" if val > 0 else "diminui"
                    insights.append(
                        f"Quando *{cols[i]}* sobe, *{cols[j]}* tende a **{dir_} junto** — "
                        f"existe uma relação forte entre essas duas variáveis."
                    )

    # Intervalos temporais
    for col, info in data.get("date_ranges", {}).items():
        insights.append(
            f"*{col}* cobre de **{info['min']}** a **{info['max']}** "
            f"({info['span_days']} dias)."
        )

    # Coluna numérica com todos os valores iguais
    for col in data["numeric_cols"]:
        if data["_df"][col].nunique() == 1:
            insights.append(
                f"A coluna *{col}* possui **todos os valores iguais** "
                f"({data['_df'][col].iloc[0]}) — não agrega informação à análise."
            )

    # Dominância muito alta em categórica
    for col, counts in data.get("distributions", {}).items():
        top_val = list(counts.keys())[0]
        top_qty = list(counts.values())[0]
        top_pct = top_qty / n * 100
        if top_pct > 60:
            insights.append(
                f"Em *{col}*, **'{top_val}'** representa **{top_pct:.0f}%** dos registros "
                f"— é o valor mais frequente com grande destaque."
            )

    if not insights:
        insights.append(
            "Nenhuma anomalia detectada. Os dados estão consistentes e completos."
        )

    return insights



# ─────────────────────────────────────────────────────────────────────────────
# Análise Inteligente via Claude API
# ─────────────────────────────────────────────────────────────────────────────

def generate_ai_analysis(data: dict, title: str, empresa: str) -> str:
    """Gera análise em linguagem natural via API da Anthropic."""
    import os
    api_key = os.environ.get("ANTHROPIC_API_KEY", "")
    if not api_key:
        return "⚠️ Chave API não configurada no servidor."

    df = data["_df"]
    n  = data["n_rows"]

    resumo = f"Empresa: {empresa}\nRelatório: {title}\nTotal de registros: {n}\n\n"

    if data.get("distributions"):
        resumo += "Distribuições:\n"
        for col, counts in list(data["distributions"].items())[:6]:
            top = list(counts.items())[:3]
            resumo += f"  {col}: " + ", ".join(f"{k}={v}" for k, v in top) + "\n"

    if data.get("stats"):
        resumo += "\nEstatísticas:\n"
        for col, metrics in list(data["stats"].items())[:5]:
            resumo += f"  {col}: média={metrics.get('mean','')}, min={metrics.get('min','')}, max={metrics.get('max','')}\n"

    resumo += f"\nCompletude: {data['completeness']}% | Duplicados: {data['n_duplicates']}"

    prompt = (
        "Você é um analista de negócios. Analise os dados abaixo e escreva "
        "um parágrafo de análise executiva em português simples para o dono do negócio. "
        "Foque no que está indo bem, o que merece atenção e uma recomendação prática. "
        "Máximo 5 frases. Sem termos técnicos.\n\nDados:\n" + resumo
    )

    try:
        resp = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": "claude-sonnet-4-5",
                "max_tokens": 400,
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=30
        )
        if resp.status_code == 200:
            return resp.json()["content"][0]["text"].strip()
        else:
            return f"⚠️ API retornou status {resp.status_code}: {resp.text[:200]}"
    except Exception as e:
        return f"⚠️ Erro ao gerar análise IA: {str(e)[:150]}"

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
    fig, ax = plt.subplots(figsize=(7, max(2.8, n * 0.55)),
                           facecolor="#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    bars = ax.barh(labels[::-1], values[::-1], color=colors[::-1],
                   edgecolor="none", height=0.6)
    ax.set_title(title, fontsize=12, fontweight="bold", pad=14,
                 color="#ffffff")
    ax.set_xlabel("Quantidade", fontsize=9, color="#aaaaaa")
    ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
    ax.tick_params(axis="y", labelsize=9, colors="#cccccc")
    ax.tick_params(axis="x", labelsize=8, colors="#888888")
    ax.xaxis.grid(True, color="#333355", linewidth=0.5, linestyle="--")
    ax.set_axisbelow(True)
    mx = max(values) if values else 1
    for bar, color in zip(bars, colors[::-1]):
        w = bar.get_width()
        ax.text(w + mx * 0.015, bar.get_y() + bar.get_height() / 2,
                str(int(w)), va="center", fontsize=8,
                color="#ffffff", fontweight="bold")
    fig.tight_layout(pad=1.5)
    return _fig_to_base64(fig)


def chart_hist_box(series: pd.Series, title: str) -> str:
    """Histograma + Boxplot lado a lado para análise de distribuição."""
    data = series.dropna()
    fig  = plt.figure(figsize=(9, 3.6), constrained_layout=True,
                      facecolor="#1a1a2e")
    gs   = gridspec.GridSpec(1, 2, width_ratios=[3, 1], wspace=0.28, figure=fig)
    ax_h = fig.add_subplot(gs[0])
    ax_b = fig.add_subplot(gs[1])

    for ax in [ax_h, ax_b]:
        ax.set_facecolor("#16213e")
        ax.spines[["top", "right", "left", "bottom"]].set_color("#333355")
        ax.tick_params(colors="#aaaaaa", labelsize=8)

    # Histograma
    ax_h.hist(data, bins=min(20, series.nunique()), color=_PALETTE[0],
              alpha=0.9, edgecolor="#1a1a2e", linewidth=0.5)
    mean_v = data.mean()
    std_v  = data.std()
    ax_h.axvline(mean_v, color="#ff4d6d", linestyle="--", lw=1.8,
                 label=f"Média: {mean_v:.2f}")
    ax_h.axvline(mean_v + std_v, color="#ffd60a", linestyle=":", lw=1.2,
                 label=f"+1σ: {mean_v + std_v:.2f}")
    ax_h.axvline(mean_v - std_v, color="#ffd60a", linestyle=":", lw=1.2,
                 label=f"−1σ: {mean_v - std_v:.2f}")
    ax_h.set_title("Histograma", fontsize=10, fontweight="bold",
                   pad=8, color="#ffffff")
    ax_h.yaxis.grid(True, color="#333355", linewidth=0.5, linestyle="--")
    ax_h.set_axisbelow(True)
    legend = ax_h.legend(fontsize=7.5, facecolor="#0f3460",
                         edgecolor="#333355", labelcolor="#ffffff")

    # Boxplot
    ax_b.boxplot(
        data, patch_artist=True, widths=0.55,
        boxprops=dict(facecolor=_PALETTE[1], color=_PALETTE[0], linewidth=1.5),
        medianprops=dict(color="#ffffff", linewidth=2.5),
        whiskerprops=dict(color="#aaaaaa", linewidth=1.2),
        capprops=dict(color="#aaaaaa", linewidth=1.2),
        flierprops=dict(marker="o", markerfacecolor=_PALETTE[2],
                        markersize=4, alpha=0.7, linestyle="none",
                        markeredgecolor="none"),
    )
    ax_b.set_title("Boxplot", fontsize=10, fontweight="bold",
                   pad=8, color="#ffffff")
    ax_b.set_xticks([])

    fig.suptitle(title, fontsize=11, fontweight="bold", color="#ffffff", y=1.01)
    return _fig_to_base64(fig)


def chart_correlation(df_num: pd.DataFrame) -> str:
    """Mapa de calor de correlações (heatmap)."""
    corr = df_num.corr().round(2)
    size = max(4.5, len(corr) * 1.3)
    fig, ax = plt.subplots(figsize=(size, size * 0.85), facecolor="#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    im = ax.imshow(corr.values, cmap="plasma", vmin=-1, vmax=1, aspect="auto")
    cbar = plt.colorbar(im, ax=ax, fraction=0.035, pad=0.04)
    cbar.ax.yaxis.set_tick_params(color="#aaaaaa", labelsize=8)
    plt.setp(cbar.ax.yaxis.get_ticklabels(), color="#aaaaaa")
    cbar.outline.set_edgecolor("#333355")
    labels = list(corr.columns)
    ax.set_xticks(range(len(labels)))
    ax.set_yticks(range(len(labels)))
    ax.set_xticklabels(labels, rotation=35, ha="right", fontsize=9, color="#cccccc")
    ax.set_yticklabels(labels, fontsize=9, color="#cccccc")
    ax.spines[["top", "right", "left", "bottom"]].set_color("#333355")
    for i in range(len(labels)):
        for j in range(len(labels)):
            val = corr.iloc[i, j]
            ax.text(j, i, f"{val:.2f}", ha="center", va="center", fontsize=8,
                    color="white" if abs(val) > 0.3 else "#333",
                    fontweight="bold")
    ax.set_title("Correlação entre Variáveis Numéricas",
                 fontsize=11, fontweight="bold", pad=12, color="#ffffff")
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
        fig, ax = plt.subplots(figsize=(9, 3.4), facecolor="#1a1a2e")
        ax.set_facecolor("#16213e")
        ax.plot(x, monthly["qtd"], color=_PALETTE[0], lw=2.5,
                marker="o", markersize=6, zorder=3,
                markerfacecolor="#ffffff", markeredgecolor=_PALETTE[0],
                markeredgewidth=1.5)
        ax.fill_between(x, monthly["qtd"], alpha=0.2, color=_PALETTE[0])
        ax.set_xticks(list(x))
        ax.set_xticklabels(monthly["_periodo"], rotation=30,
                           ha="right", fontsize=8, color="#aaaaaa")
        ax.set_ylabel("Registros", fontsize=9, color="#aaaaaa")
        ax.set_title(title, fontsize=11, fontweight="bold",
                     pad=10, color="#ffffff")
        ax.spines[["top", "right", "left", "bottom"]].set_color("#333355")
        ax.tick_params(colors="#aaaaaa")
        ax.yaxis.grid(True, color="#333355", linewidth=0.5, linestyle="--")
        ax.set_axisbelow(True)
        fig.tight_layout()
        return _fig_to_base64(fig)
    except Exception:
        return None



def chart_pie(labels: list, values: list, title: str) -> str:
    """Gráfico de pizza para colunas com poucos valores únicos (≤ 6)."""
    colors = (_PALETTE * ((len(labels) // len(_PALETTE)) + 1))[:len(labels)]
    fig, ax = plt.subplots(figsize=(6, 4.5), facecolor="#1a1a2e")
    ax.set_facecolor("#1a1a2e")
    wedges, texts, autotexts = ax.pie(
        values, labels=labels, colors=colors,
        autopct="%1.1f%%", startangle=140,
        pctdistance=0.78, labeldistance=1.12,
        wedgeprops=dict(width=0.6, edgecolor="#1a1a2e", linewidth=2),
    )
    for t in texts:
        t.set_color("#cccccc")
        t.set_fontsize(9)
    for at in autotexts:
        at.set_color("#ffffff")
        at.set_fontsize(8)
        at.set_fontweight("bold")
    ax.set_title(title, fontsize=11, fontweight="bold",
                 pad=14, color="#ffffff")
    fig.tight_layout()
    return _fig_to_base64(fig)



def chart_line(series: pd.Series, title: str) -> str:
    """Gráfico de linha mostrando a evolução dos valores ao longo dos registros."""
    data = series.dropna().reset_index(drop=True)
    if len(data) > 500:
        data = data.iloc[::len(data)//500]  # amostragem para performance
    fig, ax = plt.subplots(figsize=(9, 3.2), facecolor="#1a1a2e")
    ax.set_facecolor("#16213e")
    ax.plot(data.index, data.values, color=_PALETTE[2], lw=1.5,
            alpha=0.9, zorder=3)
    ax.fill_between(data.index, data.values,
                    alpha=0.15, color=_PALETTE[2])
    # Linha de média móvel
    if len(data) >= 10:
        window = max(5, len(data) // 20)
        ma = data.rolling(window=window, center=True).mean()
        ax.plot(ma.index, ma.values, color=_PALETTE[0],
                lw=2, linestyle="--", label=f"Média móvel ({window})")
        ax.legend(fontsize=8, facecolor="#0f3460",
                  edgecolor="#333355", labelcolor="#ffffff")
    ax.set_title(title, fontsize=11, fontweight="bold",
                 pad=10, color="#ffffff")
    ax.set_xlabel("Índice do registro", fontsize=9, color="#aaaaaa")
    ax.set_ylabel("Valor", fontsize=9, color="#aaaaaa")
    ax.spines[["top", "right", "left", "bottom"]].set_color("#333355")
    ax.tick_params(colors="#aaaaaa", labelsize=8)
    ax.yaxis.grid(True, color="#333355", linewidth=0.5, linestyle="--")
    ax.set_axisbelow(True)
    fig.tight_layout()
    return _fig_to_base64(fig)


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
      <div class="cover-top">
        <img src="data:image/png;base64,{_LOGO_B64}" class="cover-logo" alt="Logo">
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

    ai_text = generate_ai_analysis(data, title, empresa)
    ai_html = ""
    if ai_text:
        ai_html = (
            '<div class="ai-block">' +
            '<div class="ai-label">🤖 Análise Inteligente</div>' +
            f'<div class="ai-text">{ai_text}</div>' +
            '</div>'
        )

    body.append(f"""
    <h2>Resumo Executivo</h2>
    <table class="kpi-table"><tr>{kpi_cells}</tr></table>
    {ai_html}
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

    /* Capa */
    .cover { width: 100%; height: 297mm;
             background: linear-gradient(155deg,#000000 0%,#1a1a1a 60%,#2d2d2d 100%);
             display: flex; flex-direction: column;
             padding: 60px 70px; box-sizing: border-box; color: white; }
    .cover-top     { display: flex; align-items: center; gap: 18px; }
    .cover-logo    { width: 64px; height: 64px; object-fit: contain;
                     border-radius: 12px; background: rgba(255,255,255,0.08);
                     padding: 6px; }
    .cover-brand   { font-size: 13px; font-weight: 700; letter-spacing:.12em;
                     text-transform: uppercase; color: #cccccc; }
    .cover-spacer  { flex: 1; }
    .cover-title   { font-size: 34px; font-weight: 700; line-height: 1.2; margin-bottom: 12px; }
    .cover-subtitle{ font-size: 16px; color: #aaaaaa; margin-bottom: 50px; }
    .cover-meta    { display: flex; gap: 40px; margin-bottom: 60px; }
    .cover-meta-item { display: flex; flex-direction: column; }
    .cover-meta-item span { font-size: 10px; text-transform: uppercase;
                            letter-spacing:.08em; color:#999999; margin-bottom: 4px; }
    .cover-footer  { font-size: 11px; color: #888888; }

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
    h2 { font-size: 13.5px; font-weight: 700; color: #111111;
         background-color: #f2f2f2; border-left: 4px solid #111111;
         padding: 7px 12px; margin: 32px 55px 12px 55px; }
    h3 { font-size: 12.5px; font-weight: 600; color: #333333;
         margin: 20px 55px 6px 55px; }

    /* Tabelas */
    table { width: calc(100% - 110px); border-collapse: collapse;
            margin: 0 55px 18px 55px; font-size: 11px; }
    th { background-color: #111111; color: white; font-weight: 600;
         padding: 8px 12px; text-align: left; }
    td { padding: 6px 12px; border-bottom: 1px solid #e5e7eb; color: #374151; }
    tr:nth-child(even) td { background-color: #f5f5f5; }
    tr:last-child td { border-bottom: 2px solid #111111; }

    /* Insights */
    ul.insights { margin: 0 55px 16px 55px; padding-left: 18px; }
    ul.insights li { margin-bottom: 8px; font-size: 11.5px; line-height: 1.65; }
    ul.insights li strong { color: #111111; }
    ul.insights li em { font-style: italic; color: #555; }

    /* Imagens */
    img { display: block; max-width: calc(100% - 110px); margin: 10px 55px; }
    .caption { text-align: center; font-size: 10px; color: #888;
               margin: 2px 55px 12px; }

    .report-footer { font-size: 10px; color: #9ca3af; text-align: center;
                     margin: 30px 0 20px; }
    .ai-block { margin: 16px 55px 20px 55px; padding: 16px 20px;
                background: #f0f7ff; border-left: 4px solid #111111;
                border-radius: 0 8px 8px 0; }
    .ai-label { font-size: 10px; font-weight: 700; color: #111111;
                text-transform: uppercase; letter-spacing: .08em; margin-bottom: 8px; }
    .ai-text  { font-size: 11.5px; color: #1e1e2e; line-height: 1.7; }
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
    fill = PatternFill("solid", fgColor="111111")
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
    thin = Side(style="thin", color="333333")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)
    for cell in ws[1][:n_cols]:
        cell.fill, cell.font, cell.alignment, cell.border = fill, font, align, border
    # Zebra striping nas linhas de dados
    gray_fill  = PatternFill("solid", fgColor="F5F5F5")
    white_fill = PatternFill("solid", fgColor="FFFFFF")
    for row_idx, row in enumerate(ws.iter_rows(min_row=2), start=2):
        row_fill = gray_fill if row_idx % 2 == 0 else white_fill
        for cell in row[:n_cols]:
            if cell.fill.fgColor.rgb in ("00000000", "FFFFFFFF", "F5F5F5"):
                cell.fill = row_fill


def export_excel(
    df: pd.DataFrame,
    data: dict[str, Any],
    insights: list[str],
    score: int,
    grade: str,
    path: str,
    ai_analysis: str = "",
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
            bold=True, size=11, color="111111"
        )
        for i, insight in enumerate(insights, start=row_start + 1):
            ws.cell(row=i, column=1, value=f"• {insight}")
        _xl_auto_width(ws)

        # Aba Análise IA (se disponível)
        if ai_analysis:
            ws_ai = writer.book.create_sheet("🤖 Análise IA", 0)
            ws_ai.sheet_view.showGridLines = False
            # Fundo preto no título
            title_cell = ws_ai.cell(row=1, column=1, value="🤖 ANÁLISE INTELIGENTE")
            title_cell.font = Font(bold=True, size=14, color="F5C842")
            title_cell.fill = PatternFill("solid", fgColor="111111")
            title_cell.alignment = Alignment(horizontal="left", vertical="center", indent=1)
            ws_ai.row_dimensions[1].height = 36
            ws_ai.merge_cells("A1:B1")

            # Texto da análise
            ws_ai.cell(row=3, column=1, value=ai_analysis).font = Font(size=11, color="111111")
            ws_ai.cell(row=3, column=1).alignment = Alignment(
                wrap_text=True, vertical="top"
            )
            ws_ai.row_dimensions[3].height = max(60, len(ai_analysis) // 3)
            ws_ai.column_dimensions["A"].width = 80

            # Rodapé
            ws_ai.cell(row=6, column=1, value="Gerado por J.S-Auto.py com IA").font = Font(
                size=9, color="888888", italic=True
            )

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
# HTML Interativo (Plotly + DataTables)
# ─────────────────────────────────────────────────────────────────────────────

def build_html_interactive(
    data: dict[str, Any],
    title: str,
    insights: list[str],
    empresa: str,
    score: int,
    grade: str,
    grade_color: str,
    ai_analysis: str = "",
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

    ai_block_html = ""
    if ai_analysis:
        ai_block_html = (
            '<div style="background:#1a1a2e;border:1px solid #f5c842;'
            'border-radius:10px;padding:20px 24px;margin-top:16px;">' +
            '<div style="font-size:11px;font-weight:700;color:#f5c842;' +
            'text-transform:uppercase;letter-spacing:.08em;margin-bottom:10px;">' +
            '🤖 Análise Inteligente</div>' +
            '<div style="font-size:14px;color:#e0e0e0;line-height:1.8;">' +
            ai_analysis +
            '</div></div>'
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
  <img src="data:image/png;base64,{_LOGO_B64}" class="header-logo" alt="Logo">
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
    {ai_block_html}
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
    parser.add_argument("--out-html", default="relatorio.html", metavar="ARQUIVO",
        help="Saída HTML      (padrão: relatorio.html)")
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

    log.info("Gerando análise inteligente...")
    ai_analysis = generate_ai_analysis(data, args.titulo, args.empresa)
    if ai_analysis:
        log.info("Análise IA gerada!")
    else:
        log.info("Análise IA indisponível (sem ANTHROPIC_API_KEY).")

    log.info("Gerando Markdown...")
    md_text = build_markdown(data, args.titulo, insights, score, grade)
    if ai_analysis:
        md_text = "## 🤖 Análise Inteligente\n\n" + ai_analysis + "\n\n---\n\n" + md_text
    Path(args.out_md).write_text(md_text, encoding="utf-8")
    log.info("Markdown salvo em: %s", args.out_md)

    log.info("Gerando PDF com gráficos...")
    html = build_html(data, args.titulo, insights, args.empresa, score, grade, grade_color)
    export_pdf(html, args.out_pdf)
    log.info("PDF salvo em: %s", args.out_pdf)

    log.info("Gerando Excel formatado...")
    export_excel(df, data, insights, score, grade, args.out_xlsx, ai_analysis)
    log.info("Excel salvo em: %s", args.out_xlsx)

    log.info("Gerando HTML interativo...")
    html_interactive = build_html_interactive(data, args.titulo, insights, args.empresa, score, grade, grade_color, ai_analysis)
    Path(args.out_html).write_text(html_interactive, encoding="utf-8")
    log.info("HTML salvo em: %s", args.out_html)

    log.info("Concluído com sucesso.")


if __name__ == "__main__":
    main()
