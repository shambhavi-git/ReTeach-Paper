"""A reader sees something within seconds: caption previews, then each taught step."""

from __future__ import annotations

import threading
import time

from fastapi.testclient import TestClient

from reteach.engine import RESULT_VERSION, _working, preview_steps
from reteach.web import worker as worker_module
from reteach.web.app import create_app

FIGURES = [
    {"key": "F1", "label": "Figure 1", "panels": [{"id": "F1:a", "label": "a", "caption": "Calcium traces."}, {"id": "F1:b", "label": "b", "caption": ""}]},
    {"key": "F2", "label": "Figure 2", "panels": [{"id": "F2:*", "label": "*", "caption": "Spike rates."}]},
]


def test_previews_quote_the_caption_and_say_so():
    steps = preview_steps(FIGURES)
    assert [s["status"] for s in steps] == ["preview", "preview"]
    look = steps[0]["figures"][0]["callouts"][0]["look"][0]
    assert look["text"] == "Calcium traces." and look["evidence"] == "caption"
    assert steps[0]["figures"][0]["callouts"][1]["look"] == []  # no caption text: nothing is invented


def test_a_snapshot_puts_taught_steps_first_and_previews_only_the_rest():
    taught = [{"number": 1, "total": 3, "status": "ok", "question": "Q", "figures": [{"key": "F1", "callouts": []}]}]
    snap = _working({"figures": FIGURES, "profile": "phd"}, taught, 3)
    steps = snap["walkthrough"]["steps"]
    assert snap["status"] == "working"
    assert [s["status"] for s in steps] == ["ok", "preview"]
    assert steps[1]["figures"][0]["key"] == "F2"
    assert [s["number"] for s in steps] == [1, 2]


def test_the_page_gets_the_preview_while_the_run_is_still_going(tmp_path, monkeypatch, request):
    release = threading.Event()

    def slow_run_pdf(data, paper_id, client, *, profile="phd", progress=None, on_partial=None, **_):
        on_partial(_working({"paper_id": paper_id, "figures": FIGURES, "profile": profile, "version": RESULT_VERSION}, [], 0))
        progress("panels", 1, 4, "reading")
        release.wait(10)
        return {**_working({"paper_id": paper_id, "figures": FIGURES, "profile": profile}, [], 0), "status": "done"}

    monkeypatch.setattr(worker_module, "run_pdf", slow_run_pdf)
    app = create_app(tmp_path, client_factory=lambda: object())
    request.addfinalizer(app.state.worker.stop)
    request.addfinalizer(release.set)
    client = TestClient(app)
    import pymupdf

    doc = pymupdf.open(); doc.new_page(); data = doc.tobytes(); doc.close()
    pid = client.post("/api/papers", files=[("files", ("p.pdf", data, "application/pdf"))]).json()["papers"][0]["paper_id"]
    end = time.time() + 5
    got = None
    while time.time() < end:
        got = client.get(f"/api/papers/{pid}").json()
        if got["result"]:
            break
        time.sleep(0.05)
    assert got["paper"]["status"] == "running"
    assert got["result"]["status"] == "working"
    assert len(got["result"]["walkthrough"]["steps"]) == 2
    # A snapshot is never used as the base for teaching another profile.
    assert app.state.db.any_result(pid, RESULT_VERSION) is None
    release.set()
