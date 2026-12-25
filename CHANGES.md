# DataReport — v2.3 (25/12/2026)

## O que mudou na v2.3

### 1. Total do resumo corrigido (`datareport/summary.py`)
Sem coluna de total pronta, mas com quantidade e preço unitário
(`valor_unitario`, `preco_unitario`, `preco`...), o total do resumo
agora é a soma linha a linha de quantidade × preço unitário. Antes,
`valor_unitario` era somado direto, gerando total errado em CSV de
vendas. Com coluna de total pronta, ela continua sendo usada; sem
coluna de quantidade, o comportamento antigo é mantido. Testado
localmente: 2×R$ 10,00 + 3×R$ 20,00 + 1×R$ 5,50 = Total R$ 85,50.

### 2. Landing com preço (`landing/index.html`)
Preço de lançamento R$ 9,90 por relatório (normal R$ 29,90) no topo
e no bloco final; contratação via Instagram @j.s_divugacoes para
receber a chave Pix, depois envio da planilha por e-mail. Removido
o convite a testar "sem compromisso".

### 3. QR Code Pix na landing (`landing/index.html`)
QR Code de R$ 9,90 (chave aleatória, sem CPF/telefone expostos)
embutido na página, com botão "Copiar código Pix" (copia e cola).
Fluxo: pagar pelo QR/código, mandar comprovante no Instagram
@j.s_divugacoes e enviar a planilha por e-mail.

# DataReport — v2.2 (06/12/2026)

## O que mudou na v2.2

### 1. Rótulo do resumo corrigido (`Codigo.gs` v9)
No re-teste por e-mail de 05/12/2026 às 22:49 (v2.1), o resumo veio
certo no conteúdo, mas o rótulo era redundante: "Total - Total:
R$ 1.463.097,32" e "Total - Quantidade: R$ 1.372,00" (R$ até em
quantidade). Causa: `_summaryLines` sempre emitia
`Total - ${col}: R$ X` para qualquer coluna numérica.
- `_summaryLines` agora classifica a coluna: dinheiro (total,
  subtotal, valor, faturamento, receita, preco/preço, amount —
  sem acento e sem maiúscula/minúscula) rende `${col}: R$ X`;
  quantidade e demais colunas rendem `${col}: <número simples>`
  (`_fmtNum`, sem "R$" e sem o prefixo "Total - ").
- Verificado com node (harness com o `summary.json` real do CSV
  avançado, 301 linhas): linhas exatas "Total: R$ 1.463.097,32" e
  "Quantidade: 1.372". No CSV de exemplo pequeno: "Quantidade: 37"
  e "Preco: R$ 8.728,90". `node --check` OK no `Codigo.gs` inteiro.
- Para colocar no ar: colar o `Codigo.gs` v9 no projeto DataReport
  (Script properties não mudam; o Render não precisa de redeploy,
  pois só o Apps Script mudou).

### 2. Landing page (`landing/index.html`)
Nova página de demonstração do DataReport: arquivo único e
autocontido (sem dependências externas, só fontes do sistema),
tema escuro, responsiva — o que o DataReport faz, como funciona
em 3 passos, exemplo real de saída (301 vendas, nota A 100/100,
Total R$ 1.463.097,32, 1 duplicata detectada), os 4 arquivos
entregues e CTA por e-mail. Rodapé avisa que os números são
dados fictícios de teste. `landing/README.md` documenta 2 opções
de publicação (GitHub Pages e Render Static Site) — nada foi
publicado, só preparado. Validado: sem links externos, tags
balanceadas, serve HTTP 200 local.

# DataReport — v2.1 (06/12/2026)

## O que mudou na v2.1

No teste por e-mail de 05/12/2026 às 22:16 (CSV avançado, 301 linhas),
o resumo do e-mail mostrou "Total - ID: R$ 45.156,00 | Total -
Quantidade: R$ 1.372,00" e **não** mostrou o total em dinheiro
(R$ 1.463.097,32). Causa: `summary.py` somava todas as colunas
numéricas na ordem do arquivo e o `Codigo.gs` lê só as 2 primeiras.

- `datareport/summary.py`: `totais_numericos` agora tem no máximo 2
  entradas, escolhidas e ordenadas — 1º a melhor coluna de dinheiro
  (Total/Subtotal > Valor/Faturamento/Receita > Preço), 2º a primeira
  coluna numérica restante na ordem original (ex.: Quantidade).
  Colunas de ID (`ID`, `codigo`, `*_id`, `... id`) nunca entram.
  No CSV avançado o resumo passa a ser `Total: R$ 1.463.097,32 |
  Quantidade: R$ 1.372,00`. Nada muda no `Codigo.gs` (ele já lê as
  2 primeiras chaves) nem nos relatórios — só no `summary.json`.
- Testes: CLI no CSV avançado e no CSV de exemplo, API GET/POST.

# DataReport — v2 (06/12/2026)

Trabalho feito numa cópia local em `datareport_v2/` (a partir de
`datareport_melhorado/`). **Nada foi enviado ao GitHub, nada mudou no
Render nem no Apps Script ao vivo** — para colocar a v2 no ar é preciso
subir os arquivos e colar o `Codigo.gs` novo no projeto DataReport.

## Por que a v2 existe

No teste por e-mail de 05/12/2026 às 21:40 o caminho completo funcionou,
mas o primeiro teste falhou em silêncio: o anexo chegou como
`vendas_exemplo.csv.txt` (o WhatsApp acrescenta `.txt` ao baixar o CSV),
o script só aceitava `.csv/.xlsx/.xls` e marcou o e-mail como processado
sem responder nada. Além disso, a resposta que chegou depois tinha o
nome do arquivo corrompido (`?????? vendas_exemplo.csv`).

## O que mudou

### 1. `.csv.txt` aceito — e nunca mais silêncio
- `Codigo.gs` (v8): `_isDataFile()` / `_normalizeFileName()` aceitam
  `.csv.txt`, `.xlsx.txt` e `.xls.txt`; o nome é normalizado para
  `.csv`/`.xlsx` antes de enviar à API.
- Se o e-mail não tiver nenhum anexo válido, o script **responde
  explicando o problema** (`_sendNoDataReply()`): lista os arquivos
  recebidos, explica o caso do `.csv.txt` e como reenviar. Antes marcava
  como processado em silêncio. Não entra em retry (não é erro transitório).
- `main.py`/`app.py` também aceitam `.csv.txt` (loader normaliza o nome;
  API normaliza o nome do upload).

### 2. E-mail de resposta corrigido e melhorado
- **Causa do `??????`:** o corpo da resposta usava o emoji 📄 antes do
  nome do arquivo. Emojis (caracteres fora do plano básico) chegavam
  corrompidos no Gmail do celular. O corpo agora é texto puro, sem emoji
  (`[OK]` / `[ERRO]`, marcadores `-`). Acentos foram mantidos — eles
  sempre renderizaram corretamente.
- A resposta agora traz um **resumo do relatório**: registros, colunas,
  qualidade (letra e nota), completude, duplicatas, até 2 totais numéricos
  em R$ e a categoria em destaque — lidos do novo `summary.json`.
- Inclui os 3 principais insights e a descrição dos 4 arquivos.
- Se tudo falhar, a abertura diz "Não consegui gerar o relatório"
  (antes dizia "está pronto" mesmo com erro).
- Erro 400 da API (arquivo inválido) agora é **permanente**: não entra
  em retry e a mensagem amigável da API vai para o e-mail
  (`_callAPI()` lê o campo `error` da resposta).

### 3. `main.py` quebrado em módulos (`datareport/`)
- `main.py` (1.642 linhas, 78 KB) virou um pacote — `main.py` agora é
  só a CLI fina (~100 linhas, mesmos argumentos + `--out-summary`):
  - `datareport/config.py` — constantes, paleta, notas, logo
  - `datareport/errors.py` — `DataReportError` (erro amigável pt-BR)
  - `datareport/loader.py` — leitura CSV/Excel, `.csv.txt`, validação
  - `datareport/analysis.py` — estatísticas, qualidade, perfil, insights
  - `datareport/charts.py` — gráficos matplotlib
  - `datareport/report_pdf.py` — HTML do PDF + CSS + exportação
  - `datareport/report_markdown.py` — Markdown
  - `datareport/report_excel.py` — Excel (6 abas)
  - `datareport/report_html.py` — dashboard interativo
  - `datareport/summary.py` — `summary.json`
  - `datareport/pipeline.py` — orquestração (ler → analisar → gerar)
  - `datareport/assets/logo.png` — a logo saiu do base64 embutido no
    código (5.430 bytes) e virou arquivo; `config.py` carrega na hora.
- Comportamento da CLI/API mantido: mesmos argumentos, mesmas saídas,
  mesmo ZIP (agora com `summary.json` junto).

### 4. CSS do PDF corrigido (weasyprint)
- Removidos `gap: 18px` / `gap: 40px` e `width: calc(100% - 110px)` —
  o weasyprint ignora `gap()` e `calc()` e o layout caía no padrão.
- Agora: espaçamento com `margin-right`/`padding`, metadados da capa
  com `display: table` + `table-cell`, e uma única margem lateral no
  wrapper `.page-content { padding: 0 55px; }` em vez de margem em cada
  elemento. O CSS do HTML interativo (navegador) não mudou.

### 5. `Procfile.txt` removido
- O Render usa o `Dockerfile`; o `Procfile.txt` era ignorado. Removido
  da v2. (O `Dockerfile` não mudou.)

### 6. Validação e erros amigáveis
- `DataReportError` (exit 2 na CLI): arquivo vazio (0 bytes), sem linhas
  de dados, com menos de 2 colunas, ou ilegível → mensagem em pt-BR,
  sem traceback.
- `app.py`: arquivo vazio → 400; erro de validação → 400 com a mensagem
  amigável; só erro inesperado → 500 genérico (detalhe só no log do
  servidor, nunca na resposta).
- `Codigo.gs`: erro 400 não gera retry; erro 500/502 continua com retry
  até 3× como antes.

### 7. `summary.json` (novo)
- Gerado junto com os 4 arquivos (`--out-summary` na CLI; a API inclui
  no ZIP como `summary.json`): título, empresa, data, registros, colunas,
  nota/letra de qualidade, completude, duplicatas, totais numéricos,
  categoria em destaque e os 3 principais insights. É o que alimenta o
  resumo no e-mail de resposta.

## Testes feitos (local, 06/12/2026 — tudo passou)

CSV de teste: `teste/vendas_exemplo.csv` (12 linhas, fictício).
Ambiente: venv Python 3.12.3 com os `requirements.txt` fixados.

| Teste | Resultado |
|---|---|
| CLI com `vendas_exemplo.csv` | PASS — exit 0; PDF 206.862 bytes válido (PDF 1.7, 8 págs, WeasyPrint 60.2); Excel 9.740 bytes, 6 abas (Resumo, Dados Completos, Estatísticas, Categoria, Cliente, Correlação); MD 2.241 bytes; HTML 22.778 bytes; qualidade **A (92/100)**; summary.json com 12 registros, total Preço R$ 8.728,90, destaque Eletrônicos 58,3% |
| CLI com `vendas_exemplo.csv.txt` | PASS — exit 0, mesmos 4 arquivos + summary, qualidade A (92/100) |
| CLI com CSV vazio (0 bytes) | PASS — exit 2, `ERRO: O arquivo 'vazio.csv' está vazio (0 bytes)...`, sem traceback |
| CLI com 1 coluna | PASS — exit 2, erro amigável, sem traceback |
| CLI com conteúdo inválido | PASS — exit 2, erro amigável, sem traceback |
| CLI com arquivo inexistente | PASS — exit 1, `ERRO: Arquivo não encontrado...` |
| API `GET /` com chave | PASS — 200 `{"status":"ok"}` |
| API `POST /generate` sem chave | PASS — 401 |
| API `POST` com chave + CSV | PASS — 200, ZIP com 5 arquivos (4 + `summary.json`, qualidade A, 12 registros) |
| API `POST` com chave + `.csv.txt` | PASS — 200, ZIP com os 5 arquivos |
| API `POST` com chave + CSV vazio | PASS — 400, `{"error":"O arquivo enviado está vazio (0 bytes)..."}`, sem traceback |
| API `POST` com chave + CSV inválido | PASS — 400, erro amigável em pt-BR |
| API `POST` sem arquivo | PASS — 400 |
| `Codigo.gs` — sintaxe | PASS — `node --check` OK |
| `Codigo.gs` — corpo do e-mail (harness Node com o `summary.json` real) | PASS — sucesso: resumo com totais em R$, 3 destaques, 4 anexos, **zero emoji, zero `??????`**; sem anexo válido: explica o `.csv.txt` e como reenviar; erro: abertura "Não consegui gerar" + mensagem da API |
| PDF — avisos de CSS | PASS — nenhum aviso de `gap`/`calc` no log do weasyprint (só os 3 avisos pré-existentes do pandas sobre formato de data) |

A chave usada nos testes da API foi uma chave fictícia passada só na
linha de comando (`DATAREPORT_API_KEY=chave-teste-v2-so-para-teste`);
não foi escrita em nenhum arquivo.

## Arquivos alterados / criados / removidos

- **Criados:** `datareport/` (12 módulos + `assets/logo.png`),
  `teste/summary.json` (saída do teste v2).
- **Alterados:** `main.py` (virou CLI fina), `app.py` (v2),
  `Codigo.gs` (v8), `README.md`, `CHANGES.md` (este arquivo),
  `DEPLOY_RENDER.md` (nota sobre o Procfile removido),
  `teste/relatorio.{pdf,xlsx,md,html}` (regenerados pela v2).
- **Removidos:** `Procfile.txt`; `Codigo_v2.gs.txt` (o arquivo antigo
  com credenciais vazadas — o original continua em
  `datareport_melhorado/`; a v2 não deve carregar esse arquivo).
- **Sem mudança:** `requirements.txt` (versões fixadas mantidas),
  `Dockerfile`, `ROTACAO_SEGREDOS.md` (rotação do Twilio ainda pendente).

## Para colocar a v2 no ar (não feito aqui)

1. Subir os arquivos da v2 no repositório (o `Dockerfile` já existe;
   o Render faz redeploy sozinho).
2. No Apps Script do projeto DataReport, colar o `Codigo.gs` v8 por
   cima do atual e salvar (as Script properties não mudam).
3. Testar de novo por e-mail: mandar o CSV e conferir a resposta com
   o resumo; mandar um `vendas.csv.txt` e conferir que agora gera o
   relatório (antes falhava em silêncio).

## O que NÃO foi mudado (de propósito)

- **Nada de deploy:** GitHub, Render e Apps Script ao vivo intocados.
- **Nenhum segredo** foi gerado, lido ou escrito: a chave da API e o
  token do Twilio continuam só onde já estavam (Render / Script
  properties). A rotação do Twilio continua pendente.
- **Nenhuma mudança de preço/planos** e nenhuma mudança no comportamento
  dos relatórios (mesmas abas, mesmos gráficos, mesma nota A 92/100 no
  CSV de teste).
- O CSS do HTML interativo continua com `gap`/grid — é CSS de navegador,
  não do weasyprint, e funciona.
- Os 3 avisos do pandas sobre inferência de formato de data continuam
  (não quebram nada; só aviso).

---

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
