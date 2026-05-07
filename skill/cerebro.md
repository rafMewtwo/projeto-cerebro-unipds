---
name: cerebro
description: >
  EXEMPLO de skill — mostra como ligar uma skill do Claude a um MCP de RAG
  sobre um corpus de estudos pessoal. Adapte os campos abaixo pro seu material.
---

# Cerebro (skill de EXEMPLO)

> Este arquivo e um **modelo de skill**. Substitua os trechos `<...>` pelos
> dados do seu corpus antes de instalar.

## O que essa skill faz (exemplo)

Quando o usuario faz uma pergunta sobre o conteudo indexado, a skill instrui o
Claude a invocar tools de busca semantica via MCP e retornar uma resposta
sintetizada.

## Como carregar as ferramentas

```
ToolSearch("select:mcp__<nome-do-mcp>__search_content,mcp__<nome-do-mcp>__get_modulos,mcp__<nome-do-mcp>__get_chunk")
```

Substitua `<nome-do-mcp>` pelo nome que voce configurou no seu `.mcp.json`.

## Ferramentas (exemplo)

### `search_content`

Busca semantica no corpus indexado.

**Parametros:**
- `query` (obrigatorio): a pergunta ou tema.
- `modulo` (opcional): filtrar por modulo.
- `source_type` (opcional): `"aula"`, `"codigo"`, `"leitura"`, `"referencia"`.
- `k` (opcional): numero de resultados.

### `get_modulos`

Lista modulos disponiveis no corpus.

### `get_chunk`

Busca um chunk por UUID retornado em uma busca anterior.

## Exemplos de prompts que disparariam a skill (substitua pelo seu dominio)

- "O que o Erick falou sobre <tema>?"
- "Em qual modulo aparece <tema>?"
- "Me da um exemplo de codigo sobre <tema>"
- "Quantos modulos tem?"

## Formato de resposta (sugerido)

- Responda em portugues brasileiro.
- Cite o modulo/titulo do chunk quando disponivel.
- Inclua o link da fonte se houver `source_url` no chunk.
- Sintetize — nao cole transcricoes brutas.

## Onde apontar o MCP

No `.mcp.json` (EXEMPLO):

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

Endpoint publico foi desativado — rode o MCP local (ver `../mcp-server/`).
