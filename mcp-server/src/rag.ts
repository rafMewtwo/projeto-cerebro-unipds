/**
 * RAG — busca semântica no Supabase via pgvector.
 *
 * Fluxo:
 *   1. Query do usuário → HuggingFace Inference API gera embedding (bge-m3, 1024d)
 *   2. Embedding → Supabase RPC match_chunks → top-k chunks por similaridade de cosseno
 *
 * Fallback: se HuggingFace falhar, usa full-text search do Postgres.
 */
import { createClient, type SupabaseClient } from "@supabase/supabase-js";

export interface ChunkResult {
  id: string;
  content: string;
  source_type: string;
  modulo: number | null;
  aula: number | null;
  heading_path: string[] | null;
  source_url: string | null;
  similarity: number;
}

export interface ModuloInfo {
  modulo: number;
  total_aulas: number;
  titulos: string[];
}

export interface Env {
  SUPABASE_URL: string;
  SUPABASE_SERVICE_KEY: string;
  HF_API_TOKEN: string;
}

let _client: SupabaseClient | null = null;

function getClient(env: Env): SupabaseClient {
  if (!_client) {
    _client = createClient(env.SUPABASE_URL, env.SUPABASE_SERVICE_KEY);
  }
  return _client;
}

// ── Embedding via HuggingFace Inference API ──────────────────────────────────

async function getQueryEmbedding(
  query: string,
  hfToken: string
): Promise<number[]> {
  const res = await fetch(
    "https://router.huggingface.co/hf-inference/models/BAAI/bge-m3/pipeline/feature-extraction",
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${hfToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({
        inputs: query,
      }),
    }
  );

  if (!res.ok) {
    const err = await res.text();
    throw new Error(`HuggingFace API error (${res.status}): ${err}`);
  }

  const embedding = (await res.json()) as number[];
  return embedding;
}

// ── Busca vetorial (primária) ────────────────────────────────────────────────

async function vectorSearch(
  query: string,
  env: Env,
  k: number
): Promise<ChunkResult[]> {
  const embedding = await getQueryEmbedding(query, env.HF_API_TOKEN);
  const client = getClient(env);

  const { data, error } = await client.rpc("match_chunks", {
    query_embedding: embedding,
    match_count: k,
  });

  if (error) throw new Error(`Vector search falhou: ${error.message}`);
  return (data as ChunkResult[]) || [];
}

// ── Busca full-text (fallback) ───────────────────────────────────────────────

async function ftsSearch(
  query: string,
  env: Env,
  k: number
): Promise<ChunkResult[]> {
  const client = getClient(env);

  const { data, error } = await client.rpc("search_content_fts", {
    search_query: query,
    match_count: k,
  });

  if (error) throw new Error(`FTS search falhou: ${error.message}`);
  return (data as ChunkResult[]) || [];
}

// ── API pública ──────────────────────────────────────────────────────────────

export async function searchContent(
  query: string,
  env: Env,
  options: { modulo?: number; k?: number; source_type?: string } = {}
): Promise<ChunkResult[]> {
  const k = options.k ?? 5;

  let results: ChunkResult[];

  try {
    // Tenta busca vetorial primeiro (melhor qualidade)
    results = await vectorSearch(query, env, k + 5);
  } catch (e) {
    console.warn("Vector search failed, falling back to FTS:", e);
    results = await ftsSearch(query, env, k + 5);
  }

  // Filtrar por módulo se especificado
  if (options.modulo != null) {
    results = results.filter((r) => r.modulo === options.modulo);
  }

  // Filtrar por source_type se especificado
  if (options.source_type) {
    results = results.filter((r) => r.source_type === options.source_type);
  }

  const finalResults = results.slice(0, k);

  // Log da query para visualização em tempo real no frontend
  try {
    const client = getClient(env);
    await client.from("queries_log").insert({
      query,
      user_id: `Claude`,
      chunk_ids: finalResults.map((r) => r.id),
    });
  } catch (e) {
    console.warn("Failed to log query:", e);
  }

  return finalResults;
}

export async function getModulos(env: Env): Promise<ModuloInfo[]> {
  const client = getClient(env);

  const { data, error } = await client
    .from("chunks")
    .select("modulo, heading_path")
    .eq("source_type", "aula")
    .not("modulo", "is", null)
    .order("modulo");

  if (error) throw new Error(error.message);

  const map = new Map<number, Set<string>>();
  for (const row of data || []) {
    if (row.modulo == null) continue;
    if (!map.has(row.modulo)) map.set(row.modulo, new Set());
    const title = row.heading_path?.[0] || "";
    if (title) map.get(row.modulo)!.add(title);
  }

  return Array.from(map.entries()).map(([modulo, titulos]) => ({
    modulo,
    total_aulas: titulos.size,
    titulos: Array.from(titulos),
  }));
}

export async function getChunk(
  id: string,
  env: Env
): Promise<ChunkResult | null> {
  const client = getClient(env);

  const { data, error } = await client
    .from("chunks")
    .select("id, content, source_type, modulo, aula, heading_path, source_url")
    .eq("id", id)
    .single();

  if (error || !data) return null;
  return { ...data, similarity: 1.0 } as ChunkResult;
}
