"""Resumo do relatório (summary.json).

É o que a API devolve dentro do ZIP junto com os 4 arquivos, e o que
o Apps Script usa para escrever um e-mail de resposta com números —
sem precisar abrir nenhum anexo.
"""
import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path
from typing import Any

# v2.1: o e-mail de resposta mostra os 2 primeiros totais deste dict, e
# antes eles vinham na ordem das colunas — "ID" e "Quantidade" ganhavam
# do "Total" em dinheiro. Agora os totais são escolhidos e ordenados:
#   1º a melhor coluna de dinheiro (ex.: Total);
#   2º a primeira coluna numérica restante na ordem original (ex.: Quantidade).
# Colunas de ID nunca entram (somar um identificador não faz sentido) e
# preço unitário não lidera o resumo: somar preço unitário não é um total
# de vendas, então ele só aparece se não houver coluna de dinheiro melhor
# nem outra numérica para preencher.
_MAX_TOTAIS = 2


def _sem_acento(texto: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFKD", texto)
        if not unicodedata.combining(c)).lower()


def _eh_id(nome: str) -> bool:
    """True para colunas de identificador: ID, codigo, *_id, '... id'."""
    n = _sem_acento(nome).strip()
    return n in ("id", "codigo") or n.endswith("_id") or n.endswith(" id")


def _rank_dinheiro(nome: str) -> int | None:
    """Prioridade da coluna como total em dinheiro (menor = mais importante).

    0 = total/subtotal, 1 = valor/faturamento/receita/amount, 2 = preço.
    None = não é coluna de dinheiro.
    """
    n = _sem_acento(nome)
    if "total" in n or "subtotal" in n:
        return 0
    if any(p in n for p in ("valor", "faturamento", "receita", "amount")):
        return 1
    if "preco" in n:
        return 2
    return None


def _totais_ordenados(df, numeric_cols: list[str]) -> dict[str, float]:
    """Monta totais_numericos com no máximo 2 entradas, já ordenadas."""
    validas = [c for c in numeric_cols if not _eh_id(c)]
    if not validas:
        return {}

    def _soma(col: str) -> float | None:
        try:
            return round(float(df[col].sum()), 2)
        except (TypeError, ValueError):
            return None

    escolhidas: list[str] = []
    # 1º: a melhor coluna de dinheiro (menor rank, depois ordem original).
    com_dinheiro = [(c, i) for i, c in enumerate(validas)
                    if _rank_dinheiro(c) is not None]
    if com_dinheiro:
        melhor = min(com_dinheiro,
                     key=lambda ci: (_rank_dinheiro(ci[0]), ci[1]))[0]
        escolhidas.append(melhor)
    # 2º: preenche com as numéricas restantes, na ordem original.
    for col in validas:
        if len(escolhidas) >= _MAX_TOTAIS:
            break
        if col not in escolhidas:
            escolhidas.append(col)

    totais: dict[str, float] = {}
    for col in escolhidas:
        valor = _soma(col)
        if valor is not None:
            totais[col] = valor
    return totais


def build_summary(data: dict[str, Any], title: str, empresa: str,
                  score: int, grade: str, insights: list[str]) -> dict[str, Any]:
    """Monta o resumo em dict (JSON-safe, ensure_ascii na escrita)."""
    df = data["_df"]
    totals = _totais_ordenados(df, data["numeric_cols"])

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
