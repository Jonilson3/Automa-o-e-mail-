"""Orquestra a geração do relatório: ler -> analisar -> 4 saídas + resumo.

Usado pela CLI (main.py) e pela API (app.py). Não imprime traceback
para erro de entrada: levanta DataReportError com mensagem amigável.
"""
from pathlib import Path
from typing import Any

from .analysis import analyze, generate_insights, quality_score
from .config import log
from .errors import DataReportError
from .loader import read_data
from .report_excel import export_excel
from .report_html import build_html_interactive
from .report_markdown import build_markdown
from .report_pdf import build_html, export_pdf
from .summary import build_summary, write_summary


def run_pipeline(input_path: str | Path, title: str, empresa: str,
                 out_pdf: str | Path, out_xlsx: str | Path,
                 out_md: str | Path, out_html: str | Path,
                 out_summary: str | Path | None = None) -> dict[str, Any]:
    """Gera PDF, Excel, Markdown e HTML; devolve o resumo (dict)."""
    csv_path = Path(input_path)
    log.info("Lendo arquivo: %s", csv_path)
    df = read_data(csv_path)  # DataReportError se vazio/inválido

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

    summary = build_summary(data, title, empresa, score, grade, insights)

    log.info("Gerando Markdown...")
    Path(out_md).write_text(
        build_markdown(data, title, insights, score, grade), encoding="utf-8")
    log.info("Markdown salvo em: %s", out_md)

    log.info("Gerando PDF com gráficos...")
    html = build_html(data, title, insights, empresa, score, grade, grade_color)
    export_pdf(html, str(out_pdf))
    log.info("PDF salvo em: %s", out_pdf)

    log.info("Gerando Excel formatado...")
    export_excel(df, data, insights, score, grade, str(out_xlsx))
    log.info("Excel salvo em: %s", out_xlsx)

    log.info("Gerando HTML interativo...")
    html_interactive = build_html_interactive(
        data, title, insights, empresa, score, grade, grade_color)
    Path(out_html).write_text(html_interactive, encoding="utf-8")
    log.info("HTML salvo em: %s", out_html)

    if out_summary:
        write_summary(summary, out_summary)
        log.info("Resumo salvo em: %s", out_summary)

    log.info("Concluído com sucesso.")
    return summary
