"""
Persist — grava chunks no Supabase em batches.
"""
import os
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

_client = None


def get_client() -> Client:
    global _client
    if _client is None:
        url = os.environ["SUPABASE_URL"]
        key = os.environ["SUPABASE_SERVICE_KEY"]
        _client = create_client(url, key)
    return _client


def save_chunks(chunks: list[dict], batch_size: int = 50) -> int:
    """Grava chunks no Supabase. Retorna total inserido."""
    client = get_client()
    total = 0

    for i in range(0, len(chunks), batch_size):
        batch = chunks[i:i + batch_size]
        rows = []
        for c in batch:
            row = {k: v for k, v in c.items() if v is not None}
            # heading_path precisa ser lista
            if "heading_path" in row and isinstance(row["heading_path"], list):
                row["heading_path"] = row["heading_path"]
            rows.append(row)

        try:
            res = client.table("chunks").insert(rows).execute()
            total += len(res.data)
            print(f"[persist] inseridos {total}/{len(chunks)} chunks...")
        except Exception as e:
            print(f"[persist] erro no batch {i//batch_size + 1}: {e}")

    return total


def chunk_count() -> int:
    """Retorna total de chunks no banco."""
    client = get_client()
    res = client.table("chunks").select("id", count="exact").execute()
    return res.count or 0
