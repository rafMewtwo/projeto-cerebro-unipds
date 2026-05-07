-- ============================================================
-- CÉREBRO UNIPDS — Schema completo do Supabase
-- Execute no SQL Editor do Supabase na ordem abaixo.
-- ============================================================


-- ------------------------------------------------------------
-- 1. Extensão pgvector (precisa rodar antes de tudo)
-- ------------------------------------------------------------
create extension if not exists vector;


-- ------------------------------------------------------------
-- 2. Tabela principal de chunks
-- ------------------------------------------------------------
create table chunks (
  id             uuid        primary key default gen_random_uuid(),
  disciplina_id  text        not null,
  modulo         int,
  aula           int,
  source_type    text        not null,  -- 'aula' | 'codigo' | 'leitura' | 'referencia'
  source_file    text,
  source_url     text,
  start_seconds  int,                   -- segundos no vídeo (só aulas)
  heading_path   text[],
  content        text        not null,
  embedding      vector(1024),          -- bge-m3 = 1024 dimensões
  access_level   text        default 'protected',  -- 'public' | 'protected'
  token_count    int,
  x              float,                 -- coordenadas UMAP 3D para o grafo
  y              float,
  z              float,
  cluster_id     int,
  created_at     timestamptz default now()
);

-- Índice vetorial HNSW para busca semântica por cosseno
create index on chunks using hnsw (embedding vector_cosine_ops);


-- ------------------------------------------------------------
-- 3. Tabela de arestas do grafo (vizinhos semânticos)
-- ------------------------------------------------------------
create table edges (
  src_id   uuid references chunks(id),
  dst_id   uuid references chunks(id),
  weight   float,
  primary key (src_id, dst_id)
);


-- ------------------------------------------------------------
-- 4. Log de queries para analytics
-- ------------------------------------------------------------
create table queries_log (
  id          uuid        primary key default gen_random_uuid(),
  query       text,
  query_hash  text,
  user_id     text,
  chunk_ids   uuid[],
  ts          timestamptz default now()
);


-- ------------------------------------------------------------
-- 5. Função RPC de busca semântica (usada pelo sanity_check e MCP)
-- ------------------------------------------------------------
create or replace function match_chunks(
  query_embedding vector(1024),
  match_count     int default 5
)
returns table (
  id            uuid,
  content       text,
  source_type   text,
  modulo        int,
  aula          int,
  heading_path  text[],
  source_url    text,
  similarity    float
)
language sql stable
as $$
  select
    id,
    content,
    source_type,
    modulo,
    aula,
    heading_path,
    source_url,
    1 - (embedding <=> query_embedding) as similarity
  from chunks
  order by embedding <=> query_embedding
  limit match_count;
$$;
