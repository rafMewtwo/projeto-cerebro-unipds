# Cerebro

> Projeto submetido a competicao de melhores projetos de uma pos-graduacao em Engenharia de Software com IA Aplicada.

**Cerebro** e um RAG (Retrieval Augmented Generation) sobre um corpus pessoal de estudos, com:

- **MCP Server** remoto que o Claude consulta como ferramenta
- **Skill** que orquestra perguntas sobre a disciplina dentro do Claude
- **Frontend 3D** estilo "cerebro" — cada chunk indexado e um neuronio, e quando alguem busca via Claude, os neuronios ativados acendem em **tempo real** pra todos os visitantes verem

O projeto integra na pratica varios temas da disciplina — embeddings, vector DB, MCPs, agentes, prompts, scraping com Playwright, modelos remotos. Veja o mapa abaixo.

---

## Demo

| Recurso | Como acessar |
|---|---|
| MCP server | Rode local com `cd mcp-server && npx wrangler dev` (endpoint publico foi desativado) |
| Frontend 3D (local) | `cd frontend && node server.js` -> `http://localhost:4000` |
| Skill no Claude | Ver `skill/cerebro.md` |

Screenshots em [`docs/screenshots/`](docs/screenshots/).

---

## Como os temas estudados aparecem no projeto

Tabela de como conceitos da pos-graduacao foram aplicados na pratica:

| Tema | Onde aparece no projeto |
|---|---|
| Redes neurais / vetores de features | `ingestion/embed.py` usa `bge-m3` (1024 dimensoes) — cada chunk vira um vetor |
| Sistemas de recomendacao / similaridade vetorial | `ingestion/visualize.py` — top-5 vizinhos de cada chunk viram as **arestas** do grafo (`edges`) |
| Tokens e janela de contexto de LLMs | `ingestion/chunk.py` faz chunking ~600 tokens com `tiktoken` |
| Prompts estruturados | `mcp-server/src/` retorna chunks em JSON; a Skill instrui formato de resposta |
| Agentes de IA / tool-calling | MCP server expoe **3 tools** (`search_content`, `get_modulos`, `get_chunk`) que o Claude escolhe sozinho |
| MCPs / scraping / Skills | `mcp-server/` (Cloudflare Workers + MCP SDK), `scraper/` (Playwright), `skill/cerebro.md` (Claude Skill) |
| Modelos remotos / inferencia em runtime | `mcp-server/src/` chama **HuggingFace Inference API** pra gerar embedding da query |
| RAG / Embeddings / Vector DB | Stack inteira: `pgvector` no Supabase + `bge-m3` + busca semantica HNSW |

---

## Arquitetura em 1 paragrafo

`scraper/` (Playwright) e um esqueleto generico que captura legendas `.vtt` de paginas com `<video>` — **adapte ao seu material e use so em conteudo que voce tem direito de acessar**. `ingestion/` converte pra `.md`, faz chunking, gera embeddings com `bge-m3` (local, 1024d) e persiste no **Supabase + pgvector**. O `mcp-server/` (Cloudflare Workers) expoe 3 tools de RAG; quando o Claude chama `search_content`, o Worker pega o embedding da query via HuggingFace Inference API, faz busca vetorial no Postgres, **loga a query** e retorna os chunks. A query logada dispara um evento via **Supabase Realtime** que o `frontend/` (THREE.js puro, sem framework) recebe — os neuronios ativados acendem no grafo 3D pra todos os visitantes em tempo real.

Detalhes em [`ARQUITETURA.md`](ARQUITETURA.md).

---

## Estrutura

```
projeto-cerebro-unipds/
├── README.md              <- este arquivo
├── ARQUITETURA.md         <- diagrama do fluxo
├── COMO-RODAR-LOCAL.md    <- passo-a-passo pro avaliador rodar tudo
├── .env.example
├── scraper/               <- Playwright (esqueleto generico de scraping)
├── ingestion/             <- chunking + embeddings + UMAP + persist
├── mcp-server/            <- MCP em Cloudflare Workers
├── frontend/              <- THREE.js + Realtime
├── skill/                 <- Claude Skill que invoca o MCP
├── supabase/schema.sql    <- schema reproduzivel do banco
├── content-amostra/       <- estrutura de exemplo (placeholders) mostrando o formato esperado
└── docs/screenshots/
```

---

## Stack

| Camada | Tecnologia |
|---|---|
| Scraping | Playwright (Node) |
| Banco / Vector DB | Supabase (Postgres + pgvector + HNSW) |
| Embeddings (ingestao) | `bge-m3` local (1024d, multilingual) |
| Embeddings (runtime) | HuggingFace Inference API |
| Chunking | `tiktoken` ~600 tokens |
| Reducao 1024d -> 3d | UMAP + HDBSCAN |
| MCP server | TypeScript + MCP SDK + Cloudflare Workers |
| Skill | Claude Skill (markdown) |
| Frontend | THREE.js raw (Points + ShaderMaterial) |
| Realtime | Supabase Realtime + Presence |

**Custo de hospedagem: $0/mes** (free tiers de Supabase + Cloudflare Workers).

---

## Como rodar

Resumo:

```bash
# 1. Scraper (Playwright) — adapte aulas.js pro seu material
cd scraper && npm install && npx playwright install chromium && node scrape.js

# 2. Converter VTT -> Markdown
python ingestion/vtt_to_md.py --dir content/disciplinas/<sua-disciplina>/aulas

# 3. Ingestao (RAG)
python -m venv .venv && .venv\Scripts\activate
pip install -r ingestion/requirements.txt
python ingestion/run.py
python ingestion/visualize.py

# 4. MCP server
cd mcp-server && npm install && npx wrangler dev

# 5. Frontend 3D
cd frontend && node server.js   # http://localhost:4000
```

Passo-a-passo completo em [`COMO-RODAR-LOCAL.md`](COMO-RODAR-LOCAL.md).

> **Sobre o conteudo:** por direitos autorais, este repositorio nao inclui nenhum material de aulas. A pasta [`content-amostra/`](content-amostra/) traz apenas placeholders mostrando o **formato esperado** pela ingestao. Pra rodar de verdade, voce precisa indexar **seu proprio corpus** (anotacoes, transcricoes proprias, material aberto, ou conteudo onde voce tenha autorizacao de uso).

---

## Decisoes tecnicas (o que aprendi construindo)

- **Por que `bge-m3` e nao OpenAI embeddings?** Multilingual, open-weight, 1024d, roda offline. Util quando o corpus e em portugues — modelos so-ingles perdem nuance.
- **Por que UMAP no lugar de t-SNE?** UMAP preserva estrutura global melhor — clusters de modulos ficam visualmente coerentes no grafo 3D.
- **Por que Cloudflare Workers e nao um Node tradicional?** MCP precisa ser HTTP remoto pra Skills do Claude consumirem. Workers tem cold start ~0ms e free tier generoso.
- **Por que THREE.js puro?** Centenas de nodes + edges em 1 draw call (Points + ShaderMaterial) -> 60fps. Frameworks 3D (react-three-fiber etc.) adicionariam overhead sem ganho.
- **Por que Realtime?** O "uau" do projeto e ver outras pessoas pesquisando ao vivo. Supabase Realtime e free e nativo no banco que ja uso.
- **HF Inference API em runtime e nao `bge-m3` no Worker?** Workers tem limite de 128MB de RAM — modelo nao cabe. HF resolve com latencia ~500ms e free tier.

---

## Variaveis de ambiente

| Variavel | Descricao | Onde encontrar |
|---|---|---|
| `SUPABASE_URL` | URL do projeto | Supabase -> Settings -> API |
| `SUPABASE_SERVICE_KEY` | Chave secreta (ingestao + MCP) | Supabase -> API Keys -> service_role |
| `SUPABASE_ANON_KEY` | Chave publica (frontend) | Supabase -> API Keys -> Publishable |
| `HF_API_TOKEN` | Token HuggingFace | https://huggingface.co/settings/tokens |

Copie de [`.env.example`](.env.example).

---

## Autor

Rafael Ponciano.
