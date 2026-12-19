"""Chuyển các PDF ghi chú trong notes/raw/ sang markdown trong notes/raw/md/.

Trước mỗi trang có marker <!-- page N -->. Chạy: python notes/raw/pdf_to_md.py
"""
from pathlib import Path

import pymupdf
import pymupdf4llm

RAW = Path(__file__).resolve().parent
OUT = RAW / "md"
OUT.mkdir(exist_ok=True)
for pdf in sorted(RAW.glob("*.pdf")):
    doc = pymupdf.open(pdf)
    chunks = pymupdf4llm.to_markdown(doc, page_chunks=True, show_progress=False)
    parts = [f"# {pdf.name}\n\n_Chuyển tự động bằng pymupdf4llm từ notes/raw/{pdf.name}, {doc.page_count} trang._\n"]
    for i, ch in enumerate(chunks):
        parts.append(f"\n<!-- page {i + 1} -->\n")
        parts.append(ch["text"])
    (OUT / (pdf.stem + ".md")).write_text("\n".join(parts), encoding="utf-8")
    print(f"ok: {pdf.name} ({doc.page_count} trang)")
