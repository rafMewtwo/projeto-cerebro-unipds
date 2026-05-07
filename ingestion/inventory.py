"""Inventário rápido do conteúdo capturado."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DISC = ROOT / "content" / "disciplinas" / "01-ia-llms"


def main():
    print("=" * 60)
    print("INVENTÁRIO — Disciplina 01 IA & LLMs")
    print("=" * 60)

    # meta
    meta = json.loads((DISC / "meta.json").read_text(encoding="utf-8"))
    print(f'\nTítulo: {meta["titulo"]}')
    print(f'Professor: {meta["professor"]}')
    print(f'Total de aulas (esperado): {meta["totals"]["aulas"]}')

    # aulas
    aulas_md = sorted((DISC / "aulas").glob("*.md"))
    aulas_vtt = sorted((DISC / "aulas").glob("*.vtt"))
    aulas_meta = sorted((DISC / "aulas").glob("*.meta.json"))
    total_md_bytes = sum(p.stat().st_size for p in aulas_md)
    print(f"\n[aulas]")
    print(f"  vtt: {len(aulas_vtt)}")
    print(f"  meta.json: {len(aulas_meta)}")
    print(f"  md: {len(aulas_md)} ({total_md_bytes / 1024:.1f} KB total)")

    # codigo
    codigo_dir = DISC / "codigo"
    code_files = [p for p in codigo_dir.rglob("*") if p.is_file()]
    indexable = [p for p in code_files if p.suffix in (".js", ".ts", ".tsx", ".py", ".md")]
    code_md = [p for p in indexable if p.suffix == ".md"]
    print(f"\n[codigo]")
    print(f"  total arquivos: {len(code_files)}")
    print(f"  indexáveis (.js/.ts/.py/.md): {len(indexable)}")
    print(f"    .md (READMEs/docs): {len(code_md)}")

    # leituras
    leituras = list((DISC / "leituras").glob("*.md"))
    leituras_pdf = list((DISC / "leituras").glob("*.pdf"))
    print(f"\n[leituras]")
    for p in sorted(leituras):
        size = p.stat().st_size
        print(f"  {p.name}: {size / 1024:.1f} KB")
    print(f"  pdfs: {len(leituras_pdf)}")

    # referencias
    refs_data = json.loads((DISC / "referencias" / "referencias.json").read_text(encoding="utf-8"))
    refs = refs_data["referencias"]
    oficiais = [r for r in refs if r.get("indicacao_oficial")]
    cats = {}
    for r in refs:
        cats[r["categoria"]] = cats.get(r["categoria"], 0) + 1
    print(f"\n[referencias]")
    print(f"  total: {len(refs)}")
    print(f"  indicações oficiais: {len(oficiais)}")
    print(f"  por categoria:")
    for c, n in sorted(cats.items(), key=lambda x: -x[1]):
        print(f"    {c}: {n}")

    # totais
    print(f"\n[totais para ingestão]")
    units = len(aulas_md) + len(indexable) + len(leituras) + len(refs)
    print(f"  unidades indexáveis estimadas: {units}")
    print(f"    aulas (md):        {len(aulas_md)}")
    print(f"    código (js/ts/py): {len(indexable) - len(code_md)}")
    print(f"    código (md):       {len(code_md)}")
    print(f"    leituras (md):     {len(leituras)}")
    print(f"    referências:       {len(refs)}")


if __name__ == "__main__":
    main()
