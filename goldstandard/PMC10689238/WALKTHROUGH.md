# Gold standard walkthrough — Step 3 of 7

> **Stage 0 deliverable.** This is a hand-made example of what ReTeach Paper should produce, written to fix the format and the quality bar before any pipeline is built. It covers one step in full depth. The other steps are outlined in [STEP_MAP.md](STEP_MAP.md).
>
> **Paper:** Park, Veerakumar et al., *A brainstem circuit for phonation and volume control in mice*, Nature Neuroscience 2023. DOI [10.1038/s41593-023-01478-2](https://doi.org/10.1038/s41593-023-01478-2). PMC10689238. **CC-BY 4.0**, so we may show and annotate the figures.
>
> **Reader profile for this version:** a PhD student in biology who is not a neuroscientist. Plain language, analogies allowed, no assumed neuroanatomy.

---

## 🛑 Correction: this document's premise was wrong

**This walkthrough was written from a false premise and has not yet been rebuilt. Do not rely on it as a finished example.**

It originally opened by stating that the paper's Results text was missing from the open version, and that everything below was therefore built from captions and methods alone. **That was wrong.** The claim came from a hand-written extraction script that silently dropped the text. The real reader finds **11,352 characters of Results prose**, with only 28% caption overlap.

What this means:
- The analysis below was done **without reading the paper's own Results text**, so it may be missing the authors' stated reasoning and caveats.
- The original warning also carried a fabricated statistic ("the body text is 3,266 words"), which is exactly the false precision this tool exists to prevent.
- **What is genuinely missing from the open version is the Introduction**, not the Results.

This file stays in the repository as written, with this banner, because the error is more instructive than a quiet fix. See [../reviews/](../reviews/) for the reviews that caught it and [../README.md](../README.md) for what it changed.

---

## Where you are in the argument

| Step | Question | Status |
|---|---|---|
| 1 | Which brain region controls vocalisation, and what is in it? | done |
| 2 | Are Nts neurons switched on when a mouse actually vocalises? | done |
| **3** | **If you remove these neurons, does the mouse stop vocalising?** | **you are here** |
| 4 | If you switch them on, does the mouse make sound on demand? | next |
| 5 | Do they control volume specifically? | |
| 6 | Which muscles do they drive? | |
| 7 | Where do they send their output? | |

**The question this step answers:** steps 1 and 2 showed that about 160 Nts neurons in a brainstem region called RAm light up when a mouse vocalises. But switching on during a behaviour doesn't prove a neuron causes it. Plenty of neurons are active during an action without being required for it. **So: are these neurons necessary?**

The standard way to answer that is to remove them and see what breaks.

---

## What you need to know first

Four things, and only four.

**1. Mice "talk" above human hearing.** Mouse calls sit at 50–100 kHz. Humans hear up to about 20 kHz. So a vocalising mouse sounds almost silent to us, and the sound has to be *displayed* to be seen at all. That's what panels g and h do.

**2. A "syllable" is one call.** It's the unit being counted in panels c and d. An automatic detector finds them in the recording; the rules are in the Methods.

**3. Cre-dependent targeting, the genetic address system.** The researchers need to kill *only* Nts neurons, not their neighbours. Two parts:
- The mice are `Nts-Cre`: every Nts neuron, and only those, makes an enzyme called Cre.
- The injected virus carries a gene that is installed backwards, labelled **FLEX** or **DIO**. It only flips the right way round in a cell that has Cre.

Think of Cre as a key held only by Nts neurons, and FLEX as a lock. The virus goes into many cells, but only Nts neurons can open it.

**4. Caspase ablation kills the cell permanently.** `AAV-FLEX-Casp3` delivers an enzyme that triggers the cell's own self-destruct programme. Two consequences to carry forward:
- It takes weeks, which is why the second test is 28 days later.
- It is permanent, unlike methods that silence a neuron for minutes. That matters for interpretation, and we come back to it at the end.

---

## What they did

In one line: **kill the Nts neurons in RAm, then test whether the mouse still calls to a female.**

```
Day −1        Day 0                                      Day 28
   │            │                                          │
Record       Inject virus into RAm, both sides          Record
5 min with   ├── AAV-FLEX-GFP   → control group (n=7)   5 min with
a female     └── AAV-FLEX-Casp3 → ablation group (n=7)  a female
   │                                                       │
   └────────────── same mouse, measured twice ─────────────┘
```

Two design choices are doing a lot of work here:

- **Each mouse is its own control** (measured before and after). This removes the problem that some mice are simply chattier than others.
- **The control group has the same surgery and the same virus system,** just with a harmless green protein (GFP) instead of the killer enzyme. So anything caused by the surgery itself, or the 28-day wait, happens to both groups.

---

## The figure, taught

![Figure 2](41593_2023_1478_Fig2_HTML.jpg)

*Figure 2 from the paper (CC-BY 4.0). Panel-by-panel reading below.*

### Panels a–b: the design
`AAV-FLEX-GFP` or `AAV-FLEX-Casp3` is injected into RAm, marked on a side view of the mouse brain. Panel b is the timeline above.

> **Only in the image:** the label under the brain reads `Nts^Cre male`. **Every mouse in this experiment is male.** This is not stated in the caption or anywhere in the open text. It matters, because the behaviour being tested is a male calling to a female, and the result cannot be assumed to hold for females.

### Panels c and e: before-and-after, one line per mouse
These are the heart of the experiment. **Read the lines, not the dots.** Each line is one mouse, measured before and after.

**Panel c, syllables produced:**
- ① *Left (GFP control):* lines mostly go **up** between Pre and Post. Marked NS, not significant (P = 0.053). The caption suggests these mice called more because they were alone for 28 days and were therefore keener.
- ② *Right (Casp3, ablation):* **every single line falls to near zero.** P = 0.018. Pre-ablation values run from about 100 to 600 syllables; afterwards they are all at the bottom of the axis.

> **Worth noticing, and not in the caption:** the control group drifts *upward*. So the ablated mice are being compared against a rising baseline, which makes the collapse more striking, not less. A reader who only reads "control: no change" misses this.

**Panel e, social interaction time: the control that makes the result mean something.**
- ③ Both groups, no change, both NS.

This is the panel that separates two very different explanations:

| If social interaction had also dropped | It actually stayed flat |
|---|---|
| The mouse might just be sick, sluggish or uninterested | The mouse still approaches and follows the female normally |
| The claim "these neurons control vocalisation" would collapse | **It simply cannot call** |

For any experiment that removes something, this kind of control is the difference between a real finding and an artefact. It deserves as much of your attention as the headline result.

### Panels d and f: the same data, shown a second way
- ④ Panel d: total syllables after treatment, GFP about 620 versus Casp3 near zero (P = 0.0014, n = 7 per group).
- ⑤ Panel f: social interaction time, 138 s versus 160 s, NS (P = 0.4).

> **Don't double-count.** Panel d is the *same measurements* as panel c's "Post" points, redrawn as group averages. It is one result shown twice, not two independent results. Same for e and f.

### Panels g and h: the sound itself
These are **sonograms** (also called spectrograms). Time runs left to right, frequency runs bottom to top, and colour shows loudness at each frequency.

- ⑥ **Panel g (control):** the pink and blue marks between **50 and 100 kHz** are the calls. Each streak is one syllable.
- ⑦ **Panel h (ablated):** that band is **empty**. No calls.
- ⑧ **In both panels**, there is scattered blue below 20 kHz. That is **cage and movement noise, not calls.** The caption says so.

> **This matters:** the ablated mouse still makes noise. Panel h is not a failed recording or a dead microphone, which is exactly what it looks like if you don't know what to look for. It is a mouse that moves around normally and cannot call.
>
> **The tool could not check one thing:** panels g and h have no colour scale, so we cannot tell you what a given colour means in absolute terms. Only the pattern is interpretable.

---

## What this step shows, and what it doesn't

**Shows:**
- Removing RAm Nts neurons **abolishes** social calls: every ablated mouse went to near zero.
- The effect is **specific to vocalisation**: social behaviour was untouched.
- This is **necessity**. Without these neurons, no calling.

**Numbers:** n = 7 mice per group. **n counts animals here**, which is the right unit, since each mouse is measured once per session. Statistics: paired two-tailed t-test for Pre versus Post, unpaired for GFP versus Casp3.

**Doesn't show, and a careful reader should hold these in mind:**

1. **Necessary is not sufficient.** This says nothing about whether activating these neurons *produces* sound. That is step 4.
2. **Permanent removal over 28 days.** The neurons were killed and the test came four weeks later. So this cannot separate "these neurons produce calls moment to moment" from "the circuit degenerated or rewired over four weeks". A method that silences neurons for minutes would settle it. *(The paper's later optogenetic experiments do address this, by acting on a timescale of milliseconds.)*
3. **Male mice only.** Visible only in the figure image.
4. **n = 7 per group.** Small by general standards, though normal for this kind of work, and the effect is near total rather than marginal.
5. **Did the ablation hit only the intended cells?** This panel does not show it. The evidence is in **Extended Data Fig. 3**, which we cover below.

---

## Supplementary material this step depends on

**Extended Data Fig. 3** is required for the claim, not optional:
- Panels a–c: Nts neurons in RAm are gone in Casp3 mice, while the neighbouring region Sp5 is untouched (868 neurons counted across 4 mice per group).
- Panels d–e: nearby motor neurons in Amb survive. Without this, the result could simply mean "we damaged the motor neurons that move the larynx", which would be a far less interesting finding.

**Supplementary Videos 1 and 2** show both groups behaving normally toward the female, supporting panel e.

**Source Data Fig. 2** contains the numbers behind these panels. *(Note: in our testing, Europe PMC's API delivered supplementary files for only about 2% of papers. This paper's are listed; we did not fetch them.)*

---

## In one sentence

Kill the ~160 Nts neurons in RAm, and a male mouse approaches a female normally but makes no calls at all, so these neurons are **necessary** for vocalisation.

**→ Next step:** necessity is only half an argument. Step 4 asks the other half: switch these neurons on, and does sound come out?

---

## Coverage for this step

| Item | Status |
|---|---|
| Fig. 2 panels a–h | ✅ 8 of 8 explained |
| Extended Data Fig. 3 | ⚠ **caption read, figure not seen.** We know from its caption that ablation was selective and 868 neurons were counted across 4 mice per group. We did not see the image, and we did not report the percentage of neurons remaining, which the caption says is in panel c. |
| Supplementary Videos 1–2 | ⚠ **named, not watched.** |
| Source Data Fig. 2 | ⚠ listed in the paper, not retrieved |
| Colour scale for g, h | ⚠ **narrower than first stated.** There is no colour bar, so absolute values cannot be read. The caption *does* give the direction: warmer colours mean louder. The original "not interpretable" was an overstatement, and contradicted this walkthrough's own correct reading of the panel. |
| Results prose for this section | ✅ **present after all.** The original claim that it was missing was false; see the banner at the top. |
| Statistical scrutiny | ⚠ **incomplete.** No check of multiple-comparison correction across the four tests, of whether a t-test suits count data with a floor at zero, of blinding, of exclusions, or of regression to the mean. A reviewer would raise all five. |

---

## Sources for every claim above

| Claim | Source |
|---|---|
| ~160 Nts neurons; necessary and sufficient; controls volume | Abstract |
| Design, timeline, groups, n = 7 | Fig. 2 caption, panels a–b |
| P = 0.018 (Casp3 Pre/Post), P = 0.053 (GFP), P = 0.0014 (d), P = 0.4 (f) | Fig. 2 caption |
| Control-group upward trend attributed to 28-day isolation | Fig. 2 caption |
| Calls are >20 kHz; sounds <20 kHz are movement noise | Fig. 2 caption, panels g–h |
| `Nts^Cre male` | **Read from the figure image, panel a.** Not in any text |
| Every ablated mouse falls to near zero | **Read from the figure image, panel c right** |
| Control lines trend upward | **Read from the figure image, panel c left** |
| No colour scale on g, h | **Observed absent in the figure image** |
| Ablation efficiency; Sp5 and Amb spared | Extended Data Fig. 3 caption |
| Both groups behave normally toward the female | Supplementary Videos 1–2 descriptions |
| Casp3 kills over weeks; FLEX requires Cre | Background knowledge, flagged as such in "What you need to know first" |

Approximate values (about 620 syllables, 138 s, 160 s) are read from the bar heights in the image and marked as approximate. Exact values are in Source Data Fig. 2, which we did not fetch.
