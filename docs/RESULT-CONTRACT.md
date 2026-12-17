# Result contract: engine → web page

One JSON object per (paper, reader profile). Produced by `reteach.engine.run_pdf`, stored by the web app, drawn by `web/static`. Version 2.

## Rules the shape enforces

- **Every sentence a reader sees cites fact ids.** A fact is something we read from the paper (or the figure image, or our labelled assessment) and that passed the verifier. No free text reaches the page.
- **Ids are opaque and stable.** Figure keys: `F2` (main), `ED2` (Extended Data), `S3` (supplementary), `U4` (unlabelled, 4th in document). Panel ids: `F2:c`; a figure taught whole is `F2:*`. Never match by letter.
- **Coverage comes from the plan.** Every panel id in `figures[].panels` has exactly one entry in `walkthrough.coverage`.

## Top level

```json
{
  "version": 2,
  "paper_id": "9f2c…",               // sha256 of the PDF, shortened
  "status": "done | partial | blocked | failed | working",   // working: a snapshot while the run continues
  "profile": "undergraduate | phd | expert",
  "seconds": 1234.5,
  "paper":   { … },
  "figures": [ … ],
  "spans":   { "s12": {"text": "…", "section": "results"} },   // only spans cited by facts
  "facts":   { "f7": Fact },
  "analysis": { … },
  "walkthrough": { … },
  "problems": ["…"],                  // shown to the reader, never hidden
  "usage": {"calls": 0, "cached_calls": 0, "input_tokens": 0, "output_tokens": 0}
}
```

## paper

```json
{"id", "title", "journal", "year", "doi", "authors": [["Family","Given"]], "licence",
 "rights_tier": "A|B|C|D", "may_display_figures": true,
 "sections": [{"kind": "results", "title": "Results", "chars": 18216}],
 "gaps": [{"kind": "missing_narrative", "detail": "…"}],
 "supplementary": [{"label": "S1 Fig", "description": "…", "available": false}]}
```

## figures[]

```json
{"key": "F2", "label": "Figure 2", "supplementary": false, "caption": "…",
 "region": {"page": 4, "rect": [x0, y0, x1, y1], "found_graphics": true} | null,   // PDF points, 0-based page
 "panels": [{"id": "F2:a", "label": "a", "caption": "…", "box": [x0, y0, x1, y1] | null}]}  // box: fractions of the region
```

The browser renders `region` from the reader's own copy of the PDF (pdf.js); the server never stores or serves figure images.

## Fact

```json
{"id": "f7", "text": "Lysosomal currents rose on illumination.",
 "evidence": "caption | body | methods | image | supplement | assessment | background",
 "label": "figure caption",            // what the reader is shown
 "span_ids": ["s88"], "quote": "verbatim words from the span" | null,
 "approximate": false,                 // true for values read off a plot
 "about": "F2:a | claim:c1 | paper",
 "field": "shows | variable | direction | n | statistics | conditions | caption | design | caveat | claim | term | triage"}
```

## analysis

```json
{"claims": [{"id": "c1", "question": "…", "statement": ["f3"], "panel_ids": ["F1:a","F1:b"],
             "carrying_panel_ids": ["F1:b"], "design": ["f20"], "caveats": ["f31"]}],
 "panels": {"F1:a": {"status": "read | refused | failed | caption_only",
                     "reason": "…", "facts": ["f4","f5"], "claim_id": "c1" | null}},
 "terms": [{"term": "LAMP1", "long": "lysosome-associated membrane protein 1", "facts": ["f40"]}],
 "dropped": [{"text": "…", "problem": "numbers not found in the cited source: 7", "about": "F2:c"}]}
```

## walkthrough

A `Sentence` is `{"text": "…", "facts": ["f3"], "evidence": "caption", "label": "figure caption", "approximate": false}`.

```json
{"profile": "phd",
 "triage": {"what": [Sentence], "why": [Sentence], "how": [Sentence]},
 "need_to_know": [{"term": "…", "explanation": [Sentence]}],
 "steps": [{
    "number": 1, "total": 5, "claim_id": "c1",
    "question": "…",
    "status": "taught | facts_only | preview",  // facts_only: prose failed checks, verified facts shown plainly; preview: the caption verbatim, teaching not written yet
    "why_it_follows": [Sentence],
    "design": [Sentence],
    "figures": [{"key": "F1",
                 "callouts": [{"n": 1, "panel_id": "F1:a", "look": [Sentence]}]}],
    "shows": [Sentence],
    "n_and_stats": [Sentence],
    "caveats": [Sentence],
    "in_one_sentence": [Sentence],
    "problems": ["…"]}],
 "coverage": [{"panel_id": "F1:a", "status": "explained | read_not_taught | refused | failed | not_in_any_claim | caption_only",
               "step": 1 | null, "reason": "…"}],
 "assessment": [Sentence],
 "markdown": "…"}                            // the same walkthrough as plain text, for export
```


## Snapshots while a paper is being read (`status: "working"`)

The worker stores a snapshot under the same key as the final result, so the page shows something within seconds:

- **About 3 s after upload:** one `preview` step per figure. Each panel callout is that panel's caption, verbatim, labelled `figure caption`. No model is involved, so nothing in it is explanation.
- **After each taught step:** the taught steps come first, then previews for figures no taught step has reached yet. `walkthrough.taught` and `walkthrough.planned` give the count.
- `coverage`, `triage`, `assessment` and `markdown` stay empty until the final result. A snapshot is never used as the base for re-teaching another profile (`WebDB.any_result` skips it).
- The final result replaces the snapshot. If the server stops mid-run, the paper becomes `needs_upload` and the page ignores the stale snapshot.
