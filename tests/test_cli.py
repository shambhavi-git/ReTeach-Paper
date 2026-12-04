"""Tests for the command line.

The CLI's job is to be useful before anything expensive is configured, so most
of these tests assert that something works with no network, no API key and no
model: a real corpus paper planned end to end, blockers reported, missing
sources named rather than papered over.

Nothing here touches the network. The one test that exercises fetching gives
the CLI a fake fetcher.
"""

import sys
from io import StringIO
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from reteach import cli  # noqa: E402
from reteach.cli import EXIT_BLOCKED, EXIT_NO_PAPER, EXIT_OK, main  # noqa: E402

XML_DIR = ROOT / "research" / "neurobiology" / "raw" / "xml"
VOCALISATION = XML_DIR / "PMC10689238.xml"

needs_corpus = pytest.mark.skipif(
    not VOCALISATION.exists(), reason="research corpus not present"
)

MINIMAL_JATS = """<?xml version="1.0"?>
<article xmlns:xlink="http://www.w3.org/1999/xlink">
<front><article-meta>
<title-group><article-title>A small test paper</article-title></title-group>
<permissions><license xlink:href="https://creativecommons.org/licenses/by/4.0/">
<license-p>Open access under CC BY.</license-p></license></permissions>
</article-meta></front>
<body>
<sec><title>Results</title><p>%s</p></sec>
<sec><title>Methods</title><p>%s</p></sec>
<fig id="f1"><label>Fig. 1</label><caption><p>Test figure.
(a) The first panel shows one thing. (b) The second panel shows another.</p></caption>
<graphic xlink:href="f1.jpg"/></fig>
</body></article>
""" % ("We measured a thing and it moved reliably. " * 40,
       "Mice were housed and then measured. " * 120)


def run(*argv) -> tuple[int, str]:
    """Run the CLI, capturing what the user would see."""
    out = StringIO()
    code = main(list(argv), stream=out)
    return code, out.getvalue()


@pytest.fixture
def paper_file(tmp_path):
    path = tmp_path / "paper.xml"
    path.write_text(MINIMAL_JATS, encoding="utf-8")
    return path


@pytest.fixture(autouse=True)
def no_network(monkeypatch):
    """A guard on every test in this file: the socket door is nailed shut."""
    import urllib.request

    def forbidden(*_a, **_kw):
        raise AssertionError("the CLI tried to use the network")

    monkeypatch.setattr(urllib.request, "urlopen", forbidden)


@pytest.fixture(autouse=True)
def no_api_key(monkeypatch):
    """No model is configured, which is the state we most need to work in."""
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)


# --- the commands exist and are discoverable ----------------------------------


def test_no_arguments_prints_help():
    code, output = run()
    assert code == EXIT_OK
    for command in ("check", "plan", "teach"):
        assert command in output


def test_version():
    code, output = run("--version")
    assert code == EXIT_OK
    assert "reteach" in output


# --- plan: offline, no model --------------------------------------------------


def test_plan_on_a_local_file(paper_file):
    code, output = run("plan", str(paper_file))
    assert code == EXIT_OK
    assert "A small test paper" in output
    assert "tier A" in output
    assert "figures may be shown" in output


def test_plan_lists_panel_tasks(paper_file):
    code, output = run("plan", str(paper_file), "--panels")
    assert code == EXIT_OK
    assert "Fig. 1 a" in output
    assert "Fig. 1 b" in output


def test_plan_reports_coverage(paper_file):
    _code, output = run("plan", str(paper_file))
    assert "coverage" in output
    assert "panels" in output


@needs_corpus
def test_plan_works_on_a_real_paper_with_no_network_and_no_key():
    """The promise: this must work today, with nothing configured."""
    code, output = run("plan", str(VOCALISATION))
    assert code == EXIT_OK
    assert "brainstem" in output.lower()
    assert "tier A" in output
    # The paper has 6 main figures and many panels; the plan must say so.
    assert "6 main" in output


@needs_corpus
def test_plan_names_what_is_missing_rather_than_hiding_it():
    """Paper first, never assume: gaps are printed, not swallowed."""
    _code, output = run("plan", str(VOCALISATION))
    assert "gap" in output
    assert "missing_narrative" in output or "unsplit_figure" in output


# --- check --------------------------------------------------------------------


def test_check_runs_the_sanity_checks(paper_file):
    code, output = run("check", str(paper_file))
    assert code == EXIT_OK
    assert "checks passed" in output or "checks failed" in output
    assert "licence" in output


@needs_corpus
def test_check_on_a_real_paper():
    code, output = run("check", str(VOCALISATION))
    assert code == EXIT_OK
    assert "all 8 checks passed" in output or "checks passed" in output
    assert "sources we hold enough of to cite" in output


def test_check_names_a_section_we_hold_too_little_of(tmp_path):
    """Both gold standards claimed the Methods while holding 792 characters."""
    thin = MINIMAL_JATS.replace(
        "Mice were housed and then measured. " * 120, "Mice were used."
    )
    path = tmp_path / "thin.xml"
    path.write_text(thin, encoding="utf-8")
    _code, output = run("check", str(path))
    assert "methods" in output
    assert "too little to claim as a source" in output


def test_check_fails_on_a_paper_that_cannot_be_taught(tmp_path):
    empty = """<?xml version="1.0"?><article><front><article-meta>
<title-group><article-title>Abstract only</article-title></title-group>
</article-meta></front><body></body></article>"""
    path = tmp_path / "empty.xml"
    path.write_text(empty, encoding="utf-8")
    code, _output = run("check", str(path))
    assert code == EXIT_BLOCKED


# --- teach without a model ----------------------------------------------------


def test_bare_target_means_teach(paper_file):
    """`reteach <paper>` is the common case and needs no verb."""
    code, output = run(str(paper_file), "--no-model")
    assert code == EXIT_OK
    assert "A small test paper" in output


def test_teach_without_a_key_still_produces_the_plan(paper_file):
    code, output = run("teach", str(paper_file))
    assert code == EXIT_OK
    assert "no model client" in output
    assert "ANTHROPIC_API_KEY" in output
    assert "A small test paper" in output


def test_teach_refuses_a_blocked_paper(tmp_path):
    empty = """<?xml version="1.0"?><article><front><article-meta>
<title-group><article-title>Abstract only</article-title></title-group>
</article-meta></front><body></body></article>"""
    path = tmp_path / "empty.xml"
    path.write_text(empty, encoding="utf-8")
    code, output = run("teach", str(path))
    assert code == EXIT_BLOCKED
    assert "would mislead" in output
    assert "--force" in output


def test_force_gets_past_a_blocker(tmp_path):
    empty = """<?xml version="1.0"?><article><front><article-meta>
<title-group><article-title>Abstract only</article-title></title-group>
</article-meta></front><body></body></article>"""
    path = tmp_path / "empty.xml"
    path.write_text(empty, encoding="utf-8")
    code, output = run("teach", str(path), "--force")
    assert code == EXIT_OK
    assert "no model client" in output


# --- resilience to half-built modules ----------------------------------------


def test_a_broken_llm_module_does_not_stop_the_plan(paper_file, monkeypatch):
    """llm.py, analysis.py and teach.py are being built in parallel."""
    monkeypatch.setattr(cli, "_build_client", lambda _args: (None, "half-built"))
    code, output = run("teach", str(paper_file))
    assert code == EXIT_OK
    assert "half-built" in output
    assert "A small test paper" in output


def test_a_missing_teach_module_still_writes_the_analysis(paper_file, tmp_path, monkeypatch):
    """A run with a model must not be wasted because teach.py is not ready."""

    class FakeArgumentMap:
        def summary(self):
            return "one claim, two panels"

    class FakeReading:
        figure_label = "Fig. 1"
        panel_label = "a"

        def summary(self):
            return "the panel shows one thing"

    fake_analysis = type(
        "A",
        (),
        {
            "map_argument": staticmethod(lambda _plan, _client: FakeArgumentMap()),
            "read_panel": staticmethod(
                lambda _task, _client, **_kw: FakeReading()
            ),
        },
    )()

    real_import = __import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if level == 1 and fromlist and "analysis" in fromlist:
            return type("M", (), {"analysis": fake_analysis})()
        if level == 1 and fromlist and "teach" in fromlist:
            raise ImportError("teach.py is not written yet")
        return real_import(name, globals, locals, fromlist, level)

    monkeypatch.setattr("builtins.__import__", fake_import)
    monkeypatch.setattr(cli, "_build_client", lambda _args: (object(), ""))

    out_path = tmp_path / "out.md"
    code, output = run("teach", str(paper_file), "-o", str(out_path))
    assert code == EXIT_OK
    assert "teach module not available" in output
    written = out_path.read_text(encoding="utf-8")
    assert "analysis record" in written
    assert "not the taught walkthrough" in written
    assert "one claim, two panels" in written


# --- fetching -----------------------------------------------------------------


def test_offline_refuses_to_fetch_an_identifier():
    code, output = run("plan", "10.1038/s41586-023-06713-1", "--offline")
    assert code == EXIT_NO_PAPER
    assert "--offline" in output


def test_a_failed_fetch_explains_the_legal_options(monkeypatch):
    """When every automatic door is shut, say which ones the reader can open."""
    from reteach import fetch as fetch_module
    from reteach.fetch import FetchResult, Identifier

    class DeadFetcher:
        def __init__(self, *_a, **_kw):
            pass

        def fetch(self, value, **_kw):
            result = FetchResult(identifier=Identifier(raw=value, doi=value))
            result.record("europe-pmc", "HTTP 404")
            return result

    monkeypatch.setattr(fetch_module, "PaperFetcher", DeadFetcher)
    code, output = run("plan", "10.1234/nowhere")
    assert code == EXIT_NO_PAPER
    assert "ask the corresponding author" in output
    assert "Sci-Hub" in output


def test_a_successful_fetch_is_planned(monkeypatch, paper_file):
    """A fetched paper goes through exactly the same preparation as a file."""
    from reteach import fetch as fetch_module
    from reteach.fetch import FetchResult, Identifier
    from reteach.jats import read_jats

    xml = paper_file.read_text(encoding="utf-8")

    class LiveFetcher:
        def __init__(self, *_a, **_kw):
            pass

        def fetch(self, value, **_kw):
            result = FetchResult(identifier=Identifier(raw=value, pmcid="PMC1234567"))
            result.xml = xml
            result.xml_source = "europe-pmc"
            result.paper = read_jats(xml, "PMC1234567")
            result.licence = result.paper.licence
            result.rights_tier = result.paper.rights_tier
            return result

    monkeypatch.setattr(fetch_module, "PaperFetcher", LiveFetcher)
    code, output = run("plan", "PMC1234567")
    assert code == EXIT_OK
    assert "A small test paper" in output
    assert "europe-pmc" in output


def test_a_local_pdf_is_reported_as_not_yet_ingestable(tmp_path):
    path = tmp_path / "mine.pdf"
    path.write_bytes(b"%PDF-1.7\n" + b"0" * 4000)
    code, output = run("plan", str(path))
    assert code == EXIT_NO_PAPER
    assert "tier C" in output
    assert "never stored" in output


def test_teach_runs_end_to_end_with_a_fake_model(paper_file, tmp_path, monkeypatch):
    """The real analysis and teaching modules, driven by a fake client.

    This is the test that would catch the CLI calling those modules with the
    wrong signature, which a fallback path cannot catch because the fallback
    looks like success.
    """
    from reteach import analysis, llm

    def field(value):
        return {"value": value, "evidence": "caption", "span_ids": ["s1"]}

    argument_map = {
        "central_claim": "The thing moves when pushed.",
        "claims": [
            {
                "id": "c1",
                "statement": "The thing moves when pushed.",
                "question": "Does it move?",
                "kind": "mechanism",
                "panel_refs": ["Fig. 1a", "Fig. 1b"],
                "supporting_span_ids": ["s1"],
            }
        ],
    }
    panel_reading = {
        "shows": field("one panel of a test figure"),
        "variable": field("displacement"),
        "axes": field("time against displacement"),
        "n": field("n = 6 mice"),
        "n_counts": field("6 animals, 1 measurement each"),
        "statistical_test": field("t-test"),
        "direction": field("increases"),
        "values": [field("about 2 mm")],
        "confidence": "high",
        "confidence_reason": "stated in the caption",
    }

    # Keyed on text unique to each prompt, so the right shape answers each call.
    client = llm.FakeClient(
        {
            analysis.ARGUMENT_MAP_PROMPT[:40]: argument_map,
            analysis.PANEL_READING_PROMPT[:40]: panel_reading,
        },
        default=panel_reading,
        strict=False,
    )
    monkeypatch.setattr(cli, "_build_client", lambda _args: (client, ""))

    out_path = tmp_path / "walkthrough.md"
    code, output = run("teach", str(paper_file), "-o", str(out_path))

    assert code == EXIT_OK
    # It must be the real teaching pass, not the analysis-record fallback:
    # a fallback looks like success, which is exactly what this test guards.
    assert "teach module not available" not in output
    assert "teaching failed" not in output
    assert "TypeError" not in output

    document = out_path.read_text(encoding="utf-8")
    assert "A small test paper" in document
    assert "Step 1" in document
    assert "analysis record" not in document
    # The gaps the plan found must survive into the document the reader sees.
    assert "Introduction is empty" in document


def test_profile_is_restricted_to_the_levels_teach_knows(paper_file):
    """ReaderProfile rejects anything outside undergraduate|phd|expert."""
    with pytest.raises(SystemExit):
        run("teach", str(paper_file), "--profile", "wizard")
