# Skill: Cerebro (EXEMPLO)

Modelo de skill para o Claude Code mostrando como conectar uma skill a um MCP
de busca semantica sobre corpus pessoal.

> Endpoint publico desativado. Pra usar, rode o MCP local
> (ver [`../mcp-server/`](../mcp-server/)) com **seu proprio conteudo**.

## Como instalar (exemplo)

1. Rode o MCP server local.
2. Adicione ao `.mcp.json` (substitua pelo nome que quiser):

```json
{
  "mcpServers": {
    "<nome-do-mcp>": {
      "type": "http",
      "url": "http://localhost:8787/mcp"
    }
  }
}
```

3. Copie `cerebro.md` pra `.claude/skills/`:

```bash
mkdir -p .claude/skills
cp skill/cerebro.md .claude/skills/
```

4. Edite `cerebro.md` substituindo os `<...>` pelos dados do seu dominio.

5. Reinicie o Claude Code.

## Como funciona por baixo (exemplo)

```
Voce pergunta algo
    | Skill detecta keywords
    | Claude carrega as ferramentas MCP via ToolSearch
    | Chama search_content ou get_modulos
    | MCP Server processa
    | HuggingFace gera embedding (bge-m3, 1024d)
    | Supabase pgvector busca chunks mais similares
    | Claude sintetiza a resposta
```

## Requisitos

- Claude Code (ou Claude Desktop com suporte a MCP)
- MCP server proprio rodando (local ou hospedado por voce)
- Corpus proprio ja indexado via `ingestion/`
