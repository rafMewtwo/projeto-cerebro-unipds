# Arquitetura

## Fluxo end-to-end

```
                        +---------------------------+
                        |   Fonte de conteudo       |
                        |   (paginas com <video>,   |
                        |    arquivos .md, etc.)    |
                        +-------------+-------------+
                                      |
                       (1) Playwright headless (opcional)
                                      |
                                      v
                        +---------------------------+
                        |   scraper/  (Node)        |
                        |   captura .vtt generico   |
                        +-------------+-------------+
                                      |
                                      v
                        content/disciplinas/.../aulas/*.vtt
                                      |
                       (2) vtt_to_md.py
                                      v
                        content/.../*.md (com timestamps)
                                      |
                       (3) chunking + bge-m3 + UMAP
                                      v
                        +---------------------------+
                        |   Supabase (Postgres)     |
                        |   - chunks (vector 1024)  |
                        |   - edges (top-k vizinhos)|
                        |   - queries_log           |
                        +------+--------------+-----+
                               ^              |
                               |              | Realtime (postgres_changes)
                  (4) RAG search|              |
                               |              v
              +----------------+----+   +-----+---------------------+
              |  mcp-server         |   |  frontend/ (THREE.js)     |
              |  Cloudflare Workers |   |  - nodes + edges          |
              |  3 tools (MCP)      |   |  - acende neuronios       |
              |  HF embeddings API  |   |    quando ha query nova   |
              +----------+----------+   +-----+---------------------+
                         ^                    ^
                         |                    | (visitantes)
                         | tool-call          |
                         |                    |
                  +------+-------+      +-----+--------+
                  |  Claude      |      |  Browser     |
                  |  + Skill     |      |  qualquer    |
                  |  cerebro     |      |              |
                  +--------------+      +--------------+
```

## Componentes

### 1. `scraper/` — Coleta (esqueleto generico)

- Playwright headless abre paginas com `<video>` (esqueleto adaptavel)
- Le o `<track>` da legenda e baixa o `.vtt`
- Salva `.vtt` + `.meta.json` por entrada
- Config em `scraper/aulas.js` (use so com material que voce tem direito de acessar)

### 2. `ingestion/` — Pipeline RAG

- `vtt_to_md.py` — converte legendas em markdown com frontmatter + timestamps inline a cada 30s (pra deep-link na fonte)
- `chunk.py` — chunking ~600 tokens com overlap usando `tiktoken`
- `embed.py` — `bge-m3` local gera vetores 1024d
- `persist.py` — grava em `chunks` no Supabase
- `visualize.py` — UMAP reduz 1024d -> 3d, HDBSCAN agrupa em clusters, top-k vizinhos viram `edges`
- `run.py` — orquestra tudo: aulas, codigo, leituras, referencias

### 3. `mcp-server/` — RAG remoto

- TypeScript + `@modelcontextprotocol/sdk` em Cloudflare Workers
- 3 tools expostas:
  - `search_content(query, k, modulo?, source_type?)` — RAG semantico
  - `get_modulos()` — lista modulos
  - `get_chunk(id)` — recupera chunk por UUID
- Embedding da query: HuggingFace Inference API (`bge-m3`)
- Busca: Postgres `<=>` (cosine distance) com indice HNSW
- **Loga toda query** em `queries_log` -> dispara Realtime

### 4. `frontend/` — Visualizacao 3D + Realtime

- THREE.js raw, sem framework, sem build step
- `Points` + `ShaderMaterial` -> centenas de nodes em 1 draw call
- Subscribe em `queries_log` via Supabase Realtime
- Quando chega query nova: camera voa pro cluster, neuronios acendem
- Presence pra mostrar quem esta online com cor unica (djb2 hash)

### 5. `skill/cerebro.md` — Skill do Claude

- Skill markdown que ensina o Claude **quando** invocar o MCP
- Exemplos de uso: "qual chunk fala sobre embeddings?", "me da o codigo do exemplo X"

## Decisoes-chave

| Decisao | Alternativa rejeitada | Motivo |
|---|---|---|
| `bge-m3` local pra ingestao | OpenAI `text-embedding-3` | Custo $0, multilingual, open-weight |
| HF Inference API em runtime | `bge-m3` no Worker | Worker limita 128MB RAM |
| Cloudflare Workers | Node Express + VPS | Cold start ~0ms, free tier, MCP precisa ser HTTP remoto |
| THREE.js puro | react-three-fiber | Centenas de nodes em 1 draw call > overhead de framework |
| pgvector + HNSW | Pinecone, Weaviate | Ja uso Supabase, $0 a mais, latencia local |
| UMAP | t-SNE | Preserva estrutura global -> clusters por topico ficam coerentes |
