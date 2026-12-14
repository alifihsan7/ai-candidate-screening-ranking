"""
TIG Recruitment Screening - Main FastAPI Application Server
Spesifikasi: docs/spec/01_TIG_RECRUITMENT_SPEC.md
"""

from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse

from src.api.routes import router as api_router
from src.auth.routes import router as auth_router
from src.applicants.routes import router as applicant_router
from src.api.admin_routes import router as admin_router
from src.api.hr_review_routes import router as hr_review_router
from src.ingestion.document_reader import preload_docling

import logging as _logging

# Log aplikasi (paket src.*) tingkat INFO ke journal. Isi CV dan data pribadi tidak pernah dicatat.
_app_log = _logging.getLogger("src")
if not _app_log.handlers:
    _handler = _logging.StreamHandler()
    _handler.setFormatter(_logging.Formatter("%(levelname)s %(name)s: %(message)s"))
    _app_log.addHandler(_handler)
    _app_log.setLevel(_logging.INFO)
    _app_log.propagate = False

app = FastAPI(
    title="Rekrutmen TIG: Screening Kandidat",
    description="API lamaran kerja, pembacaan CV, dan penilaian kandidat sesuai Rule Screening CV TIG.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Policy
ALLOWED_ORIGINS = [
    "http://localhost:5173",
    "http://127.0.0.1:5173",
    "http://localhost:8000",
    "http://127.0.0.1:8000",
    "http://100.70.192.27:8000",
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_router)
app.include_router(auth_router)
app.include_router(applicant_router)
app.include_router(admin_router)
app.include_router(hr_review_router)


@app.on_event("startup")
def _preload_cv_reader() -> None:
    # Model layout Docling butuh ~20 detik untuk dimuat; muat di latar saat layanan mulai
    preload_docling()


RETRY_INTERVAL_SECONDS = 300


@app.on_event("startup")
async def _resume_and_retry_assessments() -> None:
    """Lanjutkan penilaian yang terputus saat layanan berhenti, lalu coba lagi yang gagal secara berkala."""
    import asyncio
    import logging

    from src.api.routes import resume_assessments

    log = logging.getLogger("src.api.main")

    async def loop() -> None:
        try:
            resumed = await resume_assessments(include_failed=False)
            if resumed:
                log.warning("%s penilaian yang terputus dilanjutkan", resumed)
            while True:
                await asyncio.sleep(RETRY_INTERVAL_SECONDS)
                retried = await resume_assessments(include_failed=True)
                if retried:
                    log.warning("%s penilaian yang gagal dicoba lagi", retried)
        except asyncio.CancelledError:
            raise
        except Exception:  # noqa: BLE001 - jangan menghentikan layanan
            log.exception("Pengulangan penilaian berhenti")

    if os.environ.get("DISABLE_ASSESSMENT_RETRY", "") != "1":
        app.state.retry_task = asyncio.create_task(loop())


@app.get("/health", tags=["Health & Status"])
def health_check():
    return {
        "status": "healthy",
        "service": "ai-candidate-screening-ranking",
        "version": "1.0.0"
    }


# Static Frontend Mount (if build exists)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", tags=["Frontend Web UI"])
    def serve_frontend_spa(full_path: str):
        try:
            resolved = (FRONTEND_DIST / full_path).resolve()
            if resolved.is_relative_to(FRONTEND_DIST.resolve()) and resolved.is_file():
                # index.html selalu dicek ulang supaya pengguna tidak tertahan di kode lama setelah deploy
                headers = {"Cache-Control": "no-cache"} if resolved.name == "index.html" else None
                return FileResponse(resolved, headers=headers)
        except (ValueError, RuntimeError):
            pass
        return FileResponse(FRONTEND_DIST / "index.html", headers={"Cache-Control": "no-cache"})
else:
    @app.get("/", tags=["Root"])
    def root():
        return {
            "message": "Layanan screening kandidat aktif.",
            "documentation": "/docs",
            "health": "/health",
            "api_prefix": "/api/v1"
        }
