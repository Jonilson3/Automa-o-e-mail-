"""Erros amigáveis do DataReport.

DataReportError é o erro "esperado" (arquivo vazio, formato inválido,
colunas insuficientes...). A mensagem já vem em pt-BR, pronta para
mostrar ao usuário — sem traceback.
"""


class DataReportError(ValueError):
    """Erro de validação/entrada: mensagem amigável em pt-BR."""

    pass
