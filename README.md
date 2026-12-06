# 📊 DataReport — Sistema Automático de Relatórios

> Envie um CSV ou Excel por e-mail → receba PDF, Excel, Markdown e HTML interativo em minutos, gerados automaticamente na nuvem.

![DataReport](https://img.shields.io/badge/DataReport-CLI-black?style=for-the-badge)
![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge)
![Render](https://img.shields.io/badge/Hospedado-Render.com-46E3B7?style=for-the-badge)
![Google](https://img.shields.io/badge/Automação-Apps%20Script-4285F4?style=for-the-badge)

---

## 🗺️ Como funciona

```
📱 Celular / PC
  → Envia e-mail com .csv ou .xlsx anexado
      → 📋 Google Apps Script (monitora Gmail a cada 1 min)
          → 🚀 API no Render.com (roda o main.py)
              → 📊 Gera PDF + Excel + Markdown + HTML
                  → 📧 Responde o e-mail com os 4 arquivos
```

---

## 📁 Estrutura do Repositório (v2)

```
datareport-api/
├── main.py            # CLI fina — só argumentos, chama o pacote datareport
├── datareport/        # Pacote com toda a lógica
│   ├── config.py      # Constantes, paleta, notas de qualidade, logo
│   ├── errors.py      # DataReportError (erro amigável em pt-BR)
│   ├── loader.py      # Leitura de CSV/Excel (+ ".csv.txt" do WhatsApp)
│   ├── analysis.py    # Estatísticas, qualidade, perfil, insights
│   ├── charts.py      # Gráficos matplotlib
│   ├── report_pdf.py  # HTML do PDF + CSS compatível com weasyprint
│   ├── report_excel.py
│   ├── report_markdown.py
│   ├── report_html.py # Dashboard interativo
│   ├── summary.py     # summary.json (resumo p/ o e-mail de resposta)
│   ├── pipeline.py    # Orquestração: ler → analisar → gerar tudo
│   └── assets/logo.png
├── app.py             # API Flask — recebe CSV e retorna ZIP com relatórios
├── requirements.txt   # Dependências Python (versões fixadas)
├── Dockerfile         # Ambiente Docker para o Render
├── Codigo.gs          # Google Apps Script v8 (não vai no repo — fica no script.google.com)
└── README.md          # Este guia
```

> O arquivo `Codigo.gs` (Google Apps Script) **não vai no repositório** — ele fica no script.google.com.
> O `Procfile.txt` foi removido na v2: o Render usa o `Dockerfile`.

---

## ⚙️ Pré-requisitos

- Conta no **GitHub** (gratuito) → github.com
- Conta no **Render.com** (gratuito) → render.com
- Conta **Google** com Gmail

---

## 🚀 PARTE 1 — Subir a API no Render

### 1.1 — Criar o repositório no GitHub

1. Acesse **github.com** → clique em **"New repository"**
2. Nome: `datareport-api` → marque **Private** → **Create**
3. Clique em **"uploading an existing file"** e suba estes arquivos:
   - `main.py`
   - `datareport/` (a pasta inteira, com `assets/logo.png`)
   - `app.py`
   - `requirements.txt`
   - `Dockerfile`
4. Clique em **"Commit changes"**

---

### 1.2 — Criar o serviço no Render

1. Acesse **render.com** → **"New +"** → **"Web Service"**
2. Clique em **"Connect GitHub"** e autorize
3. Selecione o repositório `datareport-api`
4. Preencha as configurações:

| Campo | Valor |
|---|---|
| Name | `datareport-api` |
| Region | `Ohio (US East)` |
| Branch | `main` |
| Runtime | `Docker` ✅ |
| Instance Type | `Free` |

5. Clique em **"Advanced"** e adicione as variáveis de ambiente:

| Key | Value |
|---|---|
| `DATAREPORT_API_KEY` | Uma senha forte (ex: `minha-chave-2026-xyz`) |
| `DATAREPORT_EMPRESA` | Nome da sua empresa |

6. Clique em **"Create Web Service"**
7. Aguarde o build (~5 minutos na primeira vez)

---

### 1.3 — Confirmar que está funcionando

Após o build, copie sua URL (ex: `https://datareport-api.onrender.com`) e abra no navegador.

Deve aparecer:
```json
{"status": "ok", "service": "DataReport API"}
```

✅ **API no ar!** Copie essa URL — você vai precisar dela no próximo passo.

---

## 📋 PARTE 2 — Configurar o Google Apps Script

### 2.1 — Criar o projeto

1. Acesse **script.google.com**
2. Clique em **"Novo projeto"**
3. Renomeie para `DataReport` (opcional)
4. Apague todo o conteúdo padrão (**Ctrl+A** → **Delete**)
5. Cole todo o conteúdo do arquivo `Codigo.gs`

---

### 2.2 — Preencher as configurações

Na v2 os segredos **não ficam no código**: cadastre em
**Project Settings (⚙️) > Script properties** (ou rode a função
`setupProperties()` 1 vez e depois apague os valores dela):

| Propriedade | Valor |
|---|---|
| `RENDER_URL` | URL da API + `/generate` (ex.: `https://SEU-SERVICO.onrender.com/generate`) |
| `API_KEY` | A mesma chave de `DATAREPORT_API_KEY` do Render |
| `EMPRESA` | Nome que aparece no rodapé dos relatórios |

Opcionais (vazios = recurso desligado): `DRIVE_FOLDER_ID`,
`SHEETS_LOG_ID`, `TWILIO_SID`, `TWILIO_TOKEN`, `TWILIO_FROM`,
`WHATSAPP_TO`.

---

### 2.3 — Configurações opcionais

```javascript
// Salvar relatórios no Google Drive automaticamente
// → Abra a pasta no Drive, copie o ID da URL e cole aqui
const DRIVE_FOLDER_ID = "";  // ex: "1ABCdef123..."

// Registrar histórico em uma planilha Google Sheets
// → Crie uma planilha, copie o ID da URL e cole aqui
const SHEETS_LOG_ID = "";    // ex: "1XYZabc456..."
```

**Como obter o ID da pasta do Drive:**
- Abra a pasta no Drive
- A URL será: `https://drive.google.com/drive/folders/1ABCdef123...`
- O ID é a parte após `/folders/`

---

### 2.4 — Autorizar e ativar

1. Salve com **Ctrl+S**
2. No dropdown de funções (topo), selecione **`setupTrigger`**
3. Clique em **▶ Executar**
4. O Google pedirá permissões — clique em **"Revisar permissões"** → **"Avançado"** → **"Ir para DataReport"** → **"Permitir"**
5. Nos logs deve aparecer:
```
✓ Triggers configurados!
  • checkEmails → a cada 1 minuto
  • pingServer  → a cada 5 minutos
```

✅ **Automação ativa!** Pode fechar o Apps Script — ele roda nos servidores do Google.

---

## 📱 PARTE 3 — Usar o sistema

### Como gerar um relatório

1. Abra o **Gmail** no celular ou PC
2. Crie um novo e-mail **para si mesmo**
3. **Assunto:** será o título do relatório (ex: `Vendas Março 2026`)
4. **Anexo:** qualquer arquivo `.csv` ou `.xlsx` — também vale
   `.csv.txt` (o WhatsApp acrescenta `.txt` ao baixar o CSV; a v2
   aceita e normaliza o nome)
5. **Envie!**

Em até **1-2 minutos** você receberá a resposta com o resumo do
relatório no corpo do e-mail (registros, qualidade, totais) e:

| Arquivo | Conteúdo |
|---|---|
| `📄 relatorio.pdf` | Relatório completo com gráficos, capa com logo, tema escuro |
| `📊 relatorio.xlsx` | Planilha formatada com estatísticas e distribuições |
| `📝 relatorio.md` | Versão Markdown estruturada |
| `🌐 relatorio.html` | Dashboard interativo — abra no navegador |

Se o e-mail não tiver nenhum anexo válido, você recebe uma resposta
explicando o problema e como reenviar — nunca mais fica sem resposta.

---

## 🔧 Ajustes e personalizações

### Alterar o intervalo de verificação de e-mails

No `Codigo.gs`, na função `setupTrigger()`:
```javascript
// Linha que controla o intervalo (mínimo: 1 minuto)
ScriptApp.newTrigger("checkEmails").timeBased().everyMinutes(1).create();
//                                                              ↑ altere aqui
```
Após alterar, execute `setupTrigger()` novamente.

---

### Atualizar a logo da empresa

A logo fica em `datareport/assets/logo.png` — é só substituir o arquivo
por outra imagem PNG com o mesmo nome. Sem base64 no código.

---

### Alterar as cores do relatório

Em `datareport/config.py`, altere a variável `PALETTE`:
```python
PALETTE = ["#f59e0b", "#ef4444", "#10b981", "#3b82f6",
            "#8b5cf6", "#ec4899", "#06b6d4", "#84cc16"]
```

---

### Pausar o monitoramento

No Apps Script, execute a função `removeTrigger()`.
Para reativar, execute `setupTrigger()` novamente.

---

## 🛠️ Solução de problemas

| Problema | Solução |
|---|---|
| E-mail não chega | Verifique em **Apps Script → Execuções** se há erros |
| Erro 500 | Veja os logs em **Render → Deployments → Logs** |
| Erro 502 | Servidor adormeceu — o retry automático vai resolver |
| Erro 405 | A `RENDER_URL` está sem `/generate` no final |
| CSV não lido | Verifique se o arquivo tem mais de 1 coluna |
| Arquivo vazio / inválido | A v2 responde com erro amigável em pt-BR (exit 2 na CLI, 400 na API) — sem traceback |
| Anexo `.csv.txt` | Aceito desde a v2 (o nome é normalizado para `.csv`) |
| Build falhou | Confirme que o `Dockerfile` está no repositório |

---

## 📦 O que cada arquivo faz

### `main.py` + pacote `datareport/`
CLI fina + pacote com a lógica separada por responsabilidade: `loader`
(leitura e validação), `analysis` (estatísticas, qualidade, insights),
`charts` (gráficos), `report_pdf` / `report_excel` / `report_markdown` /
`report_html` (saídas), `summary` (resumo JSON) e `pipeline`
(orquestração). Recebe um CSV/Excel e gera:
- Estatísticas numéricas completas (média, desvio, percentis, assimetria, curtose)
- Distribuições categóricas com gráficos de pizza ou barras
- Matriz de correlação com heatmap
- Insights automáticos (outliers, dominância, correlações, variabilidade)
- Nota de qualidade A–F
- Suporte a arquivos grandes (amostragem automática acima de 50k linhas)

### `app.py`
API Flask que:
- Recebe o CSV via POST `/generate` (aceita também `.csv.txt`)
- Valida a API Key no header `X-API-Key`
- Roda o `main.py` em subprocesso
- Erro de validação volta 400 com mensagem amigável em pt-BR; só erro
  inesperado volta 500
- Retorna um ZIP com PDF + Excel + MD + HTML + `summary.json`

### `Codigo.gs` (v8)
Apps Script que:
- Monitora o Gmail a cada 1 minuto
- Pinga o servidor a cada 5 minutos para não adormecer
- Detecta e-mails não lidos com `.csv` ou `.xlsx` anexado (aceita `.csv.txt`)
- Se não houver anexo válido, responde explicando o problema
- Chama a API e extrai o ZIP (inclui o `summary.json`)
- Responde o e-mail com os 4 arquivos + resumo no corpo (texto puro, sem emoji)
- Erro 400 da API não gera retry; erro 500/502 tem retry automático (até 3 tentativas)
- Limpeza automática de retries antigos (>7 dias)
- Log opcional no Google Sheets
- Salvamento opcional no Google Drive

---

## 💰 Custos

| Serviço | Plano | Custo |
|---|---|---|
| GitHub | Free | R$ 0 |
| Render.com | Free (750h/mês) | R$ 0 |
| Google Apps Script | Free | R$ 0 |
| Gmail | Free | R$ 0 |
| **Total** | | **R$ 0/mês** |

---

## 📝 Notas importantes

- **Segurança:** nunca compartilhe o arquivo `Codigo.gs` com a `API_KEY` preenchida
- **Render Free:** o servidor pode adormecer após 15 min sem uso — o `pingServer` previne isso
- **Gmail:** o assunto do e-mail enviado vira o título do relatório gerado
- **Múltiplos arquivos:** você pode anexar vários CSVs/Excel no mesmo e-mail
- **Tamanho máximo:** arquivos acima de 50k linhas são amostrados automaticamente em 10k linhas

---

*Gerado com ❤️ — DataReport CLI*
