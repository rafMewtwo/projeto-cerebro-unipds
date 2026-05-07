/**
 * Cérebro — MCP Server (Stateless, Cloudflare Workers)
 *
 * Expõe ferramentas de busca semântica em um corpus indexado em Supabase + pgvector.
 * Usa WebStandardStreamableHTTPServerTransport (stateless, sem Durable Objects).
 */
import { McpServer } from "@modelcontextprotocol/sdk/server/mcp.js";
import { WebStandardStreamableHTTPServerTransport } from "@modelcontextprotocol/sdk/server/webStandardStreamableHttp.js";
import { z } from "zod";
import { searchContent, getModulos, getChunk, type Env } from "./rag";

function createServer(env: Env): McpServer {
  const server = new McpServer({
    name: "cerebro",
    version: "1.0.0",
  });

  // ── Tool: search_content ──────────────────────────────────────────────
  server.tool(
    "search_content",
    `Busca semântica em um corpus indexado (aulas/anotações, código, leituras, referências).
Retorna os trechos mais relevantes com links quando disponíveis.
Use esta ferramenta sempre que o usuário perguntar sobre conteúdo do corpus indexado.`,
    {
      query: z
        .string()
        .describe("A pergunta ou tema a buscar (ex: 'o que são embeddings?', 'como criar um RAG')"),
      modulo: z
        .number()
        .optional()
        .describe("Filtrar por módulo específico. Omita para buscar em todos."),
      source_type: z
        .enum(["aula", "codigo", "leitura", "referencia"])
        .optional()
        .describe("Filtrar por tipo de conteúdo. Omita para buscar em todos."),
      k: z
        .number()
        .optional()
        .default(5)
        .describe("Número de resultados (padrão: 5, máximo: 10)"),
    },
    async ({ query, modulo, source_type, k }) => {
      try {
        const results = await searchContent(query, env, {
          modulo,
          source_type,
          k: Math.min(k ?? 5, 10),
        });

        if (results.length === 0) {
          return {
            content: [
              {
                type: "text" as const,
                text: `Nenhum resultado encontrado para "${query}". Tente reformular a busca.`,
              },
            ],
          };
        }

        const formatted = results
          .map((r, i) => {
            const header = `[${i + 1}] ${r.source_type.toUpperCase()} | Módulo ${r.modulo ?? "?"} | Similaridade: ${r.similarity.toFixed(3)}`;
            const path = r.heading_path?.join(" > ") || "";
            const link = r.source_url ? `Link: ${r.source_url}` : "";
            return [header, path, link, r.content, "---"].filter(Boolean).join("\n");
          })
          .join("\n\n");

        return {
          content: [{ type: "text" as const, text: formatted }],
        };
      } catch (e: any) {
        return {
          content: [{ type: "text" as const, text: `Erro na busca: ${e.message}` }],
          isError: true,
        };
      }
    }
  );

  // ── Tool: get_modulos ─────────────────────────────────────────────────
  server.tool(
    "get_modulos",
    `Lista todos os módulos disponíveis no corpus indexado com os títulos das entradas.
Use para saber o conteúdo geral antes de fazer buscas específicas.`,
    {},
    async () => {
      try {
        const modulos = await getModulos(env);
        const formatted = modulos
          .map(
            (m) =>
              `Módulo ${m.modulo} (${m.total_aulas} aulas):\n${m.titulos.map((t) => `  - ${t}`).join("\n")}`
          )
          .join("\n\n");
        return { content: [{ type: "text" as const, text: formatted }] };
      } catch (e: any) {
        return {
          content: [{ type: "text" as const, text: `Erro: ${e.message}` }],
          isError: true,
        };
      }
    }
  );

  // ── Tool: get_chunk ───────────────────────────────────────────────────
  server.tool(
    "get_chunk",
    `Retorna o conteúdo completo de um chunk específico pelo ID.
Use quando o usuário quer ver mais detalhes de um resultado da busca.`,
    {
      id: z.string().uuid().describe("ID do chunk (UUID retornado pela busca)"),
    },
    async ({ id }) => {
      try {
        const chunk = await getChunk(id, env);
        if (!chunk) {
          return {
            content: [{ type: "text" as const, text: `Chunk ${id} não encontrado.` }],
          };
        }
        const info = [
          `Tipo: ${chunk.source_type}`,
          `Módulo: ${chunk.modulo ?? "N/A"}`,
          `Aula: ${chunk.aula ?? "N/A"}`,
          chunk.heading_path ? `Seção: ${chunk.heading_path.join(" > ")}` : "",
          chunk.source_url ? `Link: ${chunk.source_url}` : "",
          "",
          chunk.content,
        ]
          .filter(Boolean)
          .join("\n");
        return { content: [{ type: "text" as const, text: info }] };
      } catch (e: any) {
        return {
          content: [{ type: "text" as const, text: `Erro: ${e.message}` }],
          isError: true,
        };
      }
    }
  );

  return server;
}

// ── Worker entry point ────────────────────────────────────────────────────────

export default {
  async fetch(request: Request, env: Env, ctx: ExecutionContext): Promise<Response> {
    const url = new URL(request.url);

    // Health check
    if (url.pathname === "/" || url.pathname === "/health") {
      return new Response(
        JSON.stringify({
          name: "cerebro-mcp",
          status: "ok",
          version: "1.0.0",
        }),
        { headers: { "Content-Type": "application/json" } }
      );
    }

    // MCP endpoint
    if (url.pathname === "/mcp") {
      // CORS preflight
      if (request.method === "OPTIONS") {
        return new Response(null, {
          headers: {
            "Access-Control-Allow-Origin": "*",
            "Access-Control-Allow-Methods": "GET, POST, DELETE, OPTIONS",
            "Access-Control-Allow-Headers": "Content-Type, mcp-session-id, mcp-protocol-version",
          },
        });
      }

      // Create server and transport per request (stateless)
      const server = createServer(env);
      const transport = new WebStandardStreamableHTTPServerTransport({
        sessionIdGenerator: undefined, // stateless mode
        enableJsonResponse: true,      // simpler JSON responses (no SSE)
      });

      await server.connect(transport);

      const response = await transport.handleRequest(request);

      // Add CORS headers
      const headers = new Headers(response.headers);
      headers.set("Access-Control-Allow-Origin", "*");

      return new Response(response.body, {
        status: response.status,
        statusText: response.statusText,
        headers,
      });
    }

    return new Response("Not found", { status: 404 });
  },
} satisfies ExportedHandler<Env>;
