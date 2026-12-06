# DataReport — Rotação de segredos (fazer ANTES de usar o `Codigo.gs` novo)

O arquivo antigo `Codigo_v2.gs.txt` tem segredos escritos direto no
código: a chave da API do DataReport, as credenciais do Twilio (SID e
token) e um número de WhatsApp. Pior: esse arquivo **já está dentro do
repositório no GitHub** (foi subido lá em março), ou seja, quem tem
acesso ao repositório já viu esses valores. Por isso a ordem importa:
**primeiro rotacione (troque) os segredos, depois apague o arquivo
antigo**. Trocar a fechadura antes de jogar a chave velha fora.

Nenhum valor secreto está escrito neste arquivo — só os passos.

## 1. Gerar a chave nova da API

No computador (ou no Termux), gere uma chave forte. Não salve a saída
em nenhum arquivo nem commite:

```bash
python3 -c "import secrets; print(secrets.token_urlsafe(32))"
```

Guarde essa chave num lugar seguro por enquanto (gerenciador de
senhas ou anotação temporária). Ela vai para **dois lugares com o
mesmo valor**:

- **Render** — variável de ambiente `DATAREPORT_API_KEY` do serviço
  (ver `DEPLOY_RENDER.md`).
- **Apps Script** — Script property `API_KEY` (passo 3 abaixo).

Depois de trocar nos dois lugares, a chave antiga para de funcionar.
É isso que "rotacionar" significa: a chave vazada vira inútil.

## 2. Rotacionar o token do Twilio

1. Abra o [Twilio Console](https://console.twilio.com/) e entre na
   conta do Twilio.
2. Vá em **Account** → **API keys & tokens** (ou **Account Keys**).
3. Em **Auth Token**, clique para **regenerar/criar um novo token**
   (o Console mostra o token novo uma única vez — copie na hora).
4. Se preferir, crie uma **API Key + Secret** nova e apague a antiga.
5. O **Account SID não muda** — ele é um identificador, não um
   segredo. Só o token precisa ser trocado.

Depois, cadastre o token novo como Script property `TWILIO_TOKEN`
(passo 3). O `TWILIO_SID` continua o mesmo de antes.

Se não usa mais o WhatsApp do DataReport, pode pular este passo e
deixar as propriedades do Twilio vazias — o `Codigo.gs` novo
simplesmente não envia WhatsApp nesse caso.

## 3. Cadastrar os segredos no Apps Script (PropertiesService)

1. Abra o projeto em [script.google.com](https://script.google.com/).
2. Apague o conteúdo antigo e cole o `Codigo.gs` novo (o arquivo
   limpo desta pasta).
3. Cadastre as propriedades **sem escrever os valores no código**,
   de um destes dois jeitos:
   - **Jeito 1 (recomendado):** Project Settings (⚙️, no menu
     esquerdo) → **Script properties** → **Add script property**,
     uma por vez, com os nomes exatos:
     `RENDER_URL`, `API_KEY`, `EMPRESA`, `DRIVE_FOLDER_ID`,
     `SHEETS_LOG_ID`, `TWILIO_SID`, `TWILIO_TOKEN`, `TWILIO_FROM`,
     `WHATSAPP_TO`.
   - **Jeito 2:** preencha os valores na função `setupProperties()`
     no topo do `Codigo.gs`, rode ela **uma vez** e **apague os
     valores da função logo depois** (deixe as aspas vazias).
4. Valores a cadastrar:
   - `RENDER_URL` — `https://SEU-SERVICO.onrender.com/generate`
     (a URL do serviço no Render + `/generate`).
   - `API_KEY` — a chave nova gerada no passo 1 (igual à do Render).
   - `EMPRESA` — nome da empresa que aparece nos relatórios.
   - `DRIVE_FOLDER_ID` e `SHEETS_LOG_ID` — opcionais, deixe vazios
     se não usa Drive/Sheets.
   - `TWILIO_*` e `WHATSAPP_TO` — só se usa o WhatsApp; o
     `WHATSAPP_TO` é o seu número no formato `whatsapp:+55...`.

## 4. Ativar e testar

1. No Apps Script, rode `setupTrigger()` (menu de funções no topo →
   ▶ Executar). Autorize as permissões do Google quando pedir.
2. Mande um e-mail para você mesmo com um `.csv` anexado.
3. Em 1 a 2 minutos deve chegar a resposta com PDF, Excel, Markdown
   e HTML. Confira os logs em **Executions** se algo falhar.
4. Se der erro de API (status 401), a chave no Apps Script e no
   Render não estão iguais — confira os dois.

## 5. O que fazer com o arquivo antigo (`Codigo_v2.gs.txt`)

1. **Depois** de rotacionar tudo e testar o novo, apague o arquivo
   antigo desta pasta local.
2. **No GitHub, o arquivo antigo já está no histórico do repositório**
   (foi subido em março). Apagar o arquivo do `main` agora **não
   apaga o histórico**. Para limpar de vez seria preciso reescrever
   o histórico com `git filter-repo` ou BFG — é avançado e tem risco
   de bagunçar o repositório. Como os segredos já foram rotacionados
   (passos 1 e 2), os valores antigos do histórico **não servem mais
   para nada**, e isso já resolve o risco.
3. **Nunca** suba o `Codigo.gs` novo com valores preenchidos, nem o
   `Codigo_v2.gs.txt` antigo, para nenhum repositório.

## Resumo da ordem

1. Gere a chave nova da API.
2. Regenere o token do Twilio.
3. Cadastre tudo nas Script properties.
4. Cole o `Codigo.gs` novo, rode `setupTrigger()`, teste com um e-mail.
5. Apague o arquivo antigo local. O histórico do GitHub fica como
   registro, mas com segredos já invalidados.
