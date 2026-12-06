"""Leitura inteligente de CSV/Excel (v2).

Novidades da v2:
- Aceita arquivos renomeados com ".txt" no final (ex.: "vendas.csv.txt",
  que o WhatsApp cria ao baixar o anexo). O conteúdo continua sendo CSV.
- Erros de leitura/validacao viram DataReportError, com mensagem
  amigável em pt-BR — nunca traceback para o usuário.
- Validação: arquivo vazio, sem linhas de dados ou com menos de
  2 colunas gera erro claro antes de qualquer processamento.
"""
from pathlib import Path

import pandas as pd

from .config import MAX_ROWS_FULL, SAMPLE_ROWS, log
from .errors import DataReportError

# Extensões aceitas (depois de normalizar um ".txt" final, se houver).
DATA_EXTENSIONS = (".csv", ".xlsx", ".xls")


def normalize_filename(name: str) -> str:
    """Remove um ".txt" final de "arquivo.csv.txt" -> "arquivo.csv".

    O WhatsApp (e alguns apps de e-mail no celular) acrescentam ".txt"
    ao baixar um CSV. O conteúdo continua sendo CSV/Excel, então o
    nome é normalizado antes de qualquer checagem de extensão.
    """
    lower = name.lower()
    for ext in DATA_EXTENSIONS:
        if lower.endswith(ext + ".txt"):
            return name[: -len(".txt")]
    return name


def is_data_file(name: str) -> bool:
    """True se o anexo é um CSV/Excel válido (aceitando ".csv.txt")."""
    return normalize_filename(name).lower().endswith(DATA_EXTENSIONS)


def validate_dataframe(df: pd.DataFrame, name: str) -> pd.DataFrame:
    """Valida o DataFrame carregado; erro amigável se não der para usar."""
    if df is None or df.empty:
        raise DataReportError(
            f"O arquivo '{name}' está vazio ou não tem linhas de dados. "
            "Envie um CSV/Excel com pelo menos 1 linha de dados além do cabeçalho."
        )
    if len(df.columns) < 2:
        raise DataReportError(
            f"O arquivo '{name}' tem só {len(df.columns)} coluna(s). "
            "O relatório precisa de pelo menos 2 colunas "
            "(ex.: Data, Produto, Quantidade, Preço)."
        )
    return df


def read_data(path: Path) -> pd.DataFrame:
    """Detecta automaticamente o formato do arquivo (CSV ou Excel).
    Para arquivos muito grandes, usa amostragem aleatória (max 10k linhas)."""
    if not path.exists():
        raise DataReportError(f"Arquivo não encontrado: {path}")
    if path.stat().st_size == 0:
        raise DataReportError(f"O arquivo '{path.name}' está vazio (0 bytes). "
                              "Envie o CSV/Excel novamente.")
    suffix = normalize_filename(path.name).lower().rsplit(".", 1)[-1]
    suffix = "." + suffix

    # ── Excel (.xlsx / .xls) ──────────────────────────────────────────────────
    if suffix in (".xlsx", ".xls"):
        log.info("Excel detectado: %s", path.name)
        try:
            xl = pd.ExcelFile(path)
            # Se tiver múltiplas abas, usa a primeira não vazia
            df_full = None
            for sheet in xl.sheet_names:
                df_tmp = xl.parse(sheet)
                if not df_tmp.empty and len(df_tmp.columns) > 1:
                    df_full = df_tmp
                    log.info("Aba selecionada: '%s'", sheet)
                    break
            if df_full is None:
                raise DataReportError("Nenhuma aba válida encontrada no Excel. Verifique se a planilha tem dados em pelo menos uma aba.")
        except Exception as e:
            raise DataReportError(f"Não foi possível ler o Excel: {e}")

        if len(df_full) > MAX_ROWS_FULL:
            log.warning(
                "Excel grande (%d linhas) — usando amostra de %d linhas.",
                len(df_full), SAMPLE_ROWS
            )
            df_full = df_full.sample(n=SAMPLE_ROWS, random_state=42)
            df_full = df_full.reset_index(drop=True)
        return validate_dataframe(df_full, path.name)

    # ── CSV ───────────────────────────────────────────────────────────────────
    for enc in ("utf-8", "utf-8-sig", "latin-1"):
        for sep in (",", ";", "\t", "|"):
            try:
                df = pd.read_csv(path, sep=sep, encoding=enc, engine="python",
                                 nrows=5)
                if len(df.columns) > 1:
                    log.info("CSV detectado: separador=%r  encoding=%s", sep, enc)
                    df_full = pd.read_csv(path, sep=sep, encoding=enc,
                                          engine="python")
                    if len(df_full) > MAX_ROWS_FULL:
                        log.warning(
                            "CSV grande (%d linhas) — usando amostra de %d linhas.",
                            len(df_full), SAMPLE_ROWS
                        )
                        df_full = df_full.sample(n=SAMPLE_ROWS, random_state=42)
                        df_full = df_full.reset_index(drop=True)
                    return validate_dataframe(df_full, path.name)
            except Exception:
                continue
    raise DataReportError("Não foi possível ler o arquivo. Envie um CSV ou Excel válido, com pelo menos 2 colunas e 1 linha de dados.")


# Compatibilidade com a v1: o nome antigo continua existindo.
_read_csv_smart = read_data
