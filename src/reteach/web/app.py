"""The ReTeach Paper web app.

    python -m reteach.web            # serves on http://127.0.0.1:8000

No login: a random cookie identifies a browser's library. Uploaded PDFs are
held only until their analysis finishes and then deleted; the reader's browser
keeps its own copy to draw figures from. Results are shared across readers by
the PDF's content hash, so the same paper is analysed once.

Configuration (environment):
    RETEACH_DATA            data directory (default ./data)
    RETEACH_MAX_PDF_MB      largest accepted upload (default 60)
    RETEACH_MAX_FILES       most files per upload request (default 10)
    RETEACH_DAILY_UPLOADS   uploads per reader per 24 h (default 30)
    RETEACH_LOCAL_MODEL     Ollama model tag (default qwen2.5vl:3b)
    OLLAMA_HOST             Ollama server (default http://127.0.0.1:11434)
"""

from __future__ import annotations

import hashlib
import os
import re
import secrets
import time
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

from fastapi import Cookie, FastAPI, File, Form, HTTPException, Request, Response, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from ..engine import RESULT_VERSION
from ..llm import DiskCache, OllamaClient
from .db import WebDB
from .worker import Worker

STATIC = Path(__file__).parent / "static"
PROFILES = ("undergraduate", "phd", "expert")
COOKIE = "rt_reader"
_PAPER_ID = re.compile(r"^[0-9a-f]{16}$")


class ProfileBody(BaseModel):
    profile: str


class ExplainBody(BaseModel):
    fact_ids: list[str]
    profile: Optional[str] = None


def _int_env(name: str, default: int) -> int:
    try:
        return int(os.environ.get(name, default))
    except ValueError:
        return default


def create_app(
    data_dir: Optional[str | Path] = None,
    *,
    client_factory: Any = None,
    start_worker: bool = True,
) -> FastAPI:
    data = Path(data_dir or os.environ.get("RETEACH_DATA", "data"))
    data.mkdir(parents=True, exist_ok=True)
    db = WebDB(data / "reteach.sqlite3")
    cache = DiskCache(data / "llm-cache")

    def default_factory() -> OllamaClient:
        return OllamaClient(cache=cache)

    factory = client_factory or default_factory
    worker = Worker(db, data / "pending", factory)
    if start_worker:
        worker.start()

    max_bytes = _int_env("RETEACH_MAX_PDF_MB", 60) * 1024 * 1024
    max_files = _int_env("RETEACH_MAX_FILES", 10)
    daily = _int_env("RETEACH_DAILY_UPLOADS", 30)

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        yield
        worker.stop()

    app = FastAPI(title="ReTeach Paper", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.db = db
    app.state.worker = worker

    # --- helpers ---------------------------------------------------------------

    def reader_of(request: Request, response: Response) -> str:
        reader = request.cookies.get(COOKIE, "")
        if not re.fullmatch(r"[0-9a-f]{32}", reader):
            reader = secrets.token_hex(16)
            response.set_cookie(COOKIE, reader, max_age=60 * 60 * 24 * 365, httponly=True, samesite="lax")
        return reader

    def item(row: dict[str, Any]) -> dict[str, Any]:
        paper_id = row["paper_id"]
        return {
            "paper_id": paper_id,
            "name": row.get("name", ""),
            "title": row.get("title", ""),
            "status": row["status"],
            "stage": row.get("stage", ""),
            "done": row.get("done", 0),
            "total": row.get("total", 0),
            "note": row.get("note", ""),
            "error": row.get("error", ""),
            "queue_position": worker.position(paper_id),
            "profile": row.get("profile", "phd"),
            "added_at": row.get("added_at", 0),
        }

    def library_item(reader: str, paper_id: str) -> dict[str, Any]:
        entry = db.in_library(reader, paper_id)
        paper = db.paper(paper_id)
        if entry is None or paper is None:
            raise HTTPException(404, "that paper is not in your library")
        merged = {**paper, **entry, "paper_id": paper_id}
        return item(merged)

    def checked_id(paper_id: str) -> str:
        if not _PAPER_ID.fullmatch(paper_id):
            raise HTTPException(404, "unknown paper")
        return paper_id

    def checked_profile(profile: Optional[str]) -> str:
        profile = (profile or "phd").strip().lower()
        if profile not in PROFILES:
            raise HTTPException(400, f"profile must be one of {', '.join(PROFILES)}")
        return profile

    async def read_limited(upload: UploadFile) -> bytes:
        chunks, size = [], 0
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_bytes:
                raise HTTPException(413, f"larger than {max_bytes // (1024 * 1024)} MB")
            chunks.append(chunk)
        return b"".join(chunks)

    def enqueue(paper_id: str, data_bytes: bytes, profile: str) -> None:
        """Start analysis unless a finished result already exists."""
        paper = db.paper(paper_id)
        have = db.result(paper_id, profile, RESULT_VERSION)
        if have is not None and have.get("status") in ("done", "partial", "blocked"):
            return
        if worker.busy(paper_id):
            return
        other = db.any_result(paper_id, RESULT_VERSION)
        if other is not None and other.get("status") in ("done", "partial"):
            worker.submit_teach(paper_id, profile)  # analysis exists; no PDF needed
            return
        worker.submit_analyse(paper_id, data_bytes, profile)

    # --- API -------------------------------------------------------------------

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        client = factory()
        ok, message = (True, "ok")
        check = getattr(client, "available", None)
        if callable(check):
            ok, message = check()
        model = getattr(client, "_models", {}).get("mid") if hasattr(client, "_models") else None
        try:
            model = client.model_for("mid")
        except Exception:  # noqa: BLE001
            pass
        return {"model_ready": bool(ok), "model": model, "message": message, "queue": worker.queue_length()}

    @app.get("/api/papers")
    def list_papers(request: Request, response: Response) -> list[dict[str, Any]]:
        reader = reader_of(request, response)
        return [item(row) for row in db.library(reader)]

    @app.post("/api/papers")
    async def upload(
        request: Request,
        response: Response,
        files: list[UploadFile] = File(...),
        profile: Optional[str] = Form(None),
    ) -> dict[str, Any]:
        reader = reader_of(request, response)
        profile = checked_profile(profile)
        accepted: list[dict[str, Any]] = []
        rejected: list[dict[str, str]] = []
        used = db.uploads_since(reader, time.time() - 86400)
        for number, upload_file in enumerate(files):
            name = Path(upload_file.filename or "paper.pdf").name[:200]
            if number >= max_files:
                rejected.append({"name": name, "reason": f"at most {max_files} files at once"})
                continue
            if used >= daily:
                rejected.append({"name": name, "reason": "daily upload limit reached; try again tomorrow"})
                continue
            try:
                data_bytes = await read_limited(upload_file)
            except HTTPException as exc:
                rejected.append({"name": name, "reason": str(exc.detail)})
                continue
            if not data_bytes[:1024].lstrip().startswith(b"%PDF-"):
                rejected.append({"name": name, "reason": "not a PDF file"})
                continue
            paper_id = hashlib.sha256(data_bytes).hexdigest()[:16]
            db.ensure_paper(paper_id)
            db.add_to_library(reader, paper_id, name, profile)
            db.log_upload(reader)
            used += 1
            paper = db.paper(paper_id) or {}
            if paper.get("status") in ("failed", "needs_upload", "queued") or db.result(paper_id, profile, RESULT_VERSION) is None:
                enqueue(paper_id, data_bytes, profile)
            accepted.append(library_item(reader, paper_id))
        return {"papers": accepted, "rejected": rejected}

    @app.get("/api/papers/{paper_id}")
    def get_paper(paper_id: str, request: Request, response: Response, profile: Optional[str] = None) -> dict[str, Any]:
        reader = reader_of(request, response)
        paper_id = checked_id(paper_id)
        entry = library_item(reader, paper_id)
        chosen = checked_profile(profile or entry.get("profile"))
        result = db.result(paper_id, chosen, RESULT_VERSION)
        return {"paper": entry, "result": result}

    @app.post("/api/papers/{paper_id}/resend")
    async def resend(paper_id: str, request: Request, response: Response, file: UploadFile = File(...)) -> dict[str, Any]:
        reader = reader_of(request, response)
        paper_id = checked_id(paper_id)
        entry = library_item(reader, paper_id)
        data_bytes = await read_limited(file)
        if hashlib.sha256(data_bytes).hexdigest()[:16] != paper_id:
            raise HTTPException(400, "that file is not the paper this entry was made from")
        enqueue(paper_id, data_bytes, checked_profile(entry.get("profile")))
        return library_item(reader, paper_id)

    @app.post("/api/papers/{paper_id}/profile")
    def set_profile(paper_id: str, body: ProfileBody, request: Request, response: Response) -> dict[str, Any]:
        reader = reader_of(request, response)
        paper_id = checked_id(paper_id)
        entry = library_item(reader, paper_id)
        profile = checked_profile(body.profile)
        db.add_to_library(reader, paper_id, entry["name"], profile)
        if db.result(paper_id, profile, RESULT_VERSION) is None and not worker.busy(paper_id):
            other = db.any_result(paper_id, RESULT_VERSION)
            if other is not None and other.get("status") in ("done", "partial"):
                worker.submit_teach(paper_id, profile)
        return library_item(reader, paper_id)

    @app.post("/api/papers/{paper_id}/explain")
    def explain(paper_id: str, body: ExplainBody, request: Request, response: Response) -> dict[str, Any]:
        """ "I didn't get this": a simpler wording of stored, verified facts only."""
        from ..facts import FactBook
        from ..tutor import explain as explain_facts

        reader = reader_of(request, response)
        paper_id = checked_id(paper_id)
        entry = library_item(reader, paper_id)
        profile = checked_profile(body.profile or entry.get("profile"))
        result = db.result(paper_id, profile, RESULT_VERSION) or db.any_result(paper_id, RESULT_VERSION)
        if result is None or result.get("status") == "working":
            raise HTTPException(409, "this paper is still being read; try again when it is finished")
        ids = [str(i)[:20] for i in body.fact_ids[:8]]
        if not ids or not all(i in result.get("facts", {}) for i in ids):
            raise HTTPException(400, "unknown fact ids for this paper")
        book = FactBook.restore(result["facts"], result.get("spans", {}))
        return explain_facts(book, ids, factory(), "undergraduate" if profile != "expert" else "phd")

    @app.delete("/api/papers/{paper_id}", status_code=204)
    def remove(paper_id: str, request: Request, response: Response) -> Response:
        reader = reader_of(request, response)
        db.remove_from_library(reader, checked_id(paper_id))
        return Response(status_code=204)

    # --- pages -----------------------------------------------------------------

    @app.get("/")
    def index() -> FileResponse:
        return FileResponse(STATIC / "index.html", headers={"Cache-Control": "no-cache"})

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.middleware("http")
    async def secure_headers(request: Request, call_next):
        resp = await call_next(request)
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "no-referrer")
        resp.headers.setdefault("X-Frame-Options", "DENY")
        return resp

    return app
