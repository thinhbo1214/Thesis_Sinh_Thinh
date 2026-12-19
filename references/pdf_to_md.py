"""Chuyển mọi PDF trong references/pdf/ sang markdown trong references/md/.

Với mỗi <ten>.pdf tạo ra:
  - md/<ten>.md      : toàn văn, trước mỗi trang có marker
                       <!-- page pdf=N printed=X -->
                       (pdf = số thứ tự trang trong file, bắt đầu từ 1;
                        printed = số trang in trong sách, nếu PDF có nhãn trang)
  - md/<ten>.toc.md  : mục lục (bookmark) của PDF, kèm cả hai số trang.

Chạy:  python references/pdf_to_md.py                     (bỏ qua file đã chuyển)
       python references/pdf_to_md.py --force             (chuyển lại tất cả)
       python references/pdf_to_md.py --force promethee   (chỉ file có tên chứa chuỗi này)
"""
import sys
from pathlib import Path

import pymupdf
import pymupdf4llm

ROOT = Path(__file__).resolve().parent
PDF_DIR = ROOT / "pdf"
MD_DIR = ROOT / "md"

# PDF không có nhãn trang nhưng số trang in = số trang PDF + offset
# (ví dụ chương trích từ sách). Kiểm tra bằng header/footer của trang.
PRINTED_OFFSET = {
    "promethee.pdf": 162,  # trang PDF 1 = tr. 163 trong sách
}

# PDF có công thức dạng ảnh/lỗi font -> xuất trang thành PNG để xem trực tiếp.
# Lưu trong pdf/pages/ (bị .gitignore bỏ qua, giống PDF gốc).
# Giá trị: (thư mục con, danh sách số trang PDF 1-based)
RENDER_PAGES = {
    "promethee.pdf": ("promethee", range(1, 27)),            # tr. 163-188
    "How causal machine learning can leverage marketing strategies.pdf":
        ("langen-huber", [*range(12, 21), 26, 27, 28]),     # mục 5-6, 7.4
}


def render_pages(pdf: Path, force: bool):
    if pdf.name not in RENDER_PAGES:
        return
    sub, pages = RENDER_PAGES[pdf.name]
    out_dir = PDF_DIR / "pages" / sub
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = pymupdf.open(pdf)
    for p in pages:
        out = out_dir / f"{sub}_tr{label(doc, p - 1) or p}.png"
        if force or not out.exists():
            doc[p - 1].get_pixmap(dpi=130).save(out)
    print(f"ảnh trang: {out_dir.relative_to(ROOT)} ({len(list(pages))} trang)")


def label(doc, pno):
    """Nhãn trang in (printed page) của trang pno (0-based); rỗng nếu không có."""
    off = PRINTED_OFFSET.get(Path(doc.name).name)
    if off is not None:
        return str(pno + 1 + off)
    try:
        return doc[pno].get_label() or ""
    except Exception:
        return ""


def write_toc(doc, pdf_name, out):
    lines = [f"# Mục lục (bookmark): {pdf_name}\n",
             "Cột `pdf` = số trang trong file PDF; `printed` = số trang in trong sách.\n"]
    toc = doc.get_toc()
    if not toc:
        lines.append("\n_(PDF không có bookmark)_\n")
    for lvl, title, page in toc:
        pr = label(doc, page - 1) if page >= 1 else ""
        indent = "  " * (lvl - 1)
        lines.append(f"{indent}- {title.strip()} — pdf={page}, printed={pr or '-'}")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def convert(pdf: Path, force: bool):
    md_out = MD_DIR / (pdf.stem + ".md")
    toc_out = MD_DIR / (pdf.stem + ".toc.md")
    if md_out.exists() and not force:
        print(f"skip (đã có): {md_out.name}")
        return
    doc = pymupdf.open(pdf)
    write_toc(doc, pdf.name, toc_out)
    chunks = pymupdf4llm.to_markdown(doc, page_chunks=True, show_progress=False)
    parts = [f"# {pdf.name}\n\n_Chuyển tự động bằng pymupdf4llm từ references/pdf/{pdf.name}, "
             f"{doc.page_count} trang._\n"]
    for i, ch in enumerate(chunks):
        pno = ch.get("metadata", {}).get("page", i + 1)  # 1-based
        if isinstance(pno, int) and pno >= 1:
            pr = label(doc, pno - 1)
        else:
            pno, pr = i + 1, label(doc, i)
        parts.append(f"\n<!-- page pdf={pno} printed={pr or '-'} -->\n")
        parts.append(ch["text"])
    md_out.write_text("\n".join(parts), encoding="utf-8")
    print(f"ok: {pdf.name} -> {md_out.name} ({doc.page_count} trang)")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")  # console Windows mặc định cp1252
    force = "--force" in sys.argv
    filters = [a for a in sys.argv[1:] if not a.startswith("--")]
    MD_DIR.mkdir(exist_ok=True)
    for pdf in sorted(PDF_DIR.glob("*.pdf")):
        if filters and not any(f.lower() in pdf.name.lower() for f in filters):
            continue
        convert(pdf, force)
        render_pages(pdf, force)
