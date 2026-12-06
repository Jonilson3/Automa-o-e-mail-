"""Análise dos dados: estatísticas, nota de qualidade, perfil e insights."""
from typing import Any

import pandas as pd

from .config import (
    CORR_THRESHOLD, OUTLIER_SIGMA, QUALITY_GRADES, TOP_N_CATEGORIES,
    UNIQUE_RATIO_THRESHOLD,
)
from .errors import DataReportError  # noqa: F401  (re-export p/ conveniência)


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
            converted = pd.to_datetime(df[col])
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

    for threshold, grade, color in QUALITY_GRADES:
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
# Geração de gráficos
# ─────────────────────────────────────────────────────────────────────────────
