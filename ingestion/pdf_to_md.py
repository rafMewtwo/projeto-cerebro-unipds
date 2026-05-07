"""
Extrai texto de PDFs em .md com frontmatter mínimo.

Uso:
  python pdf_to_md.py <arquivo.pdf>
  python pdf_to_md.py --dir <pasta>
"""
import argparse
import re
import sys
from pathlib import Path
from datetime import date

import pypdf


def clean_text(text: str) -> str:
    # Remove hifenização entre linhas (ex: "comuni-\ncação" -> "comunicação")
    text = re.sub(r"-\n([a-zà-ÿ])", r"\1", text)
    # Junta linhas que não terminam em pontuação
    lines = text.split("\n")
    out = []
    buf = []
    for line in lines:
        stripped = line.strip()
        if not stripped:
            if buf:
                out.append(" ".join(buf))
                buf = []
            out.append("")
            continue
        buf.append(stripped)
        if stripped.endswith((".", "!", "?", ":", ";")):
            out.append(" ".join(buf))
            buf = []
    if buf:
        out.append(" ".join(buf))
    # Colapsa múltiplas linhas em branco
    result = "\n".join(out)
    result = re.sub(r"\n{3,}", "\n\n", result)
    return result.strip()


def extract_pdf(pdf_path: Path) -> dict:
    reader = pypdf.PdfReader(str(pdf_path))
    pages = []
    for i, page in enumerate(reader.pages):
        try:
            txt = page.extract_text() or ""
        except Exception as e:
            txt = f"[erro extraindo página {i + 1}: {e}]"
        pages.append(txt)
    meta = reader.metadata or {}
    return {
        "title": (meta.get("/Title") or "").strip() or pdf_path.stem,
        "author": (meta.get("/Author") or "").strip(),
        "subject": (meta.get("/Subject") or "").strip(),
        "page_count": len(pages),
        "pages": pages,
    }


def to_markdown(info: dict, src_filename: str, source_url: str = "") -> str:
    lines = ["---"]
    lines.append(f'title: "{info["title"]}"')
    if info.get("author"):
        lines.append(f'author: "{info["author"]}"')
    if info.get("subject"):
        lines.append(f'subject: "{info["subject"]}"')
    lines.append(f"source_type: leitura")
    lines.append(f'source_file: "{src_filename}"')
    if source_url:
        lines.append(f'source_url: "{source_url}"')
    lines.append(f"page_count: {info['page_count']}")
    lines.append(f"access_level: protected")
    lines.append(f'extracted_at: "{date.today().isoformat()}"')
    lines.append("---")
    lines.append("")
    lines.append(f"# {info['title']}")
    lines.append("")
    for i, raw in enumerate(info["pages"], 1):
        if not raw.strip():
            continue
        lines.append(f"<!-- page {i} -->")
        lines.append("")
        lines.append(clean_text(raw))
        lines.append("")
    return "\n".join(lines)


def convert_one(pdf_path: Path) -> Path:
    info = extract_pdf(pdf_path)
    md = to_markdown(info, pdf_path.name)
    out = pdf_path.with_suffix(".md")
    out.write_text(md, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--dir", action="store_true")
    args = ap.parse_args()
    p = Path(args.path)
    targets = sorted(p.glob("*.pdf")) if args.dir else [p]
    for t in targets:
        try:
            out = convert_one(t)
            info = extract_pdf(t)
            print(f'[ok]   {out.name} pages={info["page_count"]} title="{info["title"]}"')
        except Exception as e:
            print(f"[fail] {t.name}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
