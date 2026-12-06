"""Resumo do relatório (summary.json).

É o que a API devolve dentro do ZIP junto com os 4 arquivos, e o que
o Apps Script usa para escrever um e-mail de resposta com números —
sem precisar abrir nenhum anexo.
"""
import json
from datetime import datetime
from pathlib import Path
from typing import Any


def build_summary(data: dict[str, Any], title: str, empresa: str,
                  score: int, grade: str, insights: list[str]) -> dict[str, Any]:
    """Monta o resumo em dict (JSON-safe, ensure_ascii na escrita)."""
    df = data["_df"]
    totals: dict[str, float] = {}
    for col in data["numeric_cols"]:
        try:
            totals[col] = round(float(df[col].sum()), 2)
        except (TypeError, ValueError):
            continue

    top_category = None
    for col, counts in (data.get("distributions") or {}).items():
        if not counts:
            continue
        value = next(iter(counts))
        qty = counts[value]
        top_category = {
            "coluna": col, "valor": str(value), "quantidade": int(qty),
            "percentual": round(qty / data["n_rows"] * 100, 1) if data["n_rows"] else 0,
        }
        break

    return {
        "titulo": title,
        "empresa": empresa,
        "gerado_em": datetime.now().strftime("%d/%m/%Y às %H:%M"),
        "registros": int(data["n_rows"]),
        "colunas": int(data["n_cols"]),
        "qualidade_nota": int(score),
        "qualidade_letra": grade,
        "completude_pct": data["completeness"],
        "duplicatas": int(data["n_duplicates"]),
        "totais_numericos": totals,
        "categoria_destaque": top_category,
        "insights_principais": insights[:3],
    }


def write_summary(summary: dict[str, Any], path: str | Path) -> None:
    Path(path).write_text(
        json.dumps(summary, ensure_ascii=True, indent=2), encoding="utf-8")
