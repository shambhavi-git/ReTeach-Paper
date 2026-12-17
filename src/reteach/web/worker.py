"""The background worker: one job at a time, in arrival order.

A local model on a small machine can serve one analysis at a time without
running out of memory, so the queue is deliberately serial. Readers see their
place in the queue and live progress instead of a request that times out.

Two kinds of job:

  - ``analyse``: needs the PDF bytes, which live in the pending directory only
    from upload until the job ends and are deleted then, whatever the outcome.
  - ``teach``: re-teaches a stored, verified analysis to another kind of
    reader. Needs no PDF and no re-reading of the paper.
"""

from __future__ import annotations

import queue
import threading
import traceback
from pathlib import Path
from typing import Any, Callable, Optional

from ..engine import RESULT_VERSION, reteach, run_pdf
from .db import WebDB

Key = tuple[str, str, str]  # (kind, paper_id, profile)


class Worker:
    def __init__(self, db: WebDB, pending_dir: str | Path, client_factory: Callable[[], Any]):
        self.db = db
        self.pending = Path(pending_dir)
        self.pending.mkdir(parents=True, exist_ok=True)
        self.client_factory = client_factory
        self.jobs: "queue.Queue[Key]" = queue.Queue()
        self._queued: list[Key] = []
        self._lock = threading.Lock()
        self.current: Optional[Key] = None
        self._stopping = False
        self._thread = threading.Thread(target=self._loop, name="reteach-worker", daemon=True)
        # Bytes left by a stopped server have lost their job; drop them. The
        # reader's browser still holds its own copy and re-sends it.
        for leftover in self.pending.glob("*.pdf"):
            leftover.unlink(missing_ok=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self, timeout: float = 5.0) -> None:
        """Stop after the current job. Queued jobs are abandoned; their PDFs are
        deleted and the readers' browsers re-send on the next start."""
        self._stopping = True
        self.jobs.put(("stop", "", ""))
        if self._thread.is_alive():
            self._thread.join(timeout)
        for leftover in self.pending.glob("*.pdf"):
            leftover.unlink(missing_ok=True)

    def pdf_path(self, paper_id: str) -> Path:
        return self.pending / f"{paper_id}.pdf"

    def busy(self, paper_id: str) -> bool:
        with self._lock:
            return any(k[1] == paper_id for k in self._queued) or (self.current is not None and self.current[1] == paper_id)

    def queue_length(self) -> int:
        with self._lock:
            return len(self._queued) + (1 if self.current else 0)

    def submit_analyse(self, paper_id: str, data: bytes, profile: str) -> None:
        key: Key = ("analyse", paper_id, profile)
        with self._lock:
            if key in self._queued or self.current == key:
                return
            self.pdf_path(paper_id).write_bytes(data)
            self._queued.append(key)
        self.db.set_status(paper_id, "queued", stage="queued", done=0, total=0, note="waiting for its turn", error="")
        self.jobs.put(key)

    def submit_teach(self, paper_id: str, profile: str) -> None:
        key: Key = ("teach", paper_id, profile)
        with self._lock:
            if key in self._queued or self.current == key:
                return
            self._queued.append(key)
        self.jobs.put(key)

    def position(self, paper_id: str) -> int:
        """1-based place in the queue (counting the running job), 0 when idle."""
        with self._lock:
            order = ([self.current] if self.current else []) + list(self._queued)
        for i, key in enumerate(order, start=1):
            if key[1] == paper_id:
                return i
        return 0

    def _loop(self) -> None:
        while True:
            key = self.jobs.get()
            kind, paper_id, profile = key
            if kind == "stop" or self._stopping:
                self.jobs.task_done()
                return
            with self._lock:
                if key in self._queued:
                    self._queued.remove(key)
                self.current = key
            try:
                if kind == "analyse":
                    self._analyse(paper_id, profile)
                else:
                    self._teach(paper_id, profile)
            except Exception:  # noqa: BLE001 - the worker must never die
                self.db.set_status(paper_id, "failed", error=traceback.format_exc(limit=6))
            finally:
                if kind == "analyse":
                    self.pdf_path(paper_id).unlink(missing_ok=True)
                with self._lock:
                    self.current = None
                self.jobs.task_done()

    def _progress(self, paper_id: str) -> Callable[[str, int, int, str], None]:
        def progress(stage: str, done: int, total: int, note: str) -> None:
            self.db.progress(paper_id, stage, done, total, note)

        return progress

    def _analyse(self, paper_id: str, profile: str) -> None:
        path = self.pdf_path(paper_id)
        if not path.exists():
            self.db.set_status(paper_id, "needs_upload", note="please send the PDF again")
            return
        data = path.read_bytes()
        self.db.set_status(paper_id, "running", stage="reading", note="starting")
        result = run_pdf(
            data,
            paper_id,
            self.client_factory(),
            profile=profile,
            progress=self._progress(paper_id),
            on_partial=lambda snap: self.db.put_result(paper_id, profile, RESULT_VERSION, snap),
        )
        status = result["status"]
        problems = result.get("problems", [])
        self.db.put_result(paper_id, profile, RESULT_VERSION, result)
        self.db.set_status(
            paper_id,
            status,
            title=result.get("title", ""),
            stage=status,
            note=f"finished in {result['seconds']:.0f} s" if status in ("done", "partial") else (problems[0] if problems else ""),
            error="\n".join(problems[:5]) if status == "failed" else "",
        )

    def _teach(self, paper_id: str, profile: str) -> None:
        base = self.db.any_result(paper_id, RESULT_VERSION)
        if base is None or base.get("status") not in ("done", "partial"):
            self.db.set_status(paper_id, "needs_upload", note="please send the PDF again")
            return
        self.db.set_status(paper_id, "running", stage="teaching", note="writing for a different reader")
        result = reteach(base, self.client_factory(), profile, progress=self._progress(paper_id))
        self.db.put_result(paper_id, profile, RESULT_VERSION, result)
        self.db.set_status(paper_id, base["status"], stage=base["status"], note=f"re-taught in {result['seconds']:.0f} s", error="")
