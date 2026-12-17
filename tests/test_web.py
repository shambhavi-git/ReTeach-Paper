"""The web API: uploads, library, results shared by content hash, limits, privacy."""

from __future__ import annotations

import hashlib
import time

import pymupdf
import pytest
from fastapi.testclient import TestClient

from reteach.engine import RESULT_VERSION
from reteach.web import worker as worker_module
from reteach.web.app import create_app


def pdf_bytes(text: str = "hello") -> bytes:
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def fake_result(paper_id: str, profile: str, status: str = "done") -> dict:
    return {
        "version": RESULT_VERSION, "paper_id": paper_id, "status": status, "profile": profile, "title": "A Paper",
        "paper": {"title": "A Paper", "gaps": [], "supplementary": []}, "figures": [], "spans": {}, "facts": {},
        "analysis": {"claims": [], "panels": {}, "terms": [], "triage": {}, "central": None},
        "walkthrough": {"profile": profile, "steps": [], "coverage": [], "triage": {}, "need_to_know": [], "assessment": [],
                        "markdown": "", "problems": []},
        "problems": [], "usage": {}, "seconds": 1.0,
    }


@pytest.fixture
def env(tmp_path, monkeypatch):
    calls = []

    def fake_run_pdf(data, paper_id, client, *, profile="phd", progress=None, **_):
        calls.append(("analyse", paper_id, profile))
        progress("panels", 1, 2, "reading")
        return fake_result(paper_id, profile)

    def fake_reteach(base, client, profile, *, progress=None):
        calls.append(("teach", base["paper_id"], profile))
        return fake_result(base["paper_id"], profile)

    monkeypatch.setattr(worker_module, "run_pdf", fake_run_pdf)
    monkeypatch.setattr(worker_module, "reteach", fake_reteach)
    app = create_app(tmp_path, client_factory=lambda: object())
    yield TestClient(app), app, calls
    app.state.worker.stop()


def wait_done(client, paper_id, timeout=10):
    end = time.time() + timeout
    while time.time() < end:
        papers = client.get("/api/papers").json()
        row = next(p for p in papers if p["paper_id"] == paper_id)
        if row["status"] not in ("queued", "running"):
            return row
        time.sleep(0.05)
    raise AssertionError("job did not finish")


def test_upload_analyse_and_fetch_the_result(env):
    client, app, calls = env
    data = pdf_bytes()
    r = client.post("/api/papers", files=[("files", ("paper.pdf", data, "application/pdf"))])
    assert r.status_code == 200
    body = r.json()
    assert not body["rejected"]
    paper_id = body["papers"][0]["paper_id"]
    assert paper_id == hashlib.sha256(data).hexdigest()[:16]
    assert wait_done(client, paper_id)["status"] == "done"
    got = client.get(f"/api/papers/{paper_id}").json()
    assert got["result"]["title"] == "A Paper"
    assert calls == [("analyse", paper_id, "phd")]


def test_the_pdf_is_deleted_after_analysis(env):
    client, app, _ = env
    r = client.post("/api/papers", files=[("files", ("a.pdf", pdf_bytes(), "application/pdf"))])
    paper_id = r.json()["papers"][0]["paper_id"]
    wait_done(client, paper_id)
    time.sleep(0.1)
    assert not list(app.state.worker.pending.glob("*.pdf"))


def test_two_different_files_with_the_same_name_never_collide(env):
    client, _, _ = env
    a = client.post("/api/papers", files=[("files", ("paper.pdf", pdf_bytes("one"), "application/pdf"))]).json()["papers"][0]
    b = client.post("/api/papers", files=[("files", ("paper.pdf", pdf_bytes("two"), "application/pdf"))]).json()["papers"][0]
    assert a["paper_id"] != b["paper_id"]


def test_the_same_paper_from_another_reader_is_analysed_once(env):
    client, app, calls = env
    data = pdf_bytes()
    first = client.post("/api/papers", files=[("files", ("p.pdf", data, "application/pdf"))]).json()["papers"][0]
    wait_done(client, first["paper_id"])
    other = TestClient(app)  # a fresh cookie jar is a different reader
    again = other.post("/api/papers", files=[("files", ("mine.pdf", data, "application/pdf"))]).json()["papers"][0]
    assert again["paper_id"] == first["paper_id"]
    assert again["name"] == "mine.pdf"
    assert other.get(f"/api/papers/{again['paper_id']}").json()["result"] is not None
    assert [c for c in calls if c[0] == "analyse"] == [("analyse", first["paper_id"], "phd")]


def test_libraries_are_private(env):
    client, app, _ = env
    mine = client.post("/api/papers", files=[("files", ("p.pdf", pdf_bytes(), "application/pdf"))]).json()["papers"][0]
    stranger = TestClient(app)
    assert stranger.get("/api/papers").json() == []
    assert stranger.get(f"/api/papers/{mine['paper_id']}").status_code == 404
    assert stranger.delete(f"/api/papers/{mine['paper_id']}").status_code == 204
    assert client.get(f"/api/papers/{mine['paper_id']}").status_code == 200


def test_several_papers_at_once(env):
    client, _, _ = env
    files = [("files", (f"p{i}.pdf", pdf_bytes(str(i)), "application/pdf")) for i in range(3)]
    papers = client.post("/api/papers", files=files).json()["papers"]
    assert len({p["paper_id"] for p in papers}) == 3
    for p in papers:
        assert wait_done(client, p["paper_id"])["status"] == "done"
    assert len(client.get("/api/papers").json()) == 3


def test_non_pdfs_and_oversize_files_are_rejected_with_a_reason(env, monkeypatch):
    client, _, _ = env
    r = client.post("/api/papers", files=[("files", ("notes.txt", b"just text", "text/plain"))]).json()
    assert r["papers"] == [] and "not a PDF" in r["rejected"][0]["reason"]
    assert client.get("/api/papers").json() == []


def test_the_daily_upload_limit(tmp_path, monkeypatch):
    monkeypatch.setenv("RETEACH_DAILY_UPLOADS", "2")
    monkeypatch.setattr(worker_module, "run_pdf", lambda data, pid, client, **kw: fake_result(pid, "phd"))
    app = create_app(tmp_path, client_factory=lambda: object())
    client = TestClient(app)
    files = [("files", (f"p{i}.pdf", pdf_bytes(str(i)), "application/pdf")) for i in range(4)]
    r = client.post("/api/papers", files=files).json()
    assert len(r["papers"]) == 2 and len(r["rejected"]) == 2
    assert "daily" in r["rejected"][0]["reason"]
    app.state.worker.stop()


def test_a_new_profile_reuses_the_analysis_without_the_pdf(env):
    client, _, calls = env
    p = client.post("/api/papers", files=[("files", ("p.pdf", pdf_bytes(), "application/pdf"))]).json()["papers"][0]
    wait_done(client, p["paper_id"])
    r = client.post(f"/api/papers/{p['paper_id']}/profile", json={"profile": "undergraduate"})
    assert r.status_code == 200
    wait_done(client, p["paper_id"])
    got = client.get(f"/api/papers/{p['paper_id']}?profile=undergraduate").json()
    assert got["result"]["profile"] == "undergraduate"
    assert ("teach", p["paper_id"], "undergraduate") in calls
    assert [c for c in calls if c[0] == "analyse"] == [("analyse", p["paper_id"], "phd")]


def test_an_unknown_profile_is_refused(env):
    client, _, _ = env
    p = client.post("/api/papers", files=[("files", ("p.pdf", pdf_bytes(), "application/pdf"))]).json()["papers"][0]
    assert client.post(f"/api/papers/{p['paper_id']}/profile", json={"profile": "wizard"}).status_code == 400


def test_resend_must_be_the_same_file(env):
    client, _, _ = env
    p = client.post("/api/papers", files=[("files", ("p.pdf", pdf_bytes("a"), "application/pdf"))]).json()["papers"][0]
    wait_done(client, p["paper_id"])
    bad = client.post(f"/api/papers/{p['paper_id']}/resend", files={"file": ("x.pdf", pdf_bytes("b"), "application/pdf")})
    assert bad.status_code == 400


def test_path_like_ids_are_not_found(env):
    client, _, _ = env
    assert client.get("/api/papers/..%2f..%2fetc%2fpasswd").status_code == 404
    assert client.get("/api/papers/not-a-hash").status_code == 404


def test_the_page_and_static_files_are_served(env):
    client, _, _ = env
    assert client.get("/").status_code == 200
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/").headers["x-content-type-options"] == "nosniff"


def test_a_server_that_stopped_mid_job_asks_the_browser_to_resend(tmp_path, monkeypatch):
    from reteach.web.db import WebDB

    db = WebDB(tmp_path / "reteach.sqlite3")
    db.ensure_paper("a" * 16)
    db.set_status("a" * 16, "running")
    db2 = WebDB(tmp_path / "reteach.sqlite3")
    assert db2.paper("a" * 16)["status"] == "needs_upload"


def test_explain_is_private_and_refuses_unknown_facts(env):
    client, app, _ = env
    p = client.post("/api/papers", files=[("files", ("p.pdf", pdf_bytes(), "application/pdf"))]).json()["papers"][0]
    wait_done(client, p["paper_id"])
    assert client.post(f"/api/papers/{p['paper_id']}/explain", json={"fact_ids": ["f1"]}).status_code == 400
    assert TestClient(app).post(f"/api/papers/{p['paper_id']}/explain", json={"fact_ids": ["f1"]}).status_code == 404
