#!/usr/bin/env python3
"""
DataReport CLI — v2 (thin entry point)
=======================================
Ferramenta de análise e geração de relatórios a partir de CSV/Excel.
Gera PDF (com capa, gráficos e resumo executivo), Excel formatado,
Markdown, HTML interativo e um summary.json com o resumo do relatório.

Toda a lógica vive no pacote ``datareport``:
    loader     — leitura de CSV/Excel (+ ".csv.txt" do WhatsApp)
    analysis   — estatísticas, nota de qualidade, insights
    charts     — gráficos matplotlib
    report_pdf / report_excel / report_markdown / report_html — saídas
    summary    — resumo JSON usado no e-mail de resposta
    pipeline   — orquestração (ler -> analisar -> gerar tudo)

Uso:
    python main.py <arquivo.csv> [opções]

Exemplos:
    python main.py dados.csv
    python main.py vendas.csv --titulo "Relatório Q1 2025" --empresa "Acme Corp"
    python main.py dados.csv --out-pdf relatorio.pdf --out-xlsx relatorio.xlsx

Códigos de saída:
    0 — relatório gerado com sucesso
    1 — erro de uso/arquivo não encontrado
    2 — erro de validação (arquivo vazio, formato inválido, poucas
        colunas): mensagem amigável em pt-BR, sem traceback.
"""

import argparse
import sys
from pathlib import Path

from datareport.errors import DataReportError
from datareport.pipeline import run_pipeline


def _parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="datareport",
        description=(
            "Ferramenta de análise de dados. "
            "Gera PDF (com gráficos e resumo executivo), Excel formatado, "
            "Markdown, HTML interativo e um resumo JSON."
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
        help="Caminho para o arquivo CSV/Excel de entrada")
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
    parser.add_argument("--out-summary", default=None, metavar="ARQUIVO",
        help="Saída do resumo JSON (opcional, ex.: summary.json)")
    return parser.parse_args()


def main() -> None:
    args = _parse_args()
    csv_path = Path(args.csv)

    if not csv_path.exists():
        print(f"ERRO: Arquivo não encontrado: {csv_path}", file=sys.stderr)
        sys.exit(1)

    try:
        run_pipeline(
            csv_path,
            title=args.titulo,
            empresa=args.empresa,
            out_pdf=args.out_pdf,
            out_xlsx=args.out_xlsx,
            out_md=args.out_md,
            out_html=args.out_html,
            out_summary=args.out_summary,
        )
    except DataReportError as exc:
        # Erro de entrada: mensagem amigável, sem traceback. Exit 2.
        print(f"ERRO: {exc}", file=sys.stderr)
        sys.exit(2)


if __name__ == "__main__":
    main()
