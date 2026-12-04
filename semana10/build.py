"""Gera os documentos da Semana 10 em HTML, DOCX e PDF.

Uso: python3 build.py
Reutiliza o conversor autocontido do memorando para manter o layout A4.
"""
from pathlib import Path
import importlib.util
import re
import subprocess

HERE = Path(__file__).resolve().parent
MEMORANDO_BUILD = HERE.parent / "memorando" / "build.py"
spec = importlib.util.spec_from_file_location("memorando_build", MEMORANDO_BUILD)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)

# Compacta o texto para respeitar os limites de 10 e 6 páginas sem sacrificar legibilidade.
module.CSS = module.CSS.replace("font-size: 9.6pt", "font-size: 8.8pt").replace("line-height: 1.32", "line-height: 1.23").replace("font-size: 8.4pt", "font-size: 7.8pt").replace("font-size: 8.8pt", "font-size: 8.1pt")


def page_count(path: Path) -> int:
    return len(re.findall(rb"/Type\s*/Page[^s]", path.read_bytes()))


def build(stem: str) -> None:
    src = HERE / f"{stem}.md"
    base = HERE / stem
    blocks = module.parse(src.read_text(encoding="utf-8").replace("R$ ", "R$\u00a0"))
    (base.with_suffix(".html")).write_text(module.to_html(blocks), encoding="utf-8")
    module.to_docx(blocks, str(base.with_suffix(".docx")))
    subprocess.run(["node", str(HERE.parent / "memorando" / "pdf.js"), str(base.with_suffix(".html")), str(base.with_suffix(".pdf"))], check=True)
    cut = next((index for index, block in enumerate(blocks) if block[0] == "pagebreak"), len(blocks))
    body_html = HERE / f"_{stem}-body.html"
    body_pdf = HERE / f"_{stem}-body.pdf"
    body_html.write_text(module.to_html(blocks[:cut]), encoding="utf-8")
    subprocess.run(["node", str(HERE.parent / "memorando" / "pdf.js"), str(body_html), str(body_pdf)], check=True)
    total, body = page_count(base.with_suffix(".pdf")), page_count(body_pdf)
    print(f"{stem}: corpo={body}; anexos={total - body}; total={total}")
    body_html.unlink()
    body_pdf.unlink()


if __name__ == "__main__":
    build("plano-escala-3-anos")
    build("relatorio-tecnico-executivo")
