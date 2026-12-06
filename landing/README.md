# Landing page do DataReport

`index.html` é uma página única e autocontida (sem dependências externas,
só fontes do sistema) que apresenta o DataReport: o que ele faz, como
funciona em 3 passos, um exemplo real de saída e os 4 arquivos entregues.
Tema escuro, responsiva. Todos os números da página são dados fictícios
de teste — há uma nota no rodapé dizendo isso.

Contato da página: jonilsondasilva123@gmail.com (link `mailto:`).
Nenhum segredo, nenhuma chave e nenhuma chamada de backend na página.

## Como publicar (2 opções)

### Opção A — GitHub Pages (grátis, recomendado)
1. Suba a pasta `landing/` para o repositório `Jonilson3/Automa-o-e-mail-`
   (branch `main`).
2. No GitHub, vá em **Settings → Pages → Build and deployment**,
   escolha **Deploy from a branch**, branch `main`, pasta `/landing`.
3. A página fica no ar em
   `https://jonilson3.github.io/Automa-o-e-mail-/` (o GitHub mostra a
   URL exata na mesma tela).
4. Para atualizar, basta subir o `index.html` novo — o Pages
   republica sozinho em ~1 minuto.

### Opção B — Render Static Site (grátis)
1. No dashboard do Render, **New → Static Site**.
2. Conecte o repositório `Jonilson3/Automa-o-e-mail-`, branch `main`.
3. **Publish Directory:** `landing`
   (Build Command: deixe vazio — a página não precisa de build).
4. O Render gera uma URL `https://datareport-landing.onrender.com`
   (o nome exato pode variar) — dá para trocar por um domínio próprio
   depois, em **Settings → Custom Domain**.

## Testar localmente antes de publicar

```bash
cd landing
python3 -m http.server 8000
# abrir http://localhost:8000 no navegador
```
