"""
Chunker — divide texto em pedaços de ~600 tokens com overlap de ~100.
Preserva metadados do frontmatter e timestamps das aulas.
"""
import re
import tiktoken

ENCODER = tiktoken.get_encoding("cl100k_base")
CHUNK_TOKENS = 600
OVERLAP_TOKENS = 100


def count_tokens(text: str) -> int:
    return len(ENCODER.encode(text))


def split_into_chunks(text: str, chunk_size: int = CHUNK_TOKENS, overlap: int = OVERLAP_TOKENS) -> list[str]:
    """Divide texto em chunks por tokens com overlap."""
    tokens = ENCODER.encode(text)
    chunks = []
    start = 0
    while start < len(tokens):
        end = start + chunk_size
        chunk_tokens = tokens[start:end]
        chunk_text = ENCODER.decode(chunk_tokens)
        chunks.append(chunk_text.strip())
        if end >= len(tokens):
            break
        start += chunk_size - overlap
    return [c for c in chunks if c.strip()]


def parse_frontmatter(content: str) -> tuple[dict, str]:
    """Extrai frontmatter YAML e retorna (meta, body)."""
    if not content.startswith("---"):
        return {}, content
    parts = content.split("---", 2)
    if len(parts) < 3:
        return {}, content
    meta = {}
    for line in parts[1].strip().splitlines():
        if ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = val.strip().strip('"')
    return meta, parts[2].strip()


def extract_timestamp(line: str) -> int | None:
    """Extrai segundos de um timestamp [HH:MM:SS]."""
    m = re.match(r"\[(\d{2}):(\d{2}):(\d{2})\]", line.strip())
    if m:
        h, mn, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
        return h * 3600 + mn * 60 + s
    return None


def chunk_aula(filepath: str) -> list[dict]:
    """Processa um .md de aula com timestamps."""
    content = open(filepath, encoding="utf-8").read()
    meta, body = parse_frontmatter(content)

    disciplina = meta.get("disciplina", "unknown")
    modulo = int(meta.get("modulo", 0))
    aula = int(meta.get("aula", 0))
    titulo = meta.get("title", "")
    embed_url = meta.get("embed_url", "")

    # Agrupa parágrafos por bloco de timestamp
    blocks = []
    current_ts = 0
    current_lines = []

    for line in body.splitlines():
        ts = extract_timestamp(line)
        if ts is not None:
            if current_lines:
                blocks.append((current_ts, " ".join(current_lines).strip()))
            current_ts = ts
            current_lines = []
        elif line.strip():
            current_lines.append(line.strip())

    if current_lines:
        blocks.append((current_ts, " ".join(current_lines).strip()))

    # Junta blocos em chunks de ~600 tokens
    chunks = []
    buffer_text = ""
    buffer_ts = 0

    for ts, text in blocks:
        candidate = (buffer_text + " " + text).strip()
        if count_tokens(candidate) > CHUNK_TOKENS and buffer_text:
            lms_url = f"{embed_url}?t={buffer_ts}" if embed_url else None
            chunks.append({
                "disciplina_id": disciplina,
                "modulo": modulo,
                "aula": aula,
                "source_type": "aula",
                "source_file": filepath,
                "source_url": lms_url,
                "start_seconds": buffer_ts,
                "heading_path": [titulo],
                "content": buffer_text,
                "access_level": meta.get("access_level", "protected"),
                "token_count": count_tokens(buffer_text),
            })
            buffer_text = text
            buffer_ts = ts
        else:
            buffer_text = candidate
            if not buffer_ts:
                buffer_ts = ts

    if buffer_text:
        lms_url = f"{embed_url}?t={buffer_ts}" if embed_url else None
        chunks.append({
            "disciplina_id": disciplina,
            "modulo": modulo,
            "aula": aula,
            "source_type": "aula",
            "source_file": filepath,
            "source_url": lms_url,
            "start_seconds": buffer_ts,
            "heading_path": [titulo],
            "content": buffer_text,
            "access_level": meta.get("access_level", "protected"),
            "token_count": count_tokens(buffer_text),
        })

    return chunks


# Arquivos que não têm valor semântico para RAG
SKIP_FILES = {"package-lock.json", "yarn.lock", "pnpm-lock.yaml"}
SKIP_DIRS = {"dist", "build", ".next", "__pycache__", "vendor"}


def chunk_codigo(filepath: str, disciplina_id: str = "01-ia-llms") -> list[dict]:
    """Processa um arquivo de código — 1 chunk por arquivo (ou divide se grande)."""
    parts = filepath.replace("\\", "/").split("/")

    # Pular arquivos sem valor semântico
    if parts[-1] in SKIP_FILES:
        return []
    if any(d in SKIP_DIRS for d in parts):
        return []

    try:
        content = open(filepath, encoding="utf-8", errors="ignore").read().strip()
    except Exception:
        return []

    if not content:
        return []

    # Constrói URL do GitHub baseada no path relativo
    rel = filepath.replace("\\", "/")
    idx = rel.find("content/")
    github_url = None
    if idx != -1:
        github_url = "https://github.com/ericowend/unipds-engenharia-de-ia-aplicada/blob/main/" + rel[idx + len("content/disciplinas/01-ia-llms/codigo/"):]

    base_meta = {
        "disciplina_id": disciplina_id,
        "modulo": None,
        "aula": None,
        "source_type": "codigo",
        "source_file": filepath,
        "source_url": github_url,
        "start_seconds": None,
        "heading_path": [filepath.split("\\")[-1]],
        "access_level": "public",
    }

    if count_tokens(content) <= CHUNK_TOKENS:
        return [{**base_meta, "content": content, "token_count": count_tokens(content)}]

    # Arquivo grande: divide em chunks
    sub_chunks = split_into_chunks(content)
    return [
        {**base_meta, "content": c, "token_count": count_tokens(c), "heading_path": [filepath.split("\\")[-1], f"parte {i+1}"]}
        for i, c in enumerate(sub_chunks)
    ]


def chunk_leitura(filepath: str, disciplina_id: str = "01-ia-llms") -> list[dict]:
    """Processa um .md de leitura/referência."""
    content = open(filepath, encoding="utf-8").read()
    meta, body = parse_frontmatter(content)

    sub_chunks = split_into_chunks(body)
    return [
        {
            "disciplina_id": disciplina_id,
            "modulo": None,
            "aula": None,
            "source_type": "leitura",
            "source_file": filepath,
            "source_url": None,
            "start_seconds": None,
            "heading_path": [filepath.split("\\")[-1], f"parte {i+1}"],
            "content": c,
            "access_level": "protected",
            "token_count": count_tokens(c),
        }
        for i, c in enumerate(sub_chunks)
    ]


def chunk_referencia(entry: dict, disciplina_id: str = "01-ia-llms") -> dict:
    """Converte 1 entrada do referencias.json em 1 chunk pequeno."""
    title = entry.get("titulo") or entry.get("title") or ""
    url = entry.get("url") or entry.get("link") or ""
    descricao = entry.get("descricao") or entry.get("description") or ""
    categoria = entry.get("categoria") or entry.get("category") or ""
    modulo = entry.get("modulo")

    content = f"{title}\n{descricao}\nURL: {url}".strip()

    return {
        "disciplina_id": disciplina_id,
        "modulo": int(modulo) if modulo else None,
        "aula": None,
        "source_type": "referencia",
        "source_file": "referencias.json",
        "source_url": url,
        "start_seconds": None,
        "heading_path": [categoria, title] if categoria else [title],
        "content": content,
        "access_level": "public",
        "token_count": count_tokens(content),
    }
