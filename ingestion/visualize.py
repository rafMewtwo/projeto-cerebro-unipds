"""
visualize.py — Gera coordenadas 3D (UMAP) + clusters (HDBSCAN) + edges (top-k vizinhos)

Pós-processamento para o frontend 3D do Cérebro.
Roda APÓS a ingestão (run.py) ter populado os chunks com embeddings.

Fluxo:
  1. Baixa todos os chunks com embeddings do Supabase
  2. UMAP: reduz embeddings de 1024d → 3d (coordenadas x, y, z do grafo)
  3. HDBSCAN: agrupa chunks por similaridade semântica (cluster_id)
  4. Top-k vizinhos: gera a tabela edges com os 5 vizinhos mais próximos
  5. Salva tudo de volta no Supabase

Uso:
  python ingestion/visualize.py
"""

import os
import json
import numpy as np
from dotenv import load_dotenv
from supabase import create_client

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_KEY")

def get_all_chunks(client):
    """Baixa todos os chunks que têm embedding."""
    print("📥 Baixando chunks do Supabase...")

    all_data = []
    offset = 0
    batch_size = 1000

    while True:
        resp = client.from_("chunks") \
            .select("id, embedding, source_type, modulo") \
            .filter("embedding", "not.is", "null") \
            .range(offset, offset + batch_size - 1) \
            .execute()

        if not resp.data:
            break

        all_data.extend(resp.data)
        offset += batch_size

        if len(resp.data) < batch_size:
            break

    print(f"   → {len(all_data)} chunks com embedding")
    return all_data


def run_umap(embeddings: np.ndarray) -> np.ndarray:
    """Reduz embeddings de 1024d → 3d com UMAP."""
    import umap

    print("🗺️  Rodando UMAP (1024d → 3d)...")
    reducer = umap.UMAP(
        n_components=3,
        n_neighbors=15,
        min_dist=0.1,
        metric="cosine",
        random_state=42,
    )
    coords_3d = reducer.fit_transform(embeddings)

    # Normalizar para range [-50, 50] (bom para visualização 3D)
    for i in range(3):
        col = coords_3d[:, i]
        col_min, col_max = col.min(), col.max()
        coords_3d[:, i] = (col - col_min) / (col_max - col_min) * 100 - 50

    print(f"   → Coordenadas 3D geradas: shape {coords_3d.shape}")
    return coords_3d


def run_hdbscan(embeddings: np.ndarray) -> np.ndarray:
    """Agrupa chunks por similaridade com HDBSCAN."""
    print("🔬 Rodando HDBSCAN (clustering)...")

    try:
        # Tentar sklearn primeiro (mais compatível)
        from sklearn.cluster import HDBSCAN as SklearnHDBSCAN
        clusterer = SklearnHDBSCAN(
            min_cluster_size=5,
            min_samples=3,
            metric="euclidean",
        )
        labels = clusterer.fit_predict(embeddings)
    except ImportError:
        import hdbscan
        clusterer = hdbscan.HDBSCAN(
            min_cluster_size=5,
            min_samples=3,
            metric="euclidean",
            cluster_selection_method="eom",
        )
        labels = clusterer.fit_predict(embeddings)

    n_clusters = len(set(labels)) - (1 if -1 in labels else 0)
    n_noise = (labels == -1).sum()
    print(f"   → {n_clusters} clusters encontrados, {n_noise} chunks sem cluster (ruído)")
    return labels


def compute_edges(ids: list, embeddings: np.ndarray, k: int = 5) -> list:
    """Calcula os k vizinhos mais próximos de cada chunk (cosseno)."""
    print(f"🔗 Calculando edges (top-{k} vizinhos)...")

    # Normalizar embeddings para cosseno via dot product
    norms = np.linalg.norm(embeddings, axis=1, keepdims=True)
    norms[norms == 0] = 1
    normalized = embeddings / norms

    edges = []
    batch_size = 100

    for start in range(0, len(ids), batch_size):
        end = min(start + batch_size, len(ids))
        batch = normalized[start:end]

        # Similaridade de cosseno contra todos
        similarities = batch @ normalized.T  # (batch_size, n_total)

        for i, row_idx in enumerate(range(start, end)):
            sims = similarities[i]
            # Excluir auto-similaridade
            sims[row_idx] = -1
            # Top-k
            top_k_indices = np.argsort(sims)[-k:][::-1]

            for idx in top_k_indices:
                if sims[idx] > 0.3:  # threshold mínimo
                    edges.append({
                        "src_id": ids[row_idx],
                        "dst_id": ids[idx],
                        "weight": float(sims[idx]),
                    })

        if (end) % 200 == 0 or end == len(ids):
            print(f"   → {end}/{len(ids)} chunks processados")

    print(f"   → {len(edges)} edges geradas")
    return edges


def save_coordinates(client, chunks_data, coords_3d, labels):
    """Salva coordenadas 3D e cluster_id no Supabase."""
    print("💾 Salvando coordenadas e clusters no Supabase...")

    batch_size = 50
    for start in range(0, len(chunks_data), batch_size):
        end = min(start + batch_size, len(chunks_data))
        batch = chunks_data[start:end]

        for i, chunk in enumerate(batch):
            idx = start + i
            client.table("chunks").update({
                "x": float(coords_3d[idx, 0]),
                "y": float(coords_3d[idx, 1]),
                "z": float(coords_3d[idx, 2]),
                "cluster_id": int(labels[idx]),
            }).eq("id", chunk["id"]).execute()

        print(f"   → {end}/{len(chunks_data)} chunks atualizados")

    print("   ✅ Coordenadas e clusters salvos!")


def save_edges(client, edges):
    """Salva edges na tabela do Supabase."""
    print("💾 Salvando edges no Supabase...")

    # Limpar edges antigas
    client.table("edges").delete().neq("src_id", "00000000-0000-0000-0000-000000000000").execute()

    batch_size = 100
    for start in range(0, len(edges), batch_size):
        end = min(start + batch_size, len(edges))
        batch = edges[start:end]
        client.table("edges").insert(batch).execute()

        if end % 500 == 0 or end == len(edges):
            print(f"   → {end}/{len(edges)} edges salvas")

    print("   ✅ Edges salvas!")


def main():
    client = create_client(SUPABASE_URL, SUPABASE_KEY)

    # 1. Baixar chunks
    chunks_data = get_all_chunks(client)
    if not chunks_data:
        print("❌ Nenhum chunk com embedding encontrado!")
        return

    ids = [c["id"] for c in chunks_data]

    # Converter embeddings para numpy array
    # O Supabase retorna embeddings como string "[0.1, 0.2, ...]" ou lista
    embeddings_list = []
    for c in chunks_data:
        emb = c["embedding"]
        if isinstance(emb, str):
            emb = json.loads(emb)
        embeddings_list.append(emb)

    embeddings = np.array(embeddings_list, dtype=np.float32)
    print(f"   → Embeddings matrix: {embeddings.shape}")

    # 2. UMAP → coordenadas 3D
    coords_3d = run_umap(embeddings)

    # 3. HDBSCAN → clusters
    labels = run_hdbscan(coords_3d)  # usar coords 3D para clusters visuais melhores

    # 4. Edges → top-5 vizinhos (usando embeddings originais, não UMAP)
    edges = compute_edges(ids, embeddings, k=5)

    # 5. Salvar tudo
    save_coordinates(client, chunks_data, coords_3d, labels)
    save_edges(client, edges)

    # Resumo
    print("\n" + "=" * 50)
    print("✅ Visualização pronta!")
    print(f"   Chunks: {len(chunks_data)}")
    print(f"   Clusters: {len(set(labels)) - (1 if -1 in labels else 0)}")
    print(f"   Edges: {len(edges)}")
    print("=" * 50)


if __name__ == "__main__":
    main()
