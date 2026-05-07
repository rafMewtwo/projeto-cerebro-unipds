"""
Pipeline de ingestão completo com processamento em super-batches.

Modo normal (pipeline completo):
  python ingestion/run.py

Modo resume (continua de onde parou):
  python ingestion/run.py --resume

Como funciona:
  - Carrega TODOS os chunks (só metadados + texto, sem embeddings) → leve
  - Processa em super-batches de SUPER_BATCH_SIZE chunks
  - Para cada super-batch: embed → salva Supabase → limpa RAM → próximo
  - Salva progresso em progress.json após cada super-batch
  - Se travar: rode com --resume para continuar do ponto exato
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).parent.parent
DISCIPLINA = "01-ia-llms"
DISCIPLINA_DIR = ROOT / "content" / "disciplinas" / DISCIPLINA
PROGRESS_FILE = Path(__file__).parent / "progress.json"

SUPER_BATCH_SIZE = 500  # chunks por super-batch (ajuste conforme RAM disponível)
CODIGO_EXTS = {".js", ".ts", ".py", ".md", ".json", ".tsx", ".jsx"}

from chunk import chunk_aula, chunk_codigo, chunk_leitura, chunk_referencia
from embed import embed_chunks
from persist import save_chunks, chunk_count


# ── Loaders ────────────────────────────────────────────────────────────────────

def load_aulas() -> list[dict]:
    files = sorted((DISCIPLINA_DIR / "aulas").glob("*.md"))
    print(f"\n[loader] aulas: {len(files)} arquivos .md")
    chunks = []
    for f in files:
        c = chunk_aula(str(f))
        chunks.extend(c)
        print(f"  {f.name} → {len(c)} chunks")
    return chunks


def load_codigo() -> list[dict]:
    files = [
        f for f in (DISCIPLINA_DIR / "codigo").rglob("*")
        if f.is_file()
        and f.suffix in CODIGO_EXTS
        and "node_modules" not in str(f)
        and ".git" not in str(f)
    ]
    print(f"\n[loader] código: {len(files)} arquivos indexáveis")
    chunks = []
    for f in files:
        chunks.extend(chunk_codigo(str(f), DISCIPLINA))
    print(f"  → {len(chunks)} chunks gerados")
    return chunks


def load_leituras() -> list[dict]:
    files = sorted((DISCIPLINA_DIR / "leituras").glob("*.md"))
    print(f"\n[loader] leituras: {len(files)} arquivos .md")
    chunks = []
    for f in files:
        c = chunk_leitura(str(f), DISCIPLINA)
        chunks.extend(c)
        print(f"  {f.name} → {len(c)} chunks")
    return chunks


def load_referencias() -> list[dict]:
    ref_file = DISCIPLINA_DIR / "referencias" / "referencias.json"
    if not ref_file.exists():
        print("\n[loader] referencias.json não encontrado, pulando.")
        return []
    entries = json.loads(ref_file.read_text(encoding="utf-8"))
    if isinstance(entries, dict):
        flat = []
        for v in entries.values():
            if isinstance(v, list):
                flat.extend(v)
        entries = flat
    print(f"\n[loader] referências: {len(entries)} entradas")
    chunks = [chunk_referencia(e, DISCIPLINA) for e in entries if e.get("titulo") or e.get("title")]
    print(f"  → {len(chunks)} chunks gerados")
    return chunks


# ── Progress ───────────────────────────────────────────────────────────────────

def load_progress() -> int:
    """Retorna índice do próximo chunk a processar (0 = início)."""
    if PROGRESS_FILE.exists():
        return json.loads(PROGRESS_FILE.read_text())["next_index"]
    return 0


def save_progress(next_index: int, total: int):
    PROGRESS_FILE.write_text(json.dumps({
        "next_index": next_index,
        "total": total,
        "pct": round(next_index / total * 100, 1),
    }, indent=2))


def clear_progress():
    if PROGRESS_FILE.exists():
        PROGRESS_FILE.unlink()


# ── Main ───────────────────────────────────────────────────────────────────────

def main():
    resume = "--resume" in sys.argv

    print("=" * 60)
    print("CÉREBRO UNIPDS — Pipeline de Ingestão")
    print(f"  super-batch size : {SUPER_BATCH_SIZE} chunks")
    print(f"  modo             : {'resume' if resume else 'completo'}")
    print("=" * 60)

    # 1. Carregar metadados + texto (sem embeddings) — leve na RAM
    print("\n[run] carregando chunks...")
    all_chunks = []
    all_chunks.extend(load_aulas())
    all_chunks.extend(load_codigo())
    all_chunks.extend(load_leituras())
    all_chunks.extend(load_referencias())

    total = len(all_chunks)
    print(f"\n[run] total de chunks: {total}")

    if not all_chunks:
        print("[run] nenhum chunk encontrado.")
        sys.exit(1)

    # 2. Determinar ponto de início (resume ou zero)
    start = load_progress() if resume else 0
    if resume and start > 0:
        print(f"[run] retomando do chunk {start}/{total} ({round(start/total*100,1)}%)")
    elif resume and start == 0:
        print("[run] nenhum progresso salvo, iniciando do zero.")

    # 3. Processar em super-batches
    inserted_total = 0
    for batch_start in range(start, total, SUPER_BATCH_SIZE):
        batch_end = min(batch_start + SUPER_BATCH_SIZE, total)
        batch = all_chunks[batch_start:batch_end]

        print(f"\n[run] super-batch {batch_start}–{batch_end} / {total} "
              f"({round(batch_end/total*100,1)}%)")

        # Embed
        batch = embed_chunks(batch)

        # Salva no Supabase
        inserted = save_chunks(batch)
        inserted_total += inserted

        # Salva progresso
        save_progress(batch_end, total)
        print(f"[run] progresso salvo ({batch_end}/{total})")

        # Libera memória do batch
        del batch

    # 4. Conclusão
    clear_progress()
    print("\n" + "=" * 60)
    print(f"[run] ✅ Ingestão concluída!")
    print(f"      chunks inseridos : {inserted_total}")
    print(f"      total no banco   : {chunk_count()}")
    print("=" * 60)


if __name__ == "__main__":
    main()
