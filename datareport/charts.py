"""Gráficos matplotlib (barras, histograma, pizza, linha, correlação)."""
import base64
import io

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
import pandas as pd

from .config import CHART_DPI, PALETTE


def _fig_to_base64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=CHART_DPI, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode()


def chart_bar(labels: list, values: list, title: str) -> str:
    """Gráfico de barras horizontal para distribuição categórica."""
    n      = len(labels)
    colors = (PALETTE * ((n // len(PALETTE)) + 1))[:n]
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
    ax_h.hist(data, bins=min(20, series.nunique()), color=PALETTE[0],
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
        boxprops=dict(facecolor=PALETTE[1], color=PALETTE[0], linewidth=1.5),
        medianprops=dict(color="#ffffff", linewidth=2.5),
        whiskerprops=dict(color="#aaaaaa", linewidth=1.2),
        capprops=dict(color="#aaaaaa", linewidth=1.2),
        flierprops=dict(marker="o", markerfacecolor=PALETTE[2],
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
        ax.plot(x, monthly["qtd"], color=PALETTE[0], lw=2.5,
                marker="o", markersize=6, zorder=3,
                markerfacecolor="#ffffff", markeredgecolor=PALETTE[0],
                markeredgewidth=1.5)
        ax.fill_between(x, monthly["qtd"], alpha=0.2, color=PALETTE[0])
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
    colors = (PALETTE * ((len(labels) // len(PALETTE)) + 1))[:len(labels)]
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
    ax.plot(data.index, data.values, color=PALETTE[2], lw=1.5,
            alpha=0.9, zorder=3)
    ax.fill_between(data.index, data.values,
                    alpha=0.15, color=PALETTE[2])
    # Linha de média móvel
    if len(data) >= 10:
        window = max(5, len(data) // 20)
        ma = data.rolling(window=window, center=True).mean()
        ax.plot(ma.index, ma.values, color=PALETTE[0],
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
