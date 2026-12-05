#!/usr/bin/env python3
"""
DataReport API
==============
API Flask hospedada no Render (Docker).
Recebe um CSV via POST /generate, roda o main.py e retorna um ZIP
com PDF + Excel + Markdown + HTML.

Rotas:
    GET  /         — health check
    POST /generate — recebe CSV, retorna ZIP com relatórios
"""

import os
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

from flask import Flask, jsonify, request, send_file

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

EMPRESA       = os.environ.get("DATAREPORT_EMPRESA", "Minha Empresa Ltda")
MAIN_PY_PATH  = Path(__file__).parent / "main.py"


# ─────────────────────────────────────────────────────────────────────────────
# Autenticação simples por API Key
# ─────────────────────────────────────────────────────────────────────────────

def _check_auth() -> bool:
    return request.headers.get("X-API-Key") == API_KEY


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
    allowed = (".csv", ".xlsx", ".xls")
    if not csv_file.filename.lower().endswith(allowed):
        return jsonify({"error": "O arquivo deve ter extensão .csv, .xlsx ou .xls"}), 400

    titulo  = request.form.get("titulo", "Relatório de Dados")
    empresa = request.form.get("empresa", EMPRESA)

    with tempfile.TemporaryDirectory() as tmpdir:
        tmpdir    = Path(tmpdir)
        csv_path  = tmpdir / csv_file.filename
        pdf_path  = tmpdir / "relatorio.pdf"
        xlsx_path = tmpdir / "relatorio.xlsx"
        md_path   = tmpdir / "relatorio.md"
        html_path = tmpdir / "relatorio.html"
        zip_path  = tmpdir / "relatorios.zip"

        csv_file.save(str(csv_path))

        # Roda o main.py
        cmd = [
            sys.executable, str(MAIN_PY_PATH),
            str(csv_path),
            "--titulo",   titulo,
            "--empresa",  empresa,
            "--out-pdf",  str(pdf_path),
            "--out-xlsx", str(xlsx_path),
            "--out-md",   str(md_path),
            "--out-html", str(html_path),
        ]

        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            error_detail = (result.stderr + "\n" + result.stdout)[-3000:]
            return jsonify({
                "error": "Falha ao gerar relatório",
                "details": error_detail
            }), 500

        # Empacota os arquivos gerados em um ZIP
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
            nome_base = Path(csv_file.filename).stem
            for label, path in [
                (f"{nome_base}.pdf",  pdf_path),
                (f"{nome_base}.xlsx", xlsx_path),
                (f"{nome_base}.md",   md_path),
                (f"{nome_base}.html", html_path),
            ]:
                if path.exists():
                    zf.write(path, label)

        zip_bytes = zip_path.read_bytes()
        from flask import Response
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
