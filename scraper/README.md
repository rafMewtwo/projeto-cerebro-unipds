# Scraper de Legendas (esqueleto / exemplo)

Esqueleto generico em Playwright que captura legendas `.vtt` de paginas com `<video>`.

> **Uso responsavel:** so capture conteudo que voce tem direito de acessar
> (curso onde voce e aluno matriculado, material proprio, conteudo aberto, etc.).

## Setup

```bash
cd scraper
npm install
npx playwright install chromium
```

## Como usar

### 1. Edite `aulas.js`

Substitua os exemplos pelos dados do material que voce vai capturar:

```js
export const AULAS = [
  {
    modulo: 1,
    aula: 1,
    titulo: "Titulo da aula",
    professor: "Nome do professor",
    source: "https://exemplo.com/pagina-da-aula",  // <- URL da pagina com o <video>
  },
  // ...
];
```

### 2. Rode

```bash
node scrape.js
```

Output em `content/disciplinas/<disciplina>/aulas/`:
- `modulo01-aula01.vtt` — legenda
- `modulo01-aula01.meta.json` — metadados

### 3. Converte pra Markdown

```bash
cd ..
python ingestion/vtt_to_md.py --dir content/disciplinas/<disciplina>/aulas
```

## Customizacao

`scrape.js` assume que a pagina expoe `<video><track src="...">`. Se o seu player tiver outra estrutura (legenda dentro de iframe, API separada, etc.), adapte a funcao `captureFromPage` em [`scrape.js`](./scrape.js).
