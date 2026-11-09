"""
TIG Recruitment Screening - Main FastAPI Application Server
Kode Referensi RFC: SPEC-TIG-2026-RECRUIT-01
Doktrin: Anti-Slop, High Performance, Form-First, Anti-Bias Privacy Gate
"""

from __future__ import annotations
import os
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse, FileResponse

from src.api.routes import router as api_router

app = FastAPI(
    title="Universal Candidate Screening & Ranking Engine",
    description="Engine Penilaian & Peringkat Kandidat Terpadu Berbasis Standar TIG (Form-First, 4-Dimensi, Anti-Bias)",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS Policy
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(api_router)


@app.get("/health", tags=["Health & Status"])
def health_check():
    return {
        "status": "healthy",
        "service": "ai-candidate-screening-ranking",
        "version": "1.0.0",
        "compliance": "SPEC-TIG-2026-RECRUIT-01",
        "architecture": "Form-First / 4-Dimension Deterministic Scoring / Anti-Bias Isolation"
    }


# Static Frontend Mount (if build exists)
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "frontend" / "dist"
if FRONTEND_DIST.exists() and (FRONTEND_DIST / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIST / "assets")), name="assets")

    @app.get("/{full_path:path}", tags=["Frontend Web UI"])
    def serve_frontend_spa(full_path: str):
        file_path = FRONTEND_DIST / full_path
        if file_path.exists() and file_path.is_file():
            return FileResponse(file_path)
        return FileResponse(FRONTEND_DIST / "index.html")
else:
    @app.get("/", tags=["Root"])
    def root():
        return {
            "message": "AI Candidate Screening & Ranking Engine is active.",
            "documentation": "/docs",
            "health": "/health",
            "api_prefix": "/api/v1"
        }
