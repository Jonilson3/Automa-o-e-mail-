#!/usr/bin/env python3
"""
DataReport API — v2
==================
API Flask hospedada no Render (Docker).
Recebe um CSV/Excel via POST /generate, roda o main.py (pacote
datareport) e retorna um ZIP com PDF + Excel + Markdown + HTML +
summary.json (resumo usado pelo Apps Script no e-mail de resposta).

Novidades da v2:
- Aceita anexo ".csv.txt" (o WhatsApp acrescenta ".txt" ao baixar o
  CSV): o nome é normalizado para ".csv" antes de processar.
- Erros de validação (arquivo vazio, sem dados, poucas colunas)
  voltam como 400 com mensagem amigável em pt-BR, sem traceback.
  Só erro inesperado volta 500 — e o traceback fica só no log do
  servidor, nunca na resposta.

Rotas:
    GET  /         — health check
    POST /generate — recebe CSV, retorna ZIP com relatórios
"""

import json
import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from flask import Flask, Response, jsonify, request

app = Flask(__name__)

# Chave secreta para proteger a API.
# OBRIGATÓRIA: defina DATAREPORT_API_KEY nas variáveis de ambiente do Render.
# Não existe mais chave padrão — sem ela a API nem sobe (falha clara na largada).
API_KEY = os.environ.get("DATAREPORT_API_KEY")
if not API_KEY:
    raise RuntimeError(
        "DATAREPORT_API_KEY não definida. "
        "Defina a variável de ambiente DATAREPORT_API_KEY no Render "
        "(mesmo valor usado no Apps Script) e reinicie o serviço."
    )

EMPRESA      = os.environ.get("DATAREPORT_EMPRESA", "Minha Empresa Ltda")
MAIN_PY_PATH = Path(__file__).parent / "main.py"

# Extensões aceitas — incluindo o ".txt" que o WhatsApp acrescenta.
ALLOWED_EXTS = (".csv", ".xlsx", ".xls", ".csv.txt", ".xlsx.txt", ".xls.txt")


# ─────────────────────────────────────────────────────────────────────────────
# Autenticação simples por API Key
# ─────────────────────────────────────────────────────────────────────────────

def _check_auth() -> bool:
    return request.headers.get("X-API-Key") == API_KEY


def _normalize_filename(name: str) -> str:
    """'vendas.csv.txt' -> 'vendas.csv' (o WhatsApp acrescenta o .txt)."""
    lower = name.lower()
    for ext in (".csv", ".xlsx", ".xls"):
        if lower.endswith(ext + ".txt"):
            return name[: -len(".txt")]
    return name


def _friendly_error(stderr: str, stdout: str) -> str:
    """Extrai a mensagem amigável do main.py ('ERRO: ...', exit 2).

    Se não houver mensagem amigável, devolve uma frase genérica —
    o traceback detalhado fica só no log do servidor.
    """
    for line in (stderr or "").splitlines():
        line = line.strip()
        if line.startswith("ERRO:"):
            return line[len("ERRO:"):].strip()
    return ("Não foi possível gerar o relatório. Verifique se o arquivo "
            "é um CSV ou Excel válido, com pelo menos 2 colunas e 1 linha "
            "de dados, e envie novamente.")


# ─────────────────────────────────────────────────────────────────────────────
# Rotas
# ─────────────────────────────────────────────────────────────────────────────

@app.route("/", methods=["GET"])
def health():
    return jsonify({"status": "ok", "service": "DataReport API"})


@app.route("/generate", methods=["POST"])
def generate():
    # Autenticação
    if not _check_auth():
        return jsonify({"error": "Unauthorized"}), 401

    # Valida o arquivo enviado
    if "csv" not in request.files:
        return jsonify({"error": "Nenhum arquivo CSV enviado. Use o campo 'csv'."}), 400

    csv_file = request.files["csv"]
    filename = _normalize_filename(csv_file.filename or "")
    if not filename.lower().endswith(ALLOWED_EXTS):
        return jsonify({
            "error": "O arquivo deve ser .csv, .xlsx ou .xls "
                     "(também aceito: .csv.txt, quando o celular acrescenta .txt)."
        }), 400

    titulo  = request.form.get("titulo", "Relatório de Dados")
    empresa = request.form.get("empresa", EMPRESA)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir       = Path(tmpdir)
        csv_path     = tmpdir / filename
        pdf_path     = tmpdir / "relatorio.pdf"
        xlsx_path    = tmpdir / "relatorio.xlsx"
        md_path      = tmpdir / "relatorio.md"
        html_path    = tmpdir / "relatorio.html"
        summary_path = tmpdir / "summary.json"
        zip_path     = tmpdir / "relatorios.zip"

        csv_file.save(str(csv_path))
        if csv_path.stat().st_size == 0:
            return jsonify({
                "error": "O arquivo enviado está vazio (0 bytes). "
                         "Envie o CSV/Excel novamente."
            }), 400

        # Roda o main.py (pacote datareport)
        cmd = [
            sys.executable, str(MAIN_PY_PATH),
            str(csv_path),
            "--titulo",   titulo,
            "--empresa",  empresa,
            "--out-pdf",  str(pdf_path),
            "--out-xlsx", str(xlsx_path),
            "--out-md",   str(md_path),
            "--out-html", str(html_path),
            "--out-summary", str(summary_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode == 2:
            # Erro de validação: mensagem amigável, sem traceback.
            return jsonify({"error": _friendly_error(result.stderr, result.stdout)}), 400

        if result.returncode != 0:
            # Erro inesperado: detalhe só no log do servidor.
            app.logger.error("main.py falhou (exit %s):\n%s\n%s",
                             result.returncode, result.stdout, result.stderr)
            return jsonify({
                "error": "Falha ao gerar relatório. Tente novamente em instantes; "
                         "se persistir, verifique o arquivo enviado."
            }), 500

        missing = [p for p in (pdf_path, xlsx_path, md_path, html_path)
                   if not p.exists()]
        if missing:
            app.logger.error("Saídas ausentes após main.py OK: %s", missing)
            return jsonify({
                "error": "Falha ao gerar relatório (arquivos incompletos). "
                         "Tente novamente."
            }), 500

        # Empacota os arquivos gerados em um ZIP
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            nome_base = Path(filename).stem
            for label, path in [
                (f"{nome_base}.pdf",  pdf_path),
                (f"{nome_base}.xlsx", xlsx_path),
                (f"{nome_base}.md",   md_path),
                (f"{nome_base}.html", html_path),
                ("summary.json",      summary_path),
            ]:
                if path.exists():
                    zf.write(path, label)

        zip_bytes = zip_path.read_bytes()
        return Response(
            zip_bytes,
            status=200,
            mimetype="application/zip",
            headers={
                "Content-Disposition": "attachment; filename=relatorios.zip",
                "Content-Length": str(len(zip_bytes)),
            }
        )


# ─────────────────────────────────────────────────────────────────────────────
# Entrypoint
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    app.run(host="0.0.0.0", port=port)
