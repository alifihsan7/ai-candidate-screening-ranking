"""
Membaca teks CV dari PDF, DOCX, atau teks biasa.

- PDF dibaca dengan Docling: model layout memisahkan kolom dan bagian CV, lalu
  menghasilkan Markdown dengan judul bagian (`## EXPERIENCE`). Ini penting
  untuk CV berlayout desain (Canva, dua kolom).
- Bila halaman PDF hampir tanpa teks tetapi berisi gambar (CV hasil scan atau
  ekspor gambar), Docling menjalankan OCR lewat Tesseract (bahasa Inggris dan
  Indonesia). Semua proses berjalan di server; CV tidak dikirim ke mana pun.
- Bila Docling tidak tersedia, dimatikan (`CV_READER=basic`), atau gagal,
  PDF dibaca dengan PyMuPDF dan, untuk halaman gambar, Tesseract langsung.

Catatan aturan: Rule Screening Bagian 1 poin 2 menyebut CV hasil scan/gambar
diisi manual. Pemilik produk memutuskan memakai OCR agar formulir tetap terisi
otomatis; kandidat tetap meninjau semua isian sebelum mengirim.
"""

from __future__ import annotations

import html
import io
import logging
import os
import threading
from dataclasses import dataclass
from typing import Any, Dict, Optional

import docx
import pymupdf

logger = logging.getLogger(__name__)

OCR_LANGUAGES = ["eng", "ind"]
# Halaman dengan karakter alfanumerik di bawah batas ini dianggap gambar
MIN_PAGE_TEXT_CHARS = 30


@dataclass(frozen=True)
class ReadResult:
    text: str
    method: str  # docling | docling_ocr | pymupdf | pymupdf_ocr | docx | plain
    used_ocr: bool


def _alnum(text: str) -> int:
    return sum(ch.isalnum() for ch in text)


def docling_enabled() -> bool:
    return os.environ.get("CV_READER", "").strip().lower() != "basic"


_converters: Dict[bool, Any] = {}
_converter_lock = threading.Lock()


def _docling_converter(ocr: bool) -> Any:
    """Konverter Docling dibuat sekali per mode dan dipakai ulang (memuat model makan ~20 detik)."""
    with _converter_lock:
        if ocr not in _converters:
            from docling.datamodel.base_models import InputFormat
            from docling.datamodel.pipeline_options import PdfPipelineOptions, TesseractCliOcrOptions
            from docling.document_converter import DocumentConverter, PdfFormatOption

            options = PdfPipelineOptions(
                do_ocr=ocr,
                do_table_structure=False,
                ocr_options=TesseractCliOcrOptions(lang=OCR_LANGUAGES, force_full_page_ocr=True),
            )
            _converters[ocr] = DocumentConverter(
                format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)}
            )
        return _converters[ocr]


def preload_docling() -> None:
    """Memuat model Docling di latar saat layanan mulai, agar pelamar pertama tidak menunggu."""
    if not docling_enabled():
        return

    def _load() -> None:
        try:
            for ocr in (False, True):
                _docling_converter(ocr).initialize_pipeline(_pdf_format())
            logger.info("Model Docling siap.")
        except Exception:  # noqa: BLE001 - pembacaan tetap bisa lewat PyMuPDF
            logger.exception("Gagal memuat Docling; CV akan dibaca dengan PyMuPDF.")

    threading.Thread(target=_load, name="docling-preload", daemon=True).start()


def _pdf_format() -> Any:
    from docling.datamodel.base_models import InputFormat

    return InputFormat.PDF


def _read_pdf_docling(content: bytes, filename: str, ocr: bool) -> str:
    from docling.datamodel.base_models import DocumentStream

    stream = DocumentStream(name=filename or "cv.pdf", stream=io.BytesIO(content))
    result = _docling_converter(ocr).convert(stream)
    # Markdown Docling meng-escape karakter HTML ("&" menjadi "&amp;"); kembalikan ke teks asli
    # supaya nama seperti "LMFE UNPAD & OJK RI" cocok dengan isian yang disalin model.
    return html.unescape(result.document.export_to_markdown())


def _read_pdf_pymupdf(content: bytes, ocr: bool) -> str:
    pages = []
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        for page in doc:
            text = page.get_text(sort=True)
            if ocr and _alnum(text) < MIN_PAGE_TEXT_CHARS and page.get_images():
                try:
                    textpage = page.get_textpage_ocr(language="+".join(OCR_LANGUAGES), dpi=300, full=True)
                    text = page.get_text(textpage=textpage, sort=True)
                except Exception:  # noqa: BLE001 - Tesseract tidak tersedia
                    logger.exception("OCR PyMuPDF gagal")
            pages.append(text)
    return "\n\n".join(pages)


def pdf_needs_ocr(content: bytes) -> bool:
    """True bila PDF praktis tanpa teks tetapi berisi gambar."""
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        text_chars = sum(_alnum(page.get_text()) for page in doc)
        has_images = any(page.get_images() for page in doc)
        return has_images and text_chars < MIN_PAGE_TEXT_CHARS * max(1, len(doc))


def read_pdf(content: bytes, filename: str = "cv.pdf") -> ReadResult:
    needs_ocr = pdf_needs_ocr(content)
    if docling_enabled():
        try:
            text = _read_pdf_docling(content, filename, ocr=needs_ocr)
            if _alnum(text) >= MIN_PAGE_TEXT_CHARS:
                return ReadResult(text=text, method="docling_ocr" if needs_ocr else "docling", used_ocr=needs_ocr)
        except Exception:  # noqa: BLE001 - jatuh ke PyMuPDF
            logger.exception("Docling gagal membaca %s; memakai PyMuPDF", filename)
    text = _read_pdf_pymupdf(content, ocr=needs_ocr)
    return ReadResult(text=text, method="pymupdf_ocr" if needs_ocr else "pymupdf", used_ocr=needs_ocr)


def read_docx(content: bytes) -> ReadResult:
    document = docx.Document(io.BytesIO(content))
    lines = [p.text.strip() for p in document.paragraphs if p.text.strip()]
    for table in document.tables:
        for row in table.rows:
            row_text = " | ".join(cell.text.strip() for cell in row.cells if cell.text.strip())
            if row_text:
                lines.append(row_text)
    return ReadResult(text="\n".join(lines), method="docx", used_ocr=False)


def read_document(content: bytes, filename: str = "") -> ReadResult:
    name = (filename or "").lower()
    if name.endswith(".docx"):
        return read_docx(content)
    if name.endswith(".pdf") or content[:5] == b"%PDF-":
        return read_pdf(content, filename or "cv.pdf")
    if name.endswith(".doc"):
        raise ValueError("Format .doc lama tidak didukung. Simpan ulang sebagai .docx atau PDF.")
    return ReadResult(text=content.decode("utf-8", errors="ignore"), method="plain", used_ocr=False)


def read_document_safe(content: bytes, filename: str = "") -> Optional[ReadResult]:
    try:
        return read_document(content, filename)
    except Exception:  # noqa: BLE001
        logger.exception("Gagal membaca dokumen %s", filename)
        return None
