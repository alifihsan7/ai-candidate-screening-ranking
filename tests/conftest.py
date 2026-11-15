"""Konfigurasi uji.

Docling dimatikan secara bawaan agar uji cepat (memuat modelnya ~20 detik).
Uji yang memang menguji Docling menyalakannya sendiri dan hanya berjalan
bila RUN_DOCLING_TESTS=1.
"""

import os

os.environ.setdefault("CV_READER", "basic")
