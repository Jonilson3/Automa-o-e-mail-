"""Versão Markdown do relatório."""
from datetime import datetime
from typing import Any

from .analysis import column_profile
from .config import STAT_LABELS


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
            rows = [[STAT_LABELS.get(k, k), str(v) if v is not None else "—"]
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
