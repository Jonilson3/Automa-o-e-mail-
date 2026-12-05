# DataReport — o que mudou (05/12/2026)

Arquivos originais baixados do repositório `Jonilson3/Automa-o-e-mail-`
via GitHub e guardados aqui em `datareport_melhorado/`. Nada foi enviado
ao GitHub — as mudanças abaixo estão só nesta pasta, prontas para revisar
e subir quando o Jonilson quiser.

## Teste feito (local, com CSV fictício de vendas)

CSV de teste: `teste/vendas_exemplo.csv` — 12 linhas, 6 colunas
(Data, Produto, Categoria, Quantidade, Preco, Cliente), valores fictícios.
Comando: `python main.py vendas_exemplo.csv --titulo "Vendas Dezembro 2026 - Teste" ...`

**Primeira tentativa — FALHOU no PDF:**
- `relatorio.md` foi gerado, mas o PDF quebrou com
  `TypeError: PDF.__init__() takes 1 positional argument but 3 were given`
- Causa: `requirements.txt` sem versões — o pip instalou o `pydyf 0.13.0`,
  incompatível com o `weasyprint 60.2`. Excel e HTML nem chegaram a ser gerados
  (o `main.py` gera nessa ordem: MD → PDF → Excel → HTML).
- Também apareceu aviso de `pandas`: `infer_datetime_format` depreciado.

**Depois das correções — OK (exit 0):**
- `relatorio.pdf` — 206.866 bytes, PDF 1.7 válido
- `relatorio.xlsx` — 9.744 bytes, abre no openpyxl, abas: Resumo,
  Dados Completos, Estatísticas, Categoria, Cliente, Correlação
- `relatorio.md` — 2.241 bytes
- `relatorio.html` — 22.778 bytes, com o título do relatório
- Qualidade dos dados: **A (92/100)**, 3 insights detectados, 12 registros.
- Avisos que restaram (não quebram nada): o pandas avisa que não conseguiu
  inferir o formato de data em colunas de texto, e o weasyprint ignora
  `gap` e `calc()` no CSS do PDF.

**Teste da API (`app.py`) — OK:**
- Sem `DATAREPORT_API_KEY`: a API nem sobe — sai com erro claro
  (`RuntimeError: DATAREPORT_API_KEY não definida...`), exit 1.
- Com a chave: `GET /` → 200 `{"status": "ok"}`;
  `POST /generate` sem o header `X-API-Key` → 401;
  com a chave + CSV → 200, ZIP de 205.899 bytes com os 4 arquivos.

## O que mudou em cada arquivo

- **`requirements.txt` (alterado)** — versões fixadas e testadas com
  Python 3.11 (o `Dockerfile` já usa `python:3.11-slim`):
  pandas 2.2.2, numpy 1.26.4, matplotlib 3.8.4, openpyxl 3.1.2,
  markdown 3.6, weasyprint 60.2, **pydyf 0.8.0**, flask 3.0.3,
  gunicorn 22.0.0, requests 2.32.3.
  O `pydyf` precisou ser fixado no 0.8.0: é ele que quebra o PDF
  nas versões novas.
- **`app.py` (alterado)** — sem chave padrão: a `DATAREPORT_API_KEY`
  agora é obrigatória e vem só da variável de ambiente; sem ela a API
  falha na largada com mensagem clara. Textos "Railway" trocados por
  "Render", para alinhar com o README e o deploy real. Nada mudou nas
  rotas (`GET /` e `POST /generate`) nem no formato do ZIP.
- **`main.py` (1 linha alterada)** — removido o argumento depreciado
  `infer_datetime_format=True` da linha 155 (`pd.to_datetime(df[col])`).
  No pandas 2.2 ele só gerava aviso; no pandas 3 ele quebraria.
- **`README.md`, `Dockerfile`, `Procfile.txt` (sem mudança)** — cópias
  fiéis do repositório.
- **`Codigo_v2.gs.txt` (sem mudança, mas com ALERTA — leia abaixo)** —
  cópia fiel do repositório.

## ⚠️ ALERTA DE SEGURANÇA — `Codigo_v2.gs.txt`

Esse arquivo tem **credenciais escritas direto no código**: a chave da
API do DataReport, as credenciais do Twilio (SID e token) e um número
de WhatsApp. Quem tiver acesso a esse arquivo usa esses serviços
como se fosse o Jonilson. Não suba esse arquivo assim no GitHub.

Antes de usar:
1. **Troque (rotacione) a chave da API e o token do Twilio** — os
   valores atuais já estiveram expostos.
2. No Apps Script, guarde os segredos em
   `PropertiesService.getScriptProperties()` em vez de escrever
   no código, e preencha `RENDER_URL`, `API_KEY` e `EMPRESA` lá.
3. Renomeie o arquivo para `Codigo_v2.gs` (hoje está `.txt`).

## Como testar de novo

```bash
python3 -m venv /tmp/dr_venv
/tmp/dr_venv/bin/pip install -r requirements.txt
cd teste
/tmp/dr_venv/bin/python ../main.py vendas_exemplo.csv \
  --titulo "Vendas Dezembro 2026 - Teste" --empresa "Loja Ficticia Ltda" \
  --out-pdf relatorio.pdf --out-xlsx relatorio.xlsx \
  --out-md relatorio.md --out-html relatorio.html
```

Para a API local:
```bash
export DATAREPORT_API_KEY="uma-chave-forte"
python app.py   # ou: gunicorn app:app --bind 0.0.0.0:8080
curl http://localhost:8080/     # {"status":"ok",...}
```

## Deploy no Render (não testado aqui)

1. Suba estes arquivos para o repositório (o `Dockerfile` já existe).
2. No Render, nas variáveis de ambiente do serviço, defina
   `DATAREPORT_API_KEY` com uma chave forte e `DATAREPORT_EMPRESA`.
3. Use **o mesmo valor** da chave no Apps Script (`API_KEY`).
4. Sem a variável, o serviço vai falhar na largada — é de propósito,
   para não ficar no ar desprotegido.

## O que ainda falta (não feito aqui)

- **Quebrar o `main.py` (1.642 linhas, 78 KB) em módulos** — hoje
  análise, PDF, Excel, HTML e Markdown vivem num arquivo só, com a
  logo em base64 embutida. Sugestão: `analysis.py`, `export_pdf.py`,
  `export_excel.py`, `export_html.py`, `report.py`.
- Arrumar o CSS do PDF: o weasyprint ignora `gap` e `calc(100% - 110px)`.
- O `Procfile.txt` não é usado pelo Render (que usa o `Dockerfile`);
  pode ser removido ou renomeado para `Procfile` se for usar Heroku.
- Corrigir o `Codigo_v2.gs.txt` conforme o alerta de segurança acima.
- O Apps Script e o deploy no Render não foram testados — só o
  `main.py` e a `app.py` localmente.
