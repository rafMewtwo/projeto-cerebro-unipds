"""
Sanity check — faz uma query semântica e imprime top-5 chunks.
Uso: python ingestion/sanity_check.py "o que são embeddings?"
"""
import sys
import os
from dotenv import load_dotenv
from supabase import create_client
from embed import get_model

load_dotenv()

def search(query: str, k: int = 5):
    model = get_model()
    vec = model.encode([query], normalize_embeddings=True)[0].tolist()

    client = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])

    res = client.rpc("match_chunks", {
        "query_embedding": vec,
        "match_count": k,
    }).execute()

    if not res.data:
        print("Nenhum resultado encontrado.")
        return

    print(f"\nTop-{k} chunks para: \"{query}\"\n" + "=" * 60)
    for i, row in enumerate(res.data, 1):
        print(f"\n[{i}] {row.get('source_type','?').upper()} | "
              f"módulo {row.get('modulo','?')} | "
              f"similaridade: {row.get('similarity', 0):.3f}")
        print(f"     {' > '.join(row.get('heading_path') or [])}")
        if row.get("source_url"):
            print(f"     {row['source_url']}")
        print(f"     {row['content'][:300]}...")

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "o que são embeddings?"
    search(query)
