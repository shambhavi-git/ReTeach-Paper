# Step map and coverage: PMC10689238

The full walkthrough plan for *A brainstem circuit for phonation and volume control in mice* (Nat Neurosci 2023, CC-BY 4.0). [Step 3 is written out in full](WALKTHROUGH.md) as the gold standard.

## Triage (shown before the walkthrough)

- **Question:** which neurons in the brain make a mammal produce sound, and set how loud it is?
- **Why it matters:** phonation underlies all vocal communication, and the brain circuit for it was poorly mapped.
- **Approach:** find candidate neurons by their activity, then remove them, then activate them, then trace what they connect to.
- **Finding:** about 160 Nts neurons in the brainstem region RAm are necessary and sufficient for vocalisation, and set its volume.
- **Strength of evidence:** strong. Both loss-of-function and gain-of-function, with a behavioural specificity control, muscle recordings and anatomy. Caveats: male mice only, n = 3–9 per experiment, permanent ablation.

## The argument, as steps

Each step is one claim, not one figure. 7 steps cover 6 main figures, 6 Extended Data figures and 2 videos.

| Step | Claim | Main figure | Panels | Supplements needed | Figure types |
|---|---|---|---|---|---|
| 0 | Background: how the brain is wired for vocalisation | Extended Data Fig. 1 | 1 | — | schematic |
| 1 | RAm contains a distinct group of Nts neurons | Fig. 1a–b | 2 | — | microscopy, bar |
| 2 | They switch on exactly when a mouse vocalises, as adult and as newborn | Fig. 1c–n | 12 | Extended Data Fig. 2 (input from PAG) | microscopy, bar, design schematic |
| **3** | **Removing them abolishes vocalisation, and nothing else** | **Fig. 2a–h** | **8** | **Extended Data Fig. 3 (ablation worked and was selective), Videos 1–2** | **schematic, timeline, paired plot, bar, sonogram** |
| 4 | Activating them produces sound on demand | Fig. 3a–d | 4 | Extended Data Fig. 4 (expression, breathing, heart rate), Extended Data Fig. 5 (awake mice) | sonogram, airflow traces |
| 5 | Their activity level sets the volume, not the pitch | Fig. 3e–j | 6 | Extended Data Fig. 6 (extra quantification) | line plots per mouse, histograms |
| 6 | They drive the laryngeal and expiratory muscles directly | Fig. 4a–d | 4 | — | EMG traces, regression |
| 7 | They project to every motor pool phonation needs | Fig. 5a–i, Fig. 6 | 9 + 1 | — | microscopy, tracing, quantification, summary schematic |

## Coverage map for the whole paper

| | Count | Covered |
|---|---|---|
| Main figure panels | 46 | 46 |
| Extended Data figures | 6 | 6, each tied to the step that needs it |
| Supplementary videos | 2 | 2 |
| Source Data files | 10 | Listed; not fetched |

**Honest gaps, shown to the reader:**
- The **Results prose is not in the open version.** Only the headings survive; the captions were deposited in their place. Steps are built from captions, methods, figures and the abstract.
- **Source Data files** are listed but not retrieved, so exact values come from captions and text; values read off plots are marked ≈.
- **No colour scale** on the sonograms in Fig. 2g–h and Fig. 3.

## What we learned building this by hand

Notes for stage 1, the pipeline.

1. **The first figure element has no label.** It is Extended Data Fig. 1, the anatomy schematic, and it comes *first* in the XML. A pipeline that numbers figures by their order in the document would shift every figure by one. Match on the label, and handle unlabelled figures explicitly. (17% of neuroscience papers have one.)
2. **Extended Data figures are interleaved with main figures** in the XML, in the order 1, ED1, ED2, 2, ED3, 3… Reading order is not XML order.
3. **The missing-Results case is detectable:** section headings exist, but the paragraphs under them are duplicated caption text. A simple check (does Results paragraph text match a caption?) catches it. This must be detected, not silently worked around.
4. **Critical facts were only in the image.** `Nts^Cre male` is printed in panel a and appears nowhere in the text. A caption-only pipeline would miss that the entire experiment is male-only. This is the strongest possible argument for the vision pass.
5. **The image also carried the interpretation.** That control-group lines trend *upward* while ablated lines collapse is visible only by looking. The caption says "trend toward increase", which is much weaker than what the panel shows.
6. **Panels c/d and e/f are the same data shown twice.** Telling the reader so prevents double-counting the evidence. Detecting this needs reasoning over panels, not per-panel reads.
7. **One step naturally covers 8–12 panels.** Steps are claims, not figures. A paper with 46 panels becomes 7–8 steps, which matches the "simpler, not longer" rule.
8. **The supplement dependency was real and specific.** Extended Data Fig. 3 is not background; without it the whole claim could be explained by accidental damage to motor neurons. The pipeline must find these dependencies through the captions' cross-references and through what the claim logically needs.
9. **The abbreviation load is heavy but tractable:** RAm, PAG, Nts, AAV, FLEX, Casp3, GFP, smFISH, Sp5, Amb, nXII, MoV, VRC, CT, EO, EMG, CTB. Some are expanded in captions, many are not. Virus names (`AAV-FLEX-Casp3`) need to be parsed as structured strings, not looked up as words.
10. **The figure image is good enough to read at the delivered resolution** for this paper, because Nature deposits large images. For journals that don't, rendering from the PDF at 300 dpi is required.
