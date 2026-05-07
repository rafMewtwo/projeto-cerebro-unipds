"""
Converte .vtt do Mediastream em .md com frontmatter + prosa, lendo metadata
do .meta.json gerado pelo scraper.

Uso:
  python vtt_to_md.py <arquivo.vtt>            # usa <arquivo>.meta.json ao lado
  python vtt_to_md.py --dir <pasta>            # converte todos .vtt da pasta
"""
import argparse
import json
import re
import sys
from pathlib import Path


TS_RE = re.compile(r"(\d{2}):(\d{2}):(\d{2})\.\d{3}\s*-->\s*(\d{2}):(\d{2}):(\d{2})\.\d{3}")


def parse_vtt(text: str):
    cues = []
    blocks = re.split(r"\n\s*\n", text.strip())
    for block in blocks:
        lines = block.strip().splitlines()
        if not lines or lines[0].strip() == "WEBVTT":
            continue
        ts_idx = next((i for i, l in enumerate(lines) if "-->" in l), None)
        if ts_idx is None:
            continue
        m = TS_RE.search(lines[ts_idx])
        if not m:
            continue
        h, mn, s = int(m.group(1)), int(m.group(2)), int(m.group(3))
        start = h * 3600 + mn * 60 + s
        text_part = " ".join(l.strip() for l in lines[ts_idx + 1 :]).strip()
        if text_part:
            cues.append((start, text_part))
    return cues


def fmt_ts(seconds: int) -> str:
    return f"{seconds // 3600:02d}:{(seconds % 3600) // 60:02d}:{seconds % 60:02d}"


def to_markdown(cues, meta: dict, *, ts_every_seconds: int = 30) -> str:
    lines = ["---"]
    keys_order = [
        "title", "disciplina", "modulo", "aula", "professor",
        "source_type", "source", "source_url", "vtt_url",
        "player_title", "captured_at",
    ]
    out = {
        "title": meta.get("titulo"),
        "disciplina": meta.get("disciplina"),
        "modulo": meta.get("modulo"),
        "aula": meta.get("aula"),
        "professor": meta.get("professor"),
        "source_type": "aula",
        "source": meta.get("source", "external"),
        "source_url": meta.get("sourceUrl"),
        "vtt_url": meta.get("vttUrl"),
        "player_title": meta.get("playerTitle"),
        "captured_at": meta.get("capturedAt"),
    }
    for k in keys_order:
        v = out.get(k)
        if v is None:
            continue
        if isinstance(v, str):
            lines.append(f'{k}: "{v}"')
        else:
            lines.append(f"{k}: {v}")
    lines += ["---", "", f"# {out['title']}", ""]

    last_ts = -ts_every_seconds
    paragraph = []
    for start, text in cues:
        if start - last_ts >= ts_every_seconds:
            if paragraph:
                lines.append(" ".join(paragraph))
                lines.append("")
                paragraph = []
            lines.append(f"[{fmt_ts(start)}]")
            last_ts = start
        paragraph.append(text)
    if paragraph:
        lines.append(" ".join(paragraph))
        lines.append("")
    return "\n".join(lines)


def convert_one(vtt_path: Path) -> Path:
    meta_path = vtt_path.with_suffix(".meta.json")
    if not meta_path.exists():
        raise FileNotFoundError(f"meta não encontrado: {meta_path}")
    meta = json.loads(meta_path.read_text(encoding="utf-8"))
    cues = parse_vtt(vtt_path.read_text(encoding="utf-8"))
    md = to_markdown(cues, meta)
    out = vtt_path.with_suffix(".md")
    out.write_text(md, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path", nargs="?", help="arquivo .vtt ou (com --dir) pasta")
    ap.add_argument("--dir", action="store_true", help="trata path como pasta e converte todos .vtt")
    args = ap.parse_args()

    if not args.path:
        ap.error("informe um arquivo .vtt ou pasta com --dir")
    p = Path(args.path)
    targets = sorted(p.glob("*.vtt")) if args.dir else [p]

    for t in targets:
        try:
            out = convert_one(t)
            print(f"[ok]   {out.name} ({t.stat().st_size} bytes)")
        except Exception as e:
            print(f"[fail] {t.name}: {e}", file=sys.stderr)


if __name__ == "__main__":
    main()
