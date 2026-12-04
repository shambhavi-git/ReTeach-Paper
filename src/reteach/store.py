"""Persistence for ReTeach Paper: the analysis cache, the library, what the
reader knows, and revision.

Three facts drive every decision in this module.

**One paper, analysed once.** Steps 1 to 5 of the pipeline (PRODUCT.md "How it
works") cost roughly $1.2-1.7 per paper and do not depend on who is reading.
Step 6, the teaching pass, costs roughly $0.20 and runs per reader profile.
The whole economics of a free tool rests on the first number being paid once
and shared (USP.md section C). So the analysis is content-addressed: it is
keyed by the paper id *and* the version of the code that produced it. Change
the pipeline, bump ``ANALYSIS_VERSION``, and every stale row stops being
found. Nothing is overwritten in place and nothing silently serves output from
a pipeline that no longer exists.

**We never store the paper.** PRODUCT.md section 10 is explicit: the library
holds the DOI, title, authors, the walkthrough and the reader's notes. Not the
PDF. That is lighter and it keeps the copyright position clean. Figure crops
are a narrower case: they may be cached only for ``RightsTier.A_OPEN``, and
:func:`Store.put_panel_image` refuses anything else. The refusal is a raised
error, not a warning, because a silent fallback here is a licence breach.

**Each paper is faster than the last.** The knowledge model records which
techniques and figure types a reader has had explained, so the teaching layer
can stop explaining a flow-cytometry gate to someone who has seen three
(USP.md section B, "A memory of what you know"). :meth:`Store.knows` is the
single question the teaching layer asks.

Standard library only: sqlite3 plus json. No ORM, no network, no services.
"""

from __future__ import annotations

import json
import sqlite3
import time
from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date, timedelta
from enum import Enum
from pathlib import Path
from typing import Any, Iterable, Optional, Sequence

from .model import Figure, Gap, Paper, RightsTier, Section, SectionKind, Span, SupplementaryItem, Panel

# ---------------------------------------------------------------------------
# Versions
# ---------------------------------------------------------------------------

#: Version of the *schema* in this file. Bumped whenever the tables change.
#: :func:`Store.migrate` walks from the database's recorded version up to this.
SCHEMA_VERSION = 1

#: Version of the *analysis pipeline*. Any change to ingest, argument mapping,
#: panel reading, the citation pass or the verifier must bump this, because the
#: cached output of the old code is no longer the output the new code would
#: produce. Cache rows are keyed by it, so a bump invalidates cleanly: the old
#: rows stay (cheap, and useful for diffing two pipeline versions) but are
#: never served to a caller asking for the new version.
ANALYSIS_VERSION = "1"

#: How many separate explanations of a concept count as "the reader knows it".
#: Two is the deliberate default: one exposure is a thing you were told, two is
#: a thing you have seen in two different papers. The teaching layer may pass a
#: stricter ``times`` for concepts where being wrong is expensive.
DEFAULT_KNOWN_AFTER = 2

#: Spaced-repetition intervals in days, applied in order. This is the plain
#: Leitner-style ladder, not SM-2: no per-item ease factor, no half-day
#: fractions. PRODUCT.md section 10 asks for "optional quick recall prompts at
#: spaced intervals" and nothing more. A correct recall advances one rung; a
#: failed recall drops to the bottom. If evidence later says the schedule
#: matters, it can be replaced behind :func:`next_interval` without touching
#: the stored rows, which keep only the rung index and the due date.
REVISION_INTERVALS_DAYS = (1, 3, 7, 16, 35, 90)


class RightsError(PermissionError):
    """Raised when a write would store something we have no right to keep.

    Deliberately an error and not a log line. The caller has asked us to cache
    an image from a paper whose licence does not permit it; carrying on and
    storing nothing would leave the caller believing the crop is available.
    """


# ---------------------------------------------------------------------------
# Library and knowledge records
# ---------------------------------------------------------------------------


@dataclass
class LibraryEntry:
    """One paper in one reader's library.

    Metadata only, by design: ``doi``, ``title``, ``authors``, the walkthrough
    that was taught, and the reader's own notes. There is no field for the PDF
    and there is deliberately nowhere to put one.
    """

    reader_id: str
    paper_id: str
    title: str = ""
    authors: list[str] = field(default_factory=list)
    doi: Optional[str] = None
    journal: str = ""
    year: Optional[int] = None
    walkthrough: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)
    added_at: float = 0.0
    finished_at: Optional[float] = None

    @property
    def finished(self) -> bool:
        return self.finished_at is not None


@dataclass
class Concept:
    """A thing a reader can be taught once and then not again.

    ``kind`` separates the namespaces so that a technique called "heatmap" and
    a figure type called "heatmap" are not confused:

      - ``technique``   -- "flow cytometry", "CRISPR knock-in", "patch clamp"
      - ``figure_type`` -- "volcano plot", "kaplan-meier", "gating strategy"
      - ``stat``        -- "two-way ANOVA", "FDR correction"
      - ``term``        -- any other named idea the walkthrough explained

    ``name`` is normalised (lowercased, whitespace collapsed) on the way in, so
    "Flow Cytometry" and "flow  cytometry" are one concept.
    """

    kind: str
    name: str

    def __post_init__(self) -> None:
        self.kind = _norm(self.kind)
        self.name = _norm(self.name)

    @property
    def key(self) -> str:
        return f"{self.kind}:{self.name}"


@dataclass
class Exposure:
    """What a reader's history with one concept looks like."""

    concept: Concept
    times: int = 0
    papers: list[str] = field(default_factory=list)
    first_seen: float = 0.0
    last_seen: float = 0.0
    #: Set when the reader said "I didn't get this": it holds ``knows`` False
    #: however many times they have seen it, until they are taught it again.
    confused: bool = False


@dataclass
class RecallCard:
    """One spaced-repetition prompt and where it sits on the ladder."""

    reader_id: str
    paper_id: str
    card_id: str
    prompt: str
    answer: str
    span_ids: list[str] = field(default_factory=list)
    rung: int = 0
    due_on: str = ""  # ISO date
    lapses: int = 0

    @property
    def interval_days(self) -> int:
        return next_interval(self.rung)


@dataclass
class Revision:
    """The material for a 2-minute recap of a paper the reader finished.

    ``claims`` are the paper's key claims as the walkthrough stated them, each
    still carrying its span ids so the recap stays traceable. ``highlights``
    are the reader's own. ``due_cards`` are the recall prompts that have come
    round; ``cards`` is all of them.
    """

    paper_id: str
    title: str = ""
    claims: list[dict[str, Any]] = field(default_factory=list)
    highlights: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    cards: list[RecallCard] = field(default_factory=list)
    due_cards: list[RecallCard] = field(default_factory=list)

    @property
    def is_empty(self) -> bool:
        return not (self.claims or self.highlights or self.notes)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _norm(text: str) -> str:
    return " ".join(str(text).split()).lower()


def next_interval(rung: int) -> int:
    """Days until the next review for a card on this rung of the ladder."""
    if rung < 0:
        rung = 0
    if rung >= len(REVISION_INTERVALS_DAYS):
        rung = len(REVISION_INTERVALS_DAYS) - 1
    return REVISION_INTERVALS_DAYS[rung]


def _today() -> date:
    return date.today()


def _json_default(obj: Any) -> Any:
    if isinstance(obj, Enum):
        return obj.value
    if is_dataclass(obj) and not isinstance(obj, type):
        return asdict(obj)
    if isinstance(obj, (set, frozenset, tuple)):
        return list(obj)
    raise TypeError(f"cannot serialise {type(obj).__name__} for the store")


def dumps(obj: Any) -> str:
    return json.dumps(obj, default=_json_default, sort_keys=True)


def loads(text: Optional[str]) -> Any:
    return json.loads(text) if text else None


# ---------------------------------------------------------------------------
# Paper <-> JSON
# ---------------------------------------------------------------------------


def paper_to_json(paper: Paper) -> str:
    """Serialise a Paper. Text and structure only; never an image's bytes.

    ``Figure.image_path`` is kept because it is a path into our own cache
    directory, and :meth:`Store.put_panel_image` is the only thing that is
    allowed to put a file there.
    """
    return dumps(asdict(paper))


def paper_from_json(text: str) -> Paper:
    """Rebuild a Paper from :func:`paper_to_json` output."""
    raw = json.loads(text)
    return _paper_from_dict(raw)


def _span(d: dict[str, Any]) -> Span:
    return Span(
        id=d["id"],
        text=d["text"],
        section=SectionKind(d.get("section", "other")),
        figure_label=d.get("figure_label"),
    )


def _paper_from_dict(raw: dict[str, Any]) -> Paper:
    sections = [
        Section(
            kind=SectionKind(s["kind"]),
            title=s.get("title", ""),
            spans=[_span(sp) for sp in s.get("spans", [])],
        )
        for s in raw.get("sections", [])
    ]
    figures = []
    for f in raw.get("figures", []):
        panels = [
            Panel(
                label=p["label"],
                caption_span_ids=list(p.get("caption_span_ids", [])),
                body_span_ids=list(p.get("body_span_ids", [])),
                bbox=tuple(p["bbox"]) if p.get("bbox") else None,
                confidence=p.get("confidence", 0.0),
            )
            for p in f.get("panels", [])
        ]
        figures.append(
            Figure(
                label=f.get("label"),
                caption_spans=[_span(sp) for sp in f.get("caption_spans", [])],
                panels=panels,
                image_href=f.get("image_href"),
                image_path=f.get("image_path"),
                is_supplementary=f.get("is_supplementary", False),
                order_in_document=f.get("order_in_document", 0),
            )
        )
    return Paper(
        id=raw["id"],
        title=raw.get("title", ""),
        journal=raw.get("journal", ""),
        year=raw.get("year"),
        doi=raw.get("doi"),
        licence=raw.get("licence"),
        rights_tier=RightsTier(raw.get("rights_tier", "D")),
        sections=sections,
        figures=figures,
        supplementary=[
            SupplementaryItem(
                label=s["label"],
                description=s.get("description", ""),
                available=s.get("available", False),
                local_path=s.get("local_path"),
            )
            for s in raw.get("supplementary", [])
        ],
        gaps=[Gap(kind=g["kind"], detail=g["detail"]) for g in raw.get("gaps", [])],
    )


# ---------------------------------------------------------------------------
# Schema
# ---------------------------------------------------------------------------

#: Migration 0 -> 1. Each later migration is appended as its own statement
#: block and ``SCHEMA_VERSION`` is bumped; :meth:`Store.migrate` runs every
#: block whose index is above the database's recorded ``user_version``, in one
#: transaction, so a half-applied upgrade cannot be left behind.
_MIGRATION_1 = """
-- The shared analysis cache. One row per (paper, pipeline version).
-- `paper_json` is the structure; `analysis_json` is what steps 2 to 5 produced.
CREATE TABLE analysis (
    paper_id         TEXT NOT NULL,
    analysis_version TEXT NOT NULL,
    paper_json       TEXT NOT NULL,
    analysis_json    TEXT NOT NULL,
    rights_tier      TEXT NOT NULL,
    created_at       REAL NOT NULL,
    cost_cents       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (paper_id, analysis_version)
);

-- One reading per panel, cached beside the analysis it belongs to.
CREATE TABLE panel_reading (
    paper_id         TEXT NOT NULL,
    analysis_version TEXT NOT NULL,
    figure_label     TEXT NOT NULL DEFAULT '',
    panel_label      TEXT NOT NULL,
    reading_json     TEXT NOT NULL,
    created_at       REAL NOT NULL,
    PRIMARY KEY (paper_id, analysis_version, figure_label, panel_label),
    FOREIGN KEY (paper_id, analysis_version)
        REFERENCES analysis (paper_id, analysis_version) ON DELETE CASCADE
);

-- Figure/panel crops. Tier A only: see Store.put_panel_image.
CREATE TABLE panel_image (
    paper_id     TEXT NOT NULL,
    figure_label TEXT NOT NULL DEFAULT '',
    panel_label  TEXT NOT NULL,
    path         TEXT NOT NULL,
    rights_tier  TEXT NOT NULL,
    created_at   REAL NOT NULL,
    PRIMARY KEY (paper_id, figure_label, panel_label)
);

-- The reader's library. Metadata, walkthrough, notes. Never the PDF.
CREATE TABLE library (
    reader_id       TEXT NOT NULL,
    paper_id        TEXT NOT NULL,
    title           TEXT NOT NULL DEFAULT '',
    authors_json    TEXT NOT NULL DEFAULT '[]',
    doi             TEXT,
    journal         TEXT NOT NULL DEFAULT '',
    year            INTEGER,
    walkthrough_json TEXT NOT NULL DEFAULT '{}',
    notes_json      TEXT NOT NULL DEFAULT '[]',
    highlights_json TEXT NOT NULL DEFAULT '[]',
    added_at        REAL NOT NULL,
    finished_at     REAL,
    PRIMARY KEY (reader_id, paper_id)
);

-- What this reader has had explained, and how often.
CREATE TABLE exposure (
    reader_id    TEXT NOT NULL,
    concept_kind TEXT NOT NULL,
    concept_name TEXT NOT NULL,
    times        INTEGER NOT NULL DEFAULT 0,
    papers_json  TEXT NOT NULL DEFAULT '[]',
    first_seen   REAL NOT NULL,
    last_seen    REAL NOT NULL,
    confused     INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (reader_id, concept_kind, concept_name)
);

-- Spaced-repetition cards.
CREATE TABLE recall_card (
    reader_id    TEXT NOT NULL,
    paper_id     TEXT NOT NULL,
    card_id      TEXT NOT NULL,
    prompt       TEXT NOT NULL,
    answer       TEXT NOT NULL DEFAULT '',
    span_ids_json TEXT NOT NULL DEFAULT '[]',
    rung         INTEGER NOT NULL DEFAULT 0,
    due_on       TEXT NOT NULL,
    lapses       INTEGER NOT NULL DEFAULT 0,
    PRIMARY KEY (reader_id, paper_id, card_id)
);

CREATE INDEX idx_library_reader ON library (reader_id, added_at DESC);
CREATE INDEX idx_card_due ON recall_card (reader_id, due_on);
CREATE INDEX idx_analysis_paper ON analysis (paper_id);
"""

#: Index 1 is migration 0 -> 1. Append, never edit in place: a released
#: migration has already run on somebody's database.
MIGRATIONS: tuple[str, ...] = (_MIGRATION_1,)


# ---------------------------------------------------------------------------
# Store
# ---------------------------------------------------------------------------


class Store:
    """Every piece of state ReTeach Paper keeps, in one SQLite file.

    ``image_dir`` is where tier-A panel crops are written. It defaults to a
    ``figures`` directory beside the database. Nothing else writes there.

    Use as a context manager, or call :meth:`close`.
    """

    def __init__(
        self,
        path: str | Path,
        *,
        image_dir: Optional[str | Path] = None,
        analysis_version: str = ANALYSIS_VERSION,
    ) -> None:
        self.path = Path(path)
        self.analysis_version = analysis_version
        if self.path.parent and str(self.path) != ":memory:":
            self.path.parent.mkdir(parents=True, exist_ok=True)
        self.image_dir = (
            Path(image_dir)
            if image_dir is not None
            else (self.path.parent / "figures" if str(self.path) != ":memory:" else Path("figures"))
        )
        self.db = sqlite3.connect(str(self.path))
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys = ON")
        self.migrate()

    # -- lifecycle ---------------------------------------------------------

    def __enter__(self) -> "Store":
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        self.db.close()

    # -- migrations --------------------------------------------------------

    @property
    def schema_version(self) -> int:
        return int(self.db.execute("PRAGMA user_version").fetchone()[0])

    def migrate(self) -> int:
        """Bring the database up to :data:`SCHEMA_VERSION`.

        Runs every migration above the recorded version, in order, in a single
        transaction, then records the new version. Safe to call on every open:
        an up-to-date database does nothing. A database written by a *newer*
        version of the code raises rather than being downgraded, because an
        older build cannot know what the newer one added.
        """
        current = self.schema_version
        if current > SCHEMA_VERSION:
            raise RuntimeError(
                f"{self.path} was written by a newer ReTeach Paper "
                f"(schema {current}, this build understands {SCHEMA_VERSION}). "
                "Upgrade rather than running this build against it."
            )
        if current == SCHEMA_VERSION:
            return current
        with self.db:
            for index in range(current, SCHEMA_VERSION):
                self.db.executescript(MIGRATIONS[index])
            self.db.execute(f"PRAGMA user_version = {SCHEMA_VERSION}")
        return SCHEMA_VERSION

    # -- the shared analysis cache ----------------------------------------

    def put_analysis(
        self,
        paper: Paper,
        analysis: dict[str, Any],
        *,
        version: Optional[str] = None,
        cost_cents: int = 0,
    ) -> None:
        """Cache the once-per-paper analysis under (paper id, version).

        Replaces any row for the same pair, so re-running the same pipeline on
        the same paper is idempotent. Rows under *other* versions are left
        alone: they belong to a different pipeline and are not ours to delete.
        """
        version = version or self.analysis_version
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO analysis "
                "(paper_id, analysis_version, paper_json, analysis_json, "
                " rights_tier, created_at, cost_cents) VALUES (?,?,?,?,?,?,?)",
                (
                    paper.id,
                    version,
                    paper_to_json(paper),
                    dumps(analysis),
                    paper.rights_tier.value,
                    time.time(),
                    int(cost_cents),
                ),
            )

    def get_analysis(
        self, paper_id: str, *, version: Optional[str] = None
    ) -> Optional[tuple[Paper, dict[str, Any]]]:
        """The cached analysis for this paper under this pipeline version.

        None means "analyse it": either we have never seen the paper, or every
        row we hold for it was produced by a pipeline version that no longer
        exists. There is no partial-credit path, on purpose. Serving the output
        of superseded code is exactly the silent staleness this key prevents.
        """
        version = version or self.analysis_version
        row = self.db.execute(
            "SELECT paper_json, analysis_json FROM analysis "
            "WHERE paper_id = ? AND analysis_version = ?",
            (paper_id, version),
        ).fetchone()
        if row is None:
            return None
        return paper_from_json(row["paper_json"]), json.loads(row["analysis_json"])

    def has_analysis(self, paper_id: str, *, version: Optional[str] = None) -> bool:
        version = version or self.analysis_version
        return (
            self.db.execute(
                "SELECT 1 FROM analysis WHERE paper_id = ? AND analysis_version = ?",
                (paper_id, version),
            ).fetchone()
            is not None
        )

    def analysis_versions(self, paper_id: str) -> list[str]:
        """Every pipeline version we hold an analysis of this paper under."""
        return [
            r["analysis_version"]
            for r in self.db.execute(
                "SELECT analysis_version FROM analysis WHERE paper_id = ? "
                "ORDER BY created_at",
                (paper_id,),
            )
        ]

    def drop_analysis_version(self, version: str) -> int:
        """Delete every cached analysis produced by one pipeline version.

        Housekeeping, run deliberately once a version is known dead. Not called
        on a version bump: keeping the old rows costs little and lets two
        pipeline versions be compared on the same paper.
        """
        with self.db:
            cur = self.db.execute("DELETE FROM analysis WHERE analysis_version = ?", (version,))
            self.db.execute(
                "DELETE FROM panel_reading WHERE analysis_version = ?", (version,)
            )
        return cur.rowcount

    # -- panel readings ----------------------------------------------------

    def put_panel_reading(
        self,
        paper_id: str,
        figure_label: Optional[str],
        panel_label: str,
        reading: dict[str, Any],
        *,
        version: Optional[str] = None,
    ) -> None:
        """Cache one panel's deep read. Keyed by the same pipeline version."""
        version = version or self.analysis_version
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO panel_reading "
                "(paper_id, analysis_version, figure_label, panel_label, "
                " reading_json, created_at) VALUES (?,?,?,?,?,?)",
                (
                    paper_id,
                    version,
                    figure_label or "",
                    panel_label,
                    dumps(reading),
                    time.time(),
                ),
            )

    def get_panel_reading(
        self,
        paper_id: str,
        figure_label: Optional[str],
        panel_label: str,
        *,
        version: Optional[str] = None,
    ) -> Optional[dict[str, Any]]:
        version = version or self.analysis_version
        row = self.db.execute(
            "SELECT reading_json FROM panel_reading WHERE paper_id = ? AND "
            "analysis_version = ? AND figure_label = ? AND panel_label = ?",
            (paper_id, version, figure_label or "", panel_label),
        ).fetchone()
        return json.loads(row["reading_json"]) if row else None

    def panel_readings(
        self, paper_id: str, *, version: Optional[str] = None
    ) -> dict[tuple[str, str], dict[str, Any]]:
        """Every cached panel reading for this paper, keyed (figure, panel)."""
        version = version or self.analysis_version
        return {
            (r["figure_label"], r["panel_label"]): json.loads(r["reading_json"])
            for r in self.db.execute(
                "SELECT figure_label, panel_label, reading_json FROM panel_reading "
                "WHERE paper_id = ? AND analysis_version = ?",
                (paper_id, version),
            )
        }

    # -- figure crops: the rights gate ------------------------------------

    def put_panel_image(
        self,
        paper: Paper,
        figure_label: Optional[str],
        panel_label: str,
        image_bytes: bytes,
        *,
        suffix: str = ".png",
    ) -> str:
        """Cache a figure or panel crop. **Tier A only.**

        ``RightsTier.A_OPEN`` means structured full text under CC-BY, CC-BY-SA,
        CC0 or public domain: a licence that permits us to store and show a
        modified version of the published figure. Every other tier gets
        :class:`RightsError`, and nothing is written to disk.

        Tiers B, C and D are not a smaller version of this. For them the panel
        is analysed from the reader's own copy, in the reader's own session,
        and never persisted by us. The correct caller behaviour on this error
        is to carry on without a cached crop, not to retry.
        """
        if not paper.rights_tier.may_display_figures:
            raise RightsError(
                f"paper {paper.id} is rights tier {paper.rights_tier.value}"
                f" (licence {paper.licence or 'unknown'}): figure images may not"
                " be stored or displayed. Only tier A may be cached."
            )
        self.image_dir.mkdir(parents=True, exist_ok=True)
        safe = _safe_name(f"{paper.id}_{figure_label or 'fig'}_{panel_label}")
        out = self.image_dir / f"{safe}{suffix}"
        out.write_bytes(image_bytes)
        with self.db:
            self.db.execute(
                "INSERT OR REPLACE INTO panel_image "
                "(paper_id, figure_label, panel_label, path, rights_tier, created_at)"
                " VALUES (?,?,?,?,?,?)",
                (
                    paper.id,
                    figure_label or "",
                    panel_label,
                    str(out),
                    paper.rights_tier.value,
                    time.time(),
                ),
            )
        return str(out)

    def get_panel_image_path(
        self, paper_id: str, figure_label: Optional[str], panel_label: str
    ) -> Optional[str]:
        row = self.db.execute(
            "SELECT path FROM panel_image WHERE paper_id = ? AND figure_label = ?"
            " AND panel_label = ?",
            (paper_id, figure_label or "", panel_label),
        ).fetchone()
        return row["path"] if row else None

    def forget_paper_images(self, paper_id: str) -> int:
        """Delete every cached crop for a paper and its rows.

        The path back out if a licence turns out to be wrong, or a paper is
        retracted and we are asked to stop showing its figures.
        """
        rows = self.db.execute(
            "SELECT path FROM panel_image WHERE paper_id = ?", (paper_id,)
        ).fetchall()
        for r in rows:
            Path(r["path"]).unlink(missing_ok=True)
        with self.db:
            self.db.execute("DELETE FROM panel_image WHERE paper_id = ?", (paper_id,))
        return len(rows)

    # -- the reader's library ---------------------------------------------

    def add_to_library(
        self,
        reader_id: str,
        paper: Paper,
        *,
        authors: Optional[Sequence[str]] = None,
        walkthrough: Optional[dict[str, Any]] = None,
    ) -> LibraryEntry:
        """Put a paper in a reader's library. Metadata and walkthrough only.

        Note what is *not* here: no file, no bytes, no path to the PDF. The
        model has no field for it and neither does the table. If we later need
        to re-teach a paper we re-fetch it from its open source.
        """
        now = time.time()
        entry = LibraryEntry(
            reader_id=reader_id,
            paper_id=paper.id,
            title=paper.title,
            authors=list(authors or []),
            doi=paper.doi,
            journal=paper.journal,
            year=paper.year,
            walkthrough=walkthrough or {},
            added_at=now,
        )
        with self.db:
            self.db.execute(
                "INSERT OR IGNORE INTO library (reader_id, paper_id, title,"
                " authors_json, doi, journal, year, walkthrough_json, notes_json,"
                " highlights_json, added_at) VALUES (?,?,?,?,?,?,?,?,'[]','[]',?)",
                (
                    reader_id,
                    paper.id,
                    paper.title,
                    dumps(entry.authors),
                    paper.doi,
                    paper.journal,
                    paper.year,
                    dumps(entry.walkthrough),
                    now,
                ),
            )
            # An existing entry keeps its notes and highlights; only the taught
            # material is refreshed.
            if walkthrough is not None:
                self.db.execute(
                    "UPDATE library SET walkthrough_json = ?, title = ?, doi = ?,"
                    " journal = ?, year = ? WHERE reader_id = ? AND paper_id = ?",
                    (
                        dumps(walkthrough),
                        paper.title,
                        paper.doi,
                        paper.journal,
                        paper.year,
                        reader_id,
                        paper.id,
                    ),
                )
        got = self.get_library_entry(reader_id, paper.id)
        assert got is not None
        return got

    def get_library_entry(self, reader_id: str, paper_id: str) -> Optional[LibraryEntry]:
        row = self.db.execute(
            "SELECT * FROM library WHERE reader_id = ? AND paper_id = ?",
            (reader_id, paper_id),
        ).fetchone()
        return _entry_from_row(row) if row else None

    def library(self, reader_id: str) -> list[LibraryEntry]:
        """The reader's library, most recently added first."""
        return [
            _entry_from_row(r)
            for r in self.db.execute(
                "SELECT * FROM library WHERE reader_id = ? ORDER BY added_at DESC",
                (reader_id,),
            )
        ]

    def add_note(self, reader_id: str, paper_id: str, note: str) -> None:
        self._append_list(reader_id, paper_id, "notes_json", note)

    def add_highlight(self, reader_id: str, paper_id: str, highlight: str) -> None:
        """Record a passage the reader marked. It drives the recap."""
        self._append_list(reader_id, paper_id, "highlights_json", highlight)

    def _append_list(self, reader_id: str, paper_id: str, column: str, value: str) -> None:
        row = self.db.execute(
            f"SELECT {column} AS v FROM library WHERE reader_id = ? AND paper_id = ?",
            (reader_id, paper_id),
        ).fetchone()
        if row is None:
            raise KeyError(f"{paper_id} is not in {reader_id}'s library")
        items = json.loads(row["v"])
        items.append(value)
        with self.db:
            self.db.execute(
                f"UPDATE library SET {column} = ? WHERE reader_id = ? AND paper_id = ?",
                (dumps(items), reader_id, paper_id),
            )

    def mark_finished(self, reader_id: str, paper_id: str, *, when: Optional[float] = None) -> None:
        """The reader got to the end of the walkthrough.

        This is what makes a paper eligible for revision.
        """
        with self.db:
            cur = self.db.execute(
                "UPDATE library SET finished_at = ? WHERE reader_id = ? AND paper_id = ?",
                (when if when is not None else time.time(), reader_id, paper_id),
            )
        if cur.rowcount == 0:
            raise KeyError(f"{paper_id} is not in {reader_id}'s library")

    def remove_from_library(self, reader_id: str, paper_id: str) -> None:
        with self.db:
            self.db.execute(
                "DELETE FROM library WHERE reader_id = ? AND paper_id = ?",
                (reader_id, paper_id),
            )
            self.db.execute(
                "DELETE FROM recall_card WHERE reader_id = ? AND paper_id = ?",
                (reader_id, paper_id),
            )

    # -- what the reader knows --------------------------------------------

    def record_explained(
        self,
        reader_id: str,
        concepts: Iterable[Concept | tuple[str, str]],
        *,
        paper_id: str = "",
        when: Optional[float] = None,
    ) -> None:
        """Record that these concepts were explained to this reader.

        Called by the teaching layer after a walkthrough is delivered, not
        before: a concept counts when the reader has been shown it, not when we
        planned to show it.

        Repeat exposures within the *same* paper do not count twice. Seeing
        three gating strategies in one figure is one encounter with gating; the
        claim we want to be able to make is "you have met this in two separate
        papers". When ``paper_id`` is empty the exposure always counts, which
        is the case for a standalone explanation outside a walkthrough.

        An explanation also clears the ``confused`` flag: the reader said they
        did not get it, and we have now taught it again.
        """
        now = when if when is not None else time.time()
        with self.db:
            for c in concepts:
                concept = c if isinstance(c, Concept) else Concept(c[0], c[1])
                row = self.db.execute(
                    "SELECT times, papers_json FROM exposure WHERE reader_id = ?"
                    " AND concept_kind = ? AND concept_name = ?",
                    (reader_id, concept.kind, concept.name),
                ).fetchone()
                if row is None:
                    papers = [paper_id] if paper_id else []
                    self.db.execute(
                        "INSERT INTO exposure (reader_id, concept_kind, concept_name,"
                        " times, papers_json, first_seen, last_seen, confused)"
                        " VALUES (?,?,?,?,?,?,?,0)",
                        (reader_id, concept.kind, concept.name, 1, dumps(papers), now, now),
                    )
                    continue
                papers = json.loads(row["papers_json"])
                if paper_id and paper_id in papers:
                    # Same paper again: refresh recency, do not inflate the count.
                    self.db.execute(
                        "UPDATE exposure SET last_seen = ?, confused = 0"
                        " WHERE reader_id = ? AND concept_kind = ? AND concept_name = ?",
                        (now, reader_id, concept.kind, concept.name),
                    )
                    continue
                if paper_id:
                    papers.append(paper_id)
                self.db.execute(
                    "UPDATE exposure SET times = times + 1, papers_json = ?,"
                    " last_seen = ?, confused = 0 WHERE reader_id = ?"
                    " AND concept_kind = ? AND concept_name = ?",
                    (dumps(papers), now, reader_id, concept.kind, concept.name),
                )

    def record_confusion(self, reader_id: str, concept: Concept | tuple[str, str]) -> None:
        """The reader pressed "I didn't get this" on this concept.

        It sets ``knows`` back to False however many times they have seen it.
        Exposure count is not what the reader knows; it is our estimate of it,
        and the reader telling us directly outranks the estimate.
        """
        c = concept if isinstance(concept, Concept) else Concept(concept[0], concept[1])
        now = time.time()
        with self.db:
            cur = self.db.execute(
                "UPDATE exposure SET confused = 1 WHERE reader_id = ?"
                " AND concept_kind = ? AND concept_name = ?",
                (reader_id, c.kind, c.name),
            )
            if cur.rowcount == 0:
                self.db.execute(
                    "INSERT INTO exposure (reader_id, concept_kind, concept_name,"
                    " times, papers_json, first_seen, last_seen, confused)"
                    " VALUES (?,?,?,0,'[]',?,?,1)",
                    (reader_id, c.kind, c.name, now, now),
                )

    def knows(
        self,
        reader_id: str,
        concept: Concept | tuple[str, str] | str,
        *,
        times: int = DEFAULT_KNOWN_AFTER,
    ) -> bool:
        """Has this reader met this concept often enough to skip explaining it?

        The one question the teaching layer asks. A bare string is read as a
        ``technique``, which is the common case.

        False whenever the reader has said they did not get it, regardless of
        the count. False is also the answer for a concept we have never seen,
        so an unknown reader gets the full explanation: the failure mode we
        refuse is skipping an explanation someone needed.
        """
        c = _as_concept(concept)
        row = self.db.execute(
            "SELECT times, confused FROM exposure WHERE reader_id = ?"
            " AND concept_kind = ? AND concept_name = ?",
            (reader_id, c.kind, c.name),
        ).fetchone()
        if row is None or row["confused"]:
            return False
        return row["times"] >= times

    def exposure(self, reader_id: str, concept: Concept | tuple[str, str] | str) -> Exposure:
        """The full history, for the "what you already know" view."""
        c = _as_concept(concept)
        row = self.db.execute(
            "SELECT * FROM exposure WHERE reader_id = ? AND concept_kind = ?"
            " AND concept_name = ?",
            (reader_id, c.kind, c.name),
        ).fetchone()
        if row is None:
            return Exposure(concept=c)
        return Exposure(
            concept=c,
            times=row["times"],
            papers=json.loads(row["papers_json"]),
            first_seen=row["first_seen"],
            last_seen=row["last_seen"],
            confused=bool(row["confused"]),
        )

    def known_concepts(
        self, reader_id: str, *, kind: Optional[str] = None, times: int = DEFAULT_KNOWN_AFTER
    ) -> list[Concept]:
        """Everything this reader is past needing explained."""
        sql = (
            "SELECT concept_kind, concept_name FROM exposure WHERE reader_id = ?"
            " AND confused = 0 AND times >= ?"
        )
        args: list[Any] = [reader_id, times]
        if kind is not None:
            sql += " AND concept_kind = ?"
            args.append(_norm(kind))
        sql += " ORDER BY concept_kind, concept_name"
        return [Concept(r["concept_kind"], r["concept_name"]) for r in self.db.execute(sql, args)]

    def unknown_of(
        self,
        reader_id: str,
        concepts: Iterable[Concept | tuple[str, str] | str],
        *,
        times: int = DEFAULT_KNOWN_AFTER,
    ) -> list[Concept]:
        """Of the concepts this paper needs, the ones still to explain.

        This is what makes each paper faster than the last: the teaching layer
        passes everything the paper uses and gets back only the new material.
        """
        return [
            _as_concept(c) for c in concepts if not self.knows(reader_id, _as_concept(c), times=times)
        ]

    # -- revision ----------------------------------------------------------

    def schedule_cards(
        self,
        reader_id: str,
        paper_id: str,
        cards: Sequence[dict[str, Any]],
        *,
        start: Optional[date] = None,
    ) -> list[RecallCard]:
        """Create the recall prompts for a paper the reader finished.

        Each card is ``{"id", "prompt", "answer", "span_ids"}``. Cards start on
        rung 0 and come due after :data:`REVISION_INTERVALS_DAYS`\\ [0] days.
        Re-scheduling a card that already exists leaves its rung and due date
        alone, so re-teaching a paper does not reset the reader's progress.
        """
        start = start or _today()
        due = (start + timedelta(days=next_interval(0))).isoformat()
        out: list[RecallCard] = []
        with self.db:
            for c in cards:
                card_id = str(c["id"])
                self.db.execute(
                    "INSERT OR IGNORE INTO recall_card (reader_id, paper_id, card_id,"
                    " prompt, answer, span_ids_json, rung, due_on, lapses)"
                    " VALUES (?,?,?,?,?,?,0,?,0)",
                    (
                        reader_id,
                        paper_id,
                        card_id,
                        c.get("prompt", ""),
                        c.get("answer", ""),
                        dumps(list(c.get("span_ids", []))),
                        due,
                    ),
                )
                got = self._card(reader_id, paper_id, card_id)
                if got:
                    out.append(got)
        return out

    def _card(self, reader_id: str, paper_id: str, card_id: str) -> Optional[RecallCard]:
        row = self.db.execute(
            "SELECT * FROM recall_card WHERE reader_id = ? AND paper_id = ? AND card_id = ?",
            (reader_id, paper_id, card_id),
        ).fetchone()
        return _card_from_row(row) if row else None

    def review(
        self,
        reader_id: str,
        paper_id: str,
        card_id: str,
        correct: bool,
        *,
        on: Optional[date] = None,
    ) -> RecallCard:
        """Record a recall attempt and reschedule the card.

        Correct: up one rung, due after the next interval. Wrong: back to rung
        0, due tomorrow, and ``lapses`` goes up so the recap can lead with the
        things that keep slipping.
        """
        on = on or _today()
        card = self._card(reader_id, paper_id, card_id)
        if card is None:
            raise KeyError(f"no card {card_id} for {paper_id}")
        if correct:
            card.rung = min(card.rung + 1, len(REVISION_INTERVALS_DAYS) - 1)
        else:
            card.rung = 0
            card.lapses += 1
        card.due_on = (on + timedelta(days=next_interval(card.rung))).isoformat()
        with self.db:
            self.db.execute(
                "UPDATE recall_card SET rung = ?, due_on = ?, lapses = ?"
                " WHERE reader_id = ? AND paper_id = ? AND card_id = ?",
                (card.rung, card.due_on, card.lapses, reader_id, paper_id, card_id),
            )
        return card

    def due_cards(
        self, reader_id: str, *, on: Optional[date] = None, paper_id: Optional[str] = None
    ) -> list[RecallCard]:
        """Cards due on or before this date, the ones with most lapses first."""
        on = on or _today()
        sql = "SELECT * FROM recall_card WHERE reader_id = ? AND due_on <= ?"
        args: list[Any] = [reader_id, on.isoformat()]
        if paper_id:
            sql += " AND paper_id = ?"
            args.append(paper_id)
        sql += " ORDER BY lapses DESC, due_on ASC"
        return [_card_from_row(r) for r in self.db.execute(sql, args)]

    def revision(
        self,
        reader_id: str,
        paper_id: str,
        *,
        on: Optional[date] = None,
        max_claims: int = 5,
    ) -> Revision:
        """The material for a 2-minute recap of a paper the reader finished.

        The claims come from the stored walkthrough, which is the taught,
        verified text: this does not re-derive anything and so cannot introduce
        a statement the verifier never saw. Each claim keeps its span ids, so
        the recap is as traceable as the walkthrough was.

        ``max_claims`` is five because two minutes of reading is roughly that.
        A recap that lists every claim is the walkthrough again, which the
        reader has already had.

        Raises ``KeyError`` if the paper is not in the library, and returns a
        revision with ``is_empty`` True if it is there but was never finished
        and carries nothing to recap.
        """
        entry = self.get_library_entry(reader_id, paper_id)
        if entry is None:
            raise KeyError(f"{paper_id} is not in {reader_id}'s library")
        claims = _claims_from_walkthrough(entry.walkthrough, max_claims)
        cards = [
            _card_from_row(r)
            for r in self.db.execute(
                "SELECT * FROM recall_card WHERE reader_id = ? AND paper_id = ?"
                " ORDER BY rung, card_id",
                (reader_id, paper_id),
            )
        ]
        on = on or _today()
        return Revision(
            paper_id=paper_id,
            title=entry.title,
            claims=claims,
            highlights=list(entry.highlights),
            notes=list(entry.notes),
            cards=cards,
            due_cards=[c for c in cards if c.due_on <= on.isoformat()],
        )

    def papers_to_revise(self, reader_id: str, *, on: Optional[date] = None) -> list[str]:
        """Finished papers with at least one card due."""
        on = on or _today()
        return [
            r["paper_id"]
            for r in self.db.execute(
                "SELECT DISTINCT c.paper_id FROM recall_card c"
                " JOIN library l ON l.reader_id = c.reader_id AND l.paper_id = c.paper_id"
                " WHERE c.reader_id = ? AND c.due_on <= ? AND l.finished_at IS NOT NULL"
                " ORDER BY c.paper_id",
                (reader_id, on.isoformat()),
            )
        ]


# ---------------------------------------------------------------------------
# Row mapping
# ---------------------------------------------------------------------------


def _as_concept(concept: Concept | tuple[str, str] | str) -> Concept:
    if isinstance(concept, Concept):
        return concept
    if isinstance(concept, str):
        return Concept("technique", concept)
    return Concept(concept[0], concept[1])


def _safe_name(text: str) -> str:
    return "".join(ch if ch.isalnum() or ch in "-_." else "_" for ch in text)[:120]


def _entry_from_row(row: sqlite3.Row) -> LibraryEntry:
    return LibraryEntry(
        reader_id=row["reader_id"],
        paper_id=row["paper_id"],
        title=row["title"],
        authors=json.loads(row["authors_json"]),
        doi=row["doi"],
        journal=row["journal"],
        year=row["year"],
        walkthrough=json.loads(row["walkthrough_json"]),
        notes=json.loads(row["notes_json"]),
        highlights=json.loads(row["highlights_json"]),
        added_at=row["added_at"],
        finished_at=row["finished_at"],
    )


def _card_from_row(row: sqlite3.Row) -> RecallCard:
    return RecallCard(
        reader_id=row["reader_id"],
        paper_id=row["paper_id"],
        card_id=row["card_id"],
        prompt=row["prompt"],
        answer=row["answer"],
        span_ids=json.loads(row["span_ids_json"]),
        rung=row["rung"],
        due_on=row["due_on"],
        lapses=row["lapses"],
    )


def _claims_from_walkthrough(walkthrough: dict[str, Any], limit: int) -> list[dict[str, Any]]:
    """Pull the key claims out of a stored walkthrough.

    Accepts either a top-level ``claims`` list or the step structure the
    pipeline produces (``steps`` each with a ``claim``). Anything without text
    is skipped rather than shown as an empty line.
    """
    claims: list[dict[str, Any]] = []
    for c in walkthrough.get("claims", []) or []:
        if isinstance(c, dict) and c.get("text"):
            claims.append({"text": c["text"], "span_ids": list(c.get("span_ids", []))})
        elif isinstance(c, str) and c.strip():
            claims.append({"text": c, "span_ids": []})
    for step in walkthrough.get("steps", []) or []:
        if not isinstance(step, dict):
            continue
        text = step.get("claim") or step.get("takeaway") or ""
        if text:
            claims.append(
                {
                    "text": text,
                    "span_ids": list(step.get("span_ids", [])),
                    "step": step.get("title") or step.get("id"),
                }
            )
    return claims[:limit]
