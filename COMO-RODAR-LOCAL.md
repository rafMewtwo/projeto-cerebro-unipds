# Como rodar local (passo-a-passo)

Guia testado em Windows 11. Substitua `\` por `/` no Mac/Linux.

## Pre-requisitos

- Node.js v18+
- Python 3.10+
- Conta no Supabase (free tier ok)
- Token HuggingFace (free)

---

## 1. Clonar e configurar `.env`

```bash
cp .env.example .env
```

Edite `.env` com:
- `SUPABASE_URL` e `SUPABASE_SERVICE_KEY` (Supabase -> Settings -> API)
- `SUPABASE_ANON_KEY` (mesma tela, chave publica)
- `HF_API_TOKEN` (https://huggingface.co/settings/tokens)

---

## 2. Aplicar schema no Supabase

No **SQL Editor** do Supabase, cole o conteudo de [`supabase/schema.sql`](supabase/schema.sql) e rode.

Cria: extensao `vector`, tabela `chunks`, indice HNSW, tabela `edges`, tabela `queries_log`.

---

## 3. Preparar conteudo proprio

> **Importante:** este repo nao inclui nenhum conteudo de aula por direitos autorais.
> A pasta [`content-amostra/`](content-amostra/) so tem **placeholders mostrando o formato esperado**.
>
> Pra rodar de verdade voce precisa indexar **seu proprio corpus**:
> - anotacoes/transcricoes proprias
> - material aberto (creative commons, dominio publico)
> - conteudo onde voce tenha autorizacao explicita do autor
>
> Organize em `content/disciplinas/<sua-disciplina>/` seguindo a estrutura dos placeholders.

### Opcao A: arquivos prontos (Markdown / JSON)

Basta colocar seus `.md` em `content/disciplinas/<sua-disciplina>/aulas/` e seguir pro passo 4.

### Opcao B: scraping (esqueleto generico)

Se voce for capturar legendas `.vtt` de paginas com `<video>` (so em conteudo que voce tem direito de acessar):

```bash
cd scraper
npm install
npx playwright install chromium
# Edite scraper/aulas.js com as URLs que voce vai capturar
node scrape.js
cd ..
python ingestion/vtt_to_md.py --dir content/disciplinas/<sua-disciplina>/aulas
```

---

## 4. Ingestao (gera embeddings e popula o banco)

```bash
python -m venv .venv
.venv\Scripts\activate              # Windows
# source .venv/bin/activate         # Mac/Linux

pip install -r ingestion/requirements.txt
```

> Primeira vez baixa ~2GB do `bge-m3`. Aguarde.

```bash
python ingestion/run.py             # popula chunks
python ingestion/visualize.py       # gera coordenadas 3D + edges
python ingestion/sanity_check.py "o que sao embeddings?"
```

O `sanity_check` deve imprimir top-5 chunks relevantes — confirma que tudo subiu.

---

## 5. Subir o MCP server (local)

```bash
cd mcp-server
npm install
npx wrangler dev
```

Sobe em `http://localhost:8787/mcp`. Pra usar no Claude Code, adicione ao `.mcp.json`:

```json
{
  "mcpServers": {
    "cerebro-unipds": {
      "type": "http",
      "url": "http://localhost:8787/mcp"
    }
  }
}
```

Teste: pergunte ao Claude "quais modulos tem na pos?" — ele deve invocar `get_modulos`.

---

## 6. Subir o frontend 3D

```bash
cd frontend
node server.js
```

Abre em `http://localhost:4000`. Voce deve ver:
- Grafo 3D com seus chunks como neuronios coloridos
- Hover mostra tooltip
- Click abre a fonte original (se houver `source_url` no chunk)
- Ao fazer uma busca via Claude, neuronios ativados acendem ao vivo

---

## 7. (Opcional) Skill no Claude

Copie `skill/cerebro.md` pra `~/.claude/skills/cerebro.md` (ou onde sua instalacao do Claude le skills). A partir dai, perguntas sobre o conteudo indexado invocam a skill automaticamente.

---

## Troubleshooting

| Sintoma | Causa provavel |
|---|---|
| `bge-m3` falha em baixar | Sem espaco em disco (~2GB) ou conexao instavel |
| `sanity_check.py` retorna vazio | Schema nao aplicado, ou ingestao falhou — confira com `python ingestion/test_connection.py` |
| Frontend nao acende neuronios | RLS no Supabase bloqueando subscribe — habilite Realtime em `queries_log` no painel |
| Wrangler nao roda | Falta `npm install` em `mcp-server/`, ou `HF_API_TOKEN` nao configurado em `wrangler.toml` |
