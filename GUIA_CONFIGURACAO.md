# 🚀 Guia de Configuração — DataReport na Nuvem

## Visão Geral

```
📱 Celular
  → envia e-mail com CSV
      → 📋 Google Apps Script (monitora Gmail a cada 5min)
          → 🚂 Railway (roda main.py, gera PDF + Excel + MD)
              → 📋 Apps Script recebe o ZIP
                  → 📱 Responde o e-mail com os relatórios
```

---

## PARTE 1 — Hospedar a API no Railway

### 1.1 — Prepare a pasta da API

Crie uma pasta com estes arquivos:
```
minha-api/
├── app.py          ← a API Flask
├── main.py         ← o script original (copie o seu)
├── requirements.txt
├── Procfile
└── nixpacks.toml
```

### 1.2 — Crie uma conta no Railway

1. Acesse https://railway.app e clique em **Login with GitHub**
2. Crie uma conta GitHub se não tiver (é gratuito)
3. O plano gratuito do Railway inclui **500 horas/mês** — suficiente para uso pessoal

### 1.3 — Suba o projeto

**Opção A — Via GitHub (recomendado):**
1. Crie um repositório privado no GitHub com os arquivos da pasta `minha-api/`
2. No Railway: **New Project → Deploy from GitHub repo**
3. Selecione o repositório → Railway detecta o `Procfile` e faz o deploy automaticamente

**Opção B — Via Railway CLI:**
```bash
npm install -g @railway/cli
railway login
railway init
railway up
```

### 1.4 — Configure as variáveis de ambiente

No painel do Railway, vá em **Variables** e adicione:

| Variável               | Valor                          |
|------------------------|-------------------------------|
| `DATAREPORT_API_KEY`   | uma senha forte (ex: `minha-chave-2026-segura`) |
| `DATAREPORT_EMPRESA`   | `Minha Empresa Ltda`           |
| `PORT`                 | `8080` (Railway preenche auto) |

### 1.5 — Copie a URL da sua API

Após o deploy, vá em **Settings → Domains** e copie a URL gerada.
Ela será algo como: `https://meu-projeto-abc123.up.railway.app`

✅ Teste abrindo `https://meu-projeto-abc123.up.railway.app/` — deve aparecer `{"status":"ok"}`

---

## PARTE 2 — Configurar o Google Apps Script

### 2.1 — Acesse o Apps Script

1. Acesse https://script.google.com
2. Clique em **Novo projeto**
3. Apague o conteúdo padrão e cole todo o conteúdo do arquivo `Codigo.gs`

### 2.2 — Preencha as configurações

No início do arquivo, edite as 3 linhas:

```javascript
const RAILWAY_URL = "https://meu-projeto-abc123.up.railway.app/generate"; // ← sua URL
const API_KEY     = "minha-chave-2026-segura";  // ← mesma chave do Railway
const EMPRESA     = "Minha Empresa Ltda";        // ← seu nome
```

### 2.3 — Autorize o script

1. Clique em **Executar → checkEmails** (ou qualquer função)
2. O Google pedirá permissão para acessar Gmail e fazer requisições externas
3. Clique em **Revisar permissões → Avançado → Ir para o projeto → Permitir**

### 2.4 — Ative o monitoramento automático

1. No menu superior, selecione a função `setupTrigger`
2. Clique em **▶ Executar**
3. Pronto! O Apps Script vai verificar seu Gmail a cada **5 minutos**

---

## PARTE 3 — Usar pelo celular

1. Abra o Gmail no celular
2. Crie um e-mail para **seu próprio endereço**
3. **Assunto:** será o título do relatório (ex: `Relatório Vendas Março`)
4. **Anexo:** qualquer arquivo `.csv`
5. Envie! Em até **5 minutos** você receberá a resposta com PDF + Excel + MD

---

## Custos

| Serviço           | Plano gratuito              |
|-------------------|-----------------------------|
| Railway           | 500h/mês (uso pessoal: ok)  |
| Google Apps Script| Gratuito (conta Google)     |
| Gmail             | Gratuito                    |
| **Total**         | **R$ 0,00/mês**             |

---

## Dicas

- **Pausar o monitor:** execute `removeTrigger()` no Apps Script
- **Ver logs:** no Apps Script, clique em **Execuções** no menu lateral
- **Ver logs da API:** no Railway, clique em **Deployments → View Logs**
- O subject do e-mail vira o título do relatório gerado
- Você pode enviar de qualquer e-mail para o seu Gmail — não precisa ser do celular
