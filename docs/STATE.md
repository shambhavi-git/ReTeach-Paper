# Where this project stands

**Last updated: 2026-12-04.** Read this first after any break or account switch. [CLAUDE.md](../CLAUDE.md) has the product rules; this file has the current state and the next actions.

## One line

The tool is **built and pushed**. 15,242 lines, 759 passing tests, 33 commits on [shambhavi-git/ReTeach-Paper](https://github.com/shambhavi-git/ReTeach-Paper). It has **never made a real model call**, so its real output and real cost are both unknown.

## What works today, with no API key

```
python -E -P -c "import sys; sys.path.insert(0,'src'); from reteach.cli import main; main(['plan','research/neurobiology/raw/xml/PMC10689238.xml'])"
```
Prints the paper's rights tier, 75 assembled panel tasks, and its own gaps. No network, no key, no model.

`reteach check` and `reteach plan` work fully offline. `reteach teach` needs a key.

## The eleven parts, all built

| Module | What it does | Measured |
|---|---|---|
| `jats.py` | Publisher XML → structured Paper | 1,210 papers, 0 parse failures |
| `captions.py` | Splits a caption into per-panel fragments | 90.5% correct over 8,702 figures |
| `glyphs.py` + `panels.py` | Finds panel letters in the image | 100% correct on the 27 of 40 it accepts |
| `sanity.py` | Catches silent extraction failures | 7.4% of 1,210 papers fail |
| `verify.py` | Drops anything untraceable | caught 4 of 4 known-bad claims |
| `pipeline.py` | Assembles everything a panel read needs | 75 and 85 panels on the two gold papers |
| `analysis.py` | Argument map + panel reading | refuses a panel with no text context |
| `teach.py` | Writes the walkthrough | caught 2 undefined terms in our own published file |
| `review.py` | The reviewer's eye | found the PI's listed omissions on both papers |
| `ask.py` | Q&A, re-explain, comprehension checks | the PI's false-premise trap is a passing test |
| `provenance.py` | Retractions, PubPeer, citations | a total outage can never read as clean |
| `protocol.py` | Follows "as described previously" chains | 40 refs parsed, 3 shortcuts found |
| `cards.py` | Evidence cards, BibTeX/RIS/Zotero | drops invented numbers, restores lost scope |
| `store.py` | Cache, library, what the reader knows | cannot structurally store a PDF |
| `llm.py` | Model client, routing, caching, cost | 100 tests, no key needed |
| `fetch.py` + `cli.py` | Getting papers in; the command line | rejects HTML error pages before writing |

## The two things that have never been done

### 1. A costed real run
Nobody has spent a cent. Needs an Anthropic API key with credit (no free tier; $5 minimum).

What it would answer:
- **Is the output any good?** Compare against [goldstandard/PMC10689238/WALKTHROUGH.md](../goldstandard/PMC10689238/WALKTHROUGH.md), which was written by hand.
- **What does a paper really cost?** Our $1.2–1.7 estimate may be ~30% low, because models from 4.7 onward produce more tokens for the same text. That number drives every figure in [DEPLOYMENT.md](DEPLOYMENT.md).
- **What breaks with a real model?** Fake clients always return well-formed answers.

Best test: a paper **neither of us has seen**, so the result cannot have been unconsciously tuned for.

### 2. The independent expert gate
Prof. Restrepo (the PI reviewer) will read a rebuilt walkthrough, but only after an independent subfield expert has checked it first, with error counts recorded. In her words: *"I should be the second expert reader, not the first. If I am the first, the gate has not been tested."*

## Hosting

**Decided: not Vercel, not serverless.** A paper analysis takes minutes (75 separate panel reads). Vercel Hobby caps at 300 s, Cloudflare Workers free allows 10 ms of CPU, PythonAnywhere free allows 100 CPU seconds. All would time out.

**The plan:** one always-on small machine.
- Backend: Fly.io ~$7/month (1 GB) or Hetzner €5.99/month, with SQLite on its disk
- Front end: Cloudflare Pages, free
- Backups: Cloudflare R2, free at this size

Full analysis with sources in [DEPLOYMENT.md](DEPLOYMENT.md).

**Monthly cost:** ~$50 at 10 users, ~$400 at 100, ~$3,000 at 1,000. **The model bill is 95%+ of it at every scale**; hosting is nearly free.

**How it stays free for users** (not yet decided):
1. Apply for **Anthropic AI for Science credits** (reportedly up to $50k) — do this regardless
2. **Bring your own key**: users paste their own, the tool costs you ~$7/month and can never bankrupt you
3. **Pre-analyse popular papers**: ~$750 covers the 500 most-read papers in neuroscience, free for everyone forever
4. University or library hosting

Recommended: 2 + 3 now, apply for 1 in parallel.

## The name

**"ReTeach Paper" is failing** and should change. "ReTeach" alone belongs to three education companies (Berlin, reteach.app, reteach.org.uk).

Checked on 2026-12-04, all with .com taken: tracepaper, stepwise, walkthru, groundwork, sourced, figurewise, papertrace, readtrace, panelled.

**The naming insight worth keeping:** the tool's distinguishing feature is not teaching. It is that **it shows its sources and refuses to invent**. Both the PhD and PI reviewers said the provenance table was the best thing in it. A name about trust or evidence may fit better than one about teaching.

Unresolved. Needs a proper search, the way Pocket PI was checked.

## Decisions that must not be re-litigated

- **Not a RAG system.** No embeddings, no vector store, no retrieval. It is a verifying compiler: structured extraction, constrained analysis, and a verifier that drops what it cannot trace. The moat is the structure extracted and the claims refused, not retrieval quality.
- **Analyse once, share across readers.** This is the economics of the whole product and the reason teaching must depend only on the analysis, never on the Paper.
- **Legal sources only.** No Sci-Hub.
- **Only tier A (CC-BY/CC0/SA) figures may be stored.** Everything else renders from the reader's own copy.
- **Video walkthroughs: parked, deliberately.** A video cannot carry a correction banner. See [USP.md](USP.md).
- **Integration with deep-research tools: challenged, not adopted.** Those tools want structured facts, not teaching, and the economics invert (they would read 200 papers nobody re-reads). The open question first: does panel-level analysis find things a frontier model reading plain text misses? Testable cheaply on the two gold papers.

## Known gaps, honestly

- `ask.py`'s context retrieval is crude (word overlap) and will need replacing before a full 40-page paper.
- `review.py`'s statistical critique is regex-driven, so it catches absences well and stated-in-prose design errors poorly.
- No `pyproject.toml`, so `reteach` is not yet an installed command.
- The caption parser invents labels on two known figures (9 labels for a 6-panel figure).
- Upscaling images **hurts** panel detection (85% at 2× vs 90% native). The 300 dpi premise needs testing with real PDF renders, not resizes.
- **Stage 0 has not formally passed its gate.** Work proceeded past it. The PI was right to flag this.

## If you are picking this up cold

1. Read [CLAUDE.md](../CLAUDE.md), then this file.
2. `python -m pytest tests -q` should show 759 passing.
3. The next useful action is the costed real run, which needs a key.
4. [goldstandard/reviews/README.md](../goldstandard/reviews/README.md) is the most valuable document in the repo: three readers testing comprehension, not opinion.
