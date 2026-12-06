"""Exportação Excel formatada (6 abas)."""
from datetime import datetime
from typing import Any

import pandas as pd
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .config import STAT_LABELS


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

        # Dados completos
        df.to_excel(writer, sheet_name="Dados Completos", index=False)
        ws = writer.sheets["Dados Completos"]
        _xl_style_header(ws, len(df.columns))
        _xl_auto_width(ws)

        # Estatísticas
        if "stats" in data:
            stats_df = pd.DataFrame(data["stats"]).rename(index=STAT_LABELS)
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
