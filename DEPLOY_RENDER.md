# DataReport — Deploy no Render (passo a passo)

O que já está pronto: o repositório `Jonilson3/Automa-o-e-mail-`
(branch `main`, commit com as melhorias) já tem `Dockerfile`,
`requirements.txt` com versões fixadas, `app.py` e `main.py`
testados localmente. O que falta é **criar o serviço no Render —
isso precisa do login dele no Render** (conta gratuita). Nada aqui
cria conta nem serviço sozinho.

## Dockerfile x Procfile — qual o Render usa?

- O Render usa o **`Dockerfile`**. Com Runtime **Docker**, ele faz
  o build da imagem e roda o comando do `CMD` do Dockerfile:
  `gunicorn app:app --bind 0.0.0.0:$PORT --timeout 300 --workers 1`.
  O `$PORT` é fornecido pelo próprio Render.
- O **`Procfile.txt` não é usado pelo Render** com Runtime Docker.
  Ele não atrapalha nada — o Render simplesmente ignora. Na v2 ele foi
  removido da pasta; o `Dockerfile` é o único arquivo de inicialização.
- O `Dockerfile` usa `python:3.11-slim`, compatível com as versões
  fixadas no `requirements.txt`.

## Passo 1 — Gerar a chave da API (antes de criar o serviço)

No computador (ou no Termux), gere uma chave forte. Não salve a
saída em arquivo nenhum nem commite:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Copie o valor gerado e guarde num lugar seguro por enquanto. Essa
**mesma chave** vai para dois lugares: variável de ambiente no
Render (passo 3) e Script property `API_KEY` no Apps Script
(ver `ROTACAO_SEGREDOS.md`). Se os dois valores forem diferentes,
a API responde 401 e nada funciona.

## Passo 2 — Criar o Web Service no Render

1. Entre em [render.com](https://render.com/) e faça login (pode
   entrar com a conta do GitHub `Jonilson3`).
2. No Dashboard, clique em **New +** → **Web Service**.
3. Em **Build and deploy from a Git repository**, clique em
   **Next** e selecione o repositório **`Jonilson3/Automa-o-e-mail-`**.
   (Se ele não aparecer, conecte o GitHub em
   **Account Settings → GitHub** e autorize o Render.)
4. Preencha exatamente assim:

   | Campo | Valor |
   |---|---|
   | Name | `datareport-api` |
   | Region | `Ohio (US East)` |
   | Branch | `main` |
   | Runtime | `Docker` |
   | Instance Type | `Free` |

5. **Não** preencha Build Command nem Start Command: com Runtime
   Docker o Render usa o `Dockerfile` do repositório.
6. Clique em **Create Web Service** e aguarde o primeiro build
   (uns 5 minutos). Acompanhe em **Logs** — no final deve aparecer
   algo como `Listening at: http://0.0.0.0:10000` (a porta varia).

## Passo 3 — Variáveis de ambiente (obrigatórias)

Ainda no serviço, vá em **Environment** → **Add Environment
Variable** e crie estas duas:

| Key | Value |
|---|---|
| `DATAREPORT_API_KEY` | a chave gerada no passo 1 |
| `DATAREPORT_EMPRESA` | nome da empresa (ex.: o nome que vai no rodapé dos relatórios) |

Depois de salvar, o Render **redeploya sozinho**. Sem a variável
`DATAREPORT_API_KEY` o serviço falha na largada de propósito —
é a proteção nova do `app.py` para não ficar no ar desprotegido.

## Passo 4 — Confirmar que está no ar

Copie a URL do serviço (ex.: `https://datareport-api.onrender.com`)
e abra no navegador ou rode:

```bash
curl https://datareport-api.onrender.com/
```

Tem que responder:

```json
{"status": "ok", "service": "DataReport API"}
```

Se responder isso, a API está no ar. A primeira chamada pode
demorar (plano Free "acorda" devagar) — espere e tente de novo.

## Passo 5 — Testar o POST /generate

Com um CSV de teste (ex.: o `teste/vendas_exemplo.csv` desta
pasta), rode — troque a URL e a chave pelas suas:

```bash
curl -X POST https://datareport-api.onrender.com/generate \
  -H "X-API-Key: SUA-CHAVE-AQUI" \
  -F "csv=@vendas_exemplo.csv" \
  -F "titulo=Vendas Teste" \
  -o relatorios.zip
```

Tem que baixar um `relatorios.zip` com 5 arquivos dentro:
`.pdf`, `.xlsx`, `.md`, `.html` e `summary.json` (resumo do relatório,
novo na v2). Sem o header `X-API-Key`
ou com a chave errada, a resposta é `401`.

## Passo 6 — Ligar o Apps Script na URL nova

Depois que o serviço estiver no ar:

1. Em `ROTACAO_SEGREDOS.md`, siga o passo 3 (Script properties).
2. `RENDER_URL` = `https://datareport-api.onrender.com/generate`
   (a URL do seu serviço + `/generate`).
3. `API_KEY` = a mesma chave do passo 1.
4. Rode `setupTrigger()` no Apps Script e teste mandando um e-mail
   com CSV anexado.

## Plano Free — o que esperar

- O serviço **adormece após 15 minutos sem uso** (plano Free).
  O Apps Script já pinga a API a cada 5 minutos (`pingServer`),
  o que mantém o serviço acordado na maior parte do tempo.
- O primeiro acesso depois de um período parado pode demorar
  30 a 60 segundos. É normal no plano gratuito.

## Solução de problemas

| Problema | O que fazer |
|---|---|
| Build falhou | Veja os Logs no Render; confira se o `Dockerfile` e o `requirements.txt` estão no `main` |
| Serviço cai na largada | Falta a variável `DATAREPORT_API_KEY` (passo 3) |
| `GET /` não responde | Aguarde o build terminar; plano Free demora na primeira vez |
| `POST /generate` → 401 | A chave no header é diferente da variável no Render |
| `POST /generate` → 500 | Veja os Logs no Render; confira o CSV (precisa de mais de 1 coluna) |
| `POST /generate` → 400 | Arquivo vazio ou inválido — a resposta traz a mensagem amigável em pt-BR |
| `POST /generate` → 502 | Servidor adormecido — espere 1 minuto e tente de novo |
| E-mail não volta com relatório | Veja **Executions** no Apps Script; confira `RENDER_URL` e `API_KEY` nas Script properties |
| E-mail volta explicando que não tinha anexo válido | O anexo não era CSV/Excel — reenvie com o arquivo certo (a v2 aceita `.csv.txt`) |
