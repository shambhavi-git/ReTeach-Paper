# Gold standard — Step 3 of 7 (rebuilt)

> **Paper:** Park, Veerakumar et al., *A brainstem circuit for phonation and volume control in mice*, Nature Neuroscience 2023. DOI [10.1038/s41593-023-01478-2](https://doi.org/10.1038/s41593-023-01478-2). PMC10689238. **CC-BY 4.0**, so figures may be shown and annotated.
>
> **Reader profile:** a PhD student in biology who is not a neuroscientist. Plain language, analogies allowed, no assumed neuroanatomy.
>
> **Rebuild note (2026-12-02).** The first version of this file opened by stating the paper's Results text was missing. That was false: a parser bug was silently truncating sections. This version is built from the **full text** — 36,198 characters of Results and 14,264 of Methods — and all 8 extraction checks pass. Three readers (an undergraduate, a PhD student and a PI) reviewed the first version; their findings are in [../reviews/](../reviews/) and are incorporated throughout.

---

## Where you are in the argument

| Step | Question | Status |
|---|---|---|
| 1 | Which brainstem region controls vocalisation, and what is in it? | done |
| 2 | Are Nts neurons switched on when a mouse actually vocalises? | done |
| **3** | **If you remove these neurons, does the mouse stop vocalising?** | **you are here** |
| 4 | If you switch them on, does the mouse make sound on demand? | next |
| 5 | Do they control volume specifically? | |
| 6 | Which muscles do they drive? | |
| 7 | Where do they send their output? | |

**The question this step answers.** Steps 1 and 2 showed that about 160 Nts neurons in a brainstem region called RAm switch on when a mouse vocalises. But switching on during a behaviour doesn't prove a neuron causes it. Plenty of neurons are active during an action without being required for it. **So: are these neurons necessary?**

**Three panels carry this step.** Panel c (does calling stop?), panel e (is the mouse otherwise normal?), panel d (is the group difference real?). Panels a, b, f, g and h support them. Spend your attention accordingly.

---

## What you need to know first

**1. Mice "talk" above human hearing.** The calls counted here sit at 50–100 kHz, above the roughly 20 kHz limit of human hearing, so a vocalising mouse sounds almost silent to us. *(Mice do also make audible sounds below 20 kHz. In this particular recording the authors attribute the sub-20 kHz signal to movement noise — that's a claim about this assay, not a general rule about mice.)*

**2. A "syllable" is one call, found automatically.** Software called MUPET detects them, with a minimum duration of 8 ms and a minimum frequency of 50 kHz. **A blinded experimenter then checked every detected syllable by hand** and removed false detections caused by audible movement noise.

**3. Cre-dependent targeting, the genetic address system.** Think of it as one idea only: **Cre is a pair of molecular scissors that only Nts neurons make.** The injected virus carries its cargo gene locked in an unreadable orientation, and only a cell with the scissors can cut it into the readable one. The virus reaches many cells; only Nts neurons can unlock it.

**4. Caspase ablation kills the cell permanently.** `AAV-FLEX-Casp3` delivers an enzyme that triggers the cell's own self-destruct programme. It takes weeks, which is why the second test is 28 days later, and it is permanent — unlike methods that silence a neuron for minutes. Hold on to that; it matters at the end.

---

## What they did

**In one line:** kill the Nts neurons in RAm, then test whether the mouse still calls to a female.

```
Day −1        Day 0                                      Day 28
   │            │                                          │
Record       Inject virus into RAm, both sides          Record
5 min with   ├── AAV8-CAG-FLEX-GFP      → control (n=7)  5 min with
a female     └── AAV8-Ef1a-FLEX-taCasp3 → ablation (n=7) a female
   │                                                       │
   └────────────── same mouse, measured twice ─────────────┘
```

**From the Methods**, which the first version of this file could not read:
- **Mice:** adult male `Nts-Cre`, 6–8 weeks old, individually housed one day before.
- **The female** was checked to be in oestrus, to keep trials consistent.
- **Injection:** 500–700 nl per side, at 3.4 mm caudal, ±1.25 mm lateral and 6.3 mm ventral to lambda (a landmark on the skull).
- **Serotype AAV8 was chosen deliberately**, because it infects interneurons but poorly infects motor neurons. This is the authors guarding in advance against the most damaging alternative explanation — that they accidentally killed the motor neurons that move the larynx.
- **Mice were randomised** to ablation or control.
- **Blinding:** social interaction time was scored by a blinded experimenter. Syllable counting was automated and applied identically to all mice, so the authors state blinding was not relevant there.

Two design choices do the heavy lifting:
- **Each mouse is its own control**, measured before and after, which removes the problem that some mice are simply chattier.
- **The control group gets the same surgery and the same virus system**, with a harmless green protein instead of the killer enzyme.

---

## The figure, taught

![Figure 2](41593_2023_1478_Fig2_HTML.jpg)

*Figure 2 from the paper (CC-BY 4.0).*

### Panels a–b: the design
The injection into RAm, and the timeline above.

> **Only in the image:** the label under the brain reads `Nts^Cre male`. **Every mouse here is male.** That appears in no caption. The Methods confirm it, and the authors explain why in their Discussion: males produce the majority of calls when a female is present. The finding is still male-only.

### Panels c and e: before-and-after, one line per mouse
**Read the lines, not the dots.** Each line is one mouse, measured twice.

**Panel c, syllables produced:**
- ① *Left (GFP control):* lines mostly rise. **Not significant (P = 0.053).**
- ② *Right (Casp3, ablation):* **every line falls to near zero.** P = 0.018. Pre-ablation values run from about 100 to 600 syllables.

> **A caution the first version of this file got wrong.** It argued that the control group "drifts upward", making the collapse more striking. **That argument isn't available.** P = 0.053 at n = 7 is not evidence of a direction; it means the data can't settle whether there's a change. Treating a non-significant result as support is a mistake, and a reviewer flagged it. The caption offers a plausible explanation for a rise (28 days of social isolation raising motivation), but that stays a hypothesis.

**Panel e, social interaction time: the control that makes the result mean something.**
- ③ Both groups unchanged, both NS.

| If social interaction had also dropped | It stayed flat |
|---|---|
| The mouse might be ill, sluggish or uninterested | It still approaches and follows the female as much as before |
| "These neurons control vocalisation" would collapse | **Calling is lost while social approach is not** |

For any experiment that removes something, this is the difference between a real finding and an artefact.

> **How far this control reaches.** It shows the mouse still spends the same time near the female, and the Supplementary Videos show it behaves similarly. It does **not** by itself prove the vocal machinery is intact: it can't exclude a laryngeal or breathing problem downstream of RAm. The evidence against that is separate — the AAV8 choice, and Extended Data Fig. 3 showing the nearby motor neurons survive. The honest claim is "calling is abolished without loss of social approach", not "it simply cannot call".

### Panels d and f: the same data, shown a second way
- ④ Panel d: total syllables after treatment, GFP about 620 versus Casp3 near zero (**P = 0.0014**).
- ⑤ Panel f: social interaction time, about 138 s versus 160 s, NS (P = 0.4).

> **Don't double-count.** Panel d is the *same measurements* as panel c's "Post" points, redrawn as group averages. One result shown twice, not two independent results.
>
> **Which number carries the claim?** **Panel d's P = 0.0014.** The paired tests in panel c describe what happened inside each group; the between-group comparison is what establishes that ablation caused it.

### Panels g and h: the sound itself
**Sonograms.** Time runs left to right, frequency bottom to top, and colour shows loudness at each frequency.

- ⑥ **Panel g (control):** the pink and blue marks between **50 and 100 kHz** are the calls.
- ⑦ **Panel h (ablated):** that band is **empty**.
- ⑧ **Both panels** show scattered blue below 20 kHz. The authors state this is **movement noise, not calls**.

> **Why ⑧ matters:** the ablated mouse still makes noise. Panel h is not a dead microphone, which is exactly what it looks like otherwise. One reviewer said they would have concluded the opposite without this note.
>
> **What we can't tell you:** there's no colour bar, so absolute loudness can't be read. The caption does give the direction — warmer means louder — so the pattern is interpretable even though the scale isn't.

---

## What this step shows, and what it doesn't

**Before reading on, try answering these yourself.** They're the questions a supervisor would ask, and the list below is more useful once you've had a go.
1. What would you want to see before believing the ablation was specific?
2. What could explain "no calls" other than "the command neurons are gone"?
3. Why might killing neurons and waiting a month be a weaker test than silencing them for a minute?

<details>
<summary>What the paper shows</summary>

- Removing RAm Nts neurons **abolishes** social calls: every ablated mouse fell to near zero (P = 0.0014 between groups).
- The effect is **specific to vocalisation**: social approach was untouched.
- The ablation worked and was selective: **about 90% of RAm Nts neurons were destroyed**, with the neighbouring region Sp5 and the nearby Amb motor neurons spared (Extended Data Fig. 3, 868 neurons counted across 4 mice per group).
- This is **necessity**. Without these neurons, no calling.

**Numbers:** n = 7 mice per group. **n counts animals**, the right unit here. Paired two-tailed t-test for Pre versus Post, unpaired for GFP versus Casp3.
</details>

<details>
<summary>What it doesn't show — the caveats</summary>

1. **Necessary is not sufficient.** Nothing here says activating these neurons *produces* sound. That's step 4.
2. **Permanent removal over 28 days.** This cannot separate "these neurons issue the command moment to moment" from "a circuit that lost 90% of a cell type a month ago has reorganised". *(Step 4's optogenetics acts in milliseconds and shows sufficiency — but note that sufficiency on a fast timescale does **not** by itself resolve this confound, as a reviewer correctly pointed out. The first version of this file implied it did.)*
3. **Male mice only.**
4. **n = 7 per group.** Acceptable **because the effect saturates** — every animal fell to near zero with no overlap between groups. For a graded effect it would not be.
5. **Statistical scrutiny the paper invites:**
   - **The paper states that normality "was assumed... but this was not formally tested".** With n = 7, count data spanning 100–600 and a floor at zero, a rank-based test would be the conservative choice.
   - **No correction for multiple comparisons** across the four tests in this figure. With P = 0.053 sitting on the threshold, a correction would change how panel c reads.
   - **Sample size was not determined in advance**; the paper says sizes match previous publications.
   - **Regression to the mean:** with pre-treatment values spread from 100 to 600 and a floor at zero, some fall is expected by chance alone. The effect is near-total so it survives, but the paper doesn't address it.
6. **Controls a reviewer would still ask for:** a Cre-negative arm injected with the Casp3 virus, which would test whether the construct can act without Cre. The AAV8 choice and Extended Data Fig. 3 address off-target *location*; they don't address Cre-independent activity.
</details>

---

## Supplementary material this step depends on

| Item | What it contributes | Did we read it? |
|---|---|---|
| **Extended Data Fig. 3** | ~90% of RAm Nts neurons ablated; Sp5 and Amb motor neurons spared | **Caption read, figure not seen.** The ~90% comes from the Results text. |
| **Supplementary Videos 1–2** | Both groups behave similarly toward the female | **Named, not watched.** |
| **Source Data Fig. 2** | The numbers behind these panels | **Not retrieved.** |

Without Extended Data Fig. 3, the result could be explained by accidental damage to the motor neurons that move the larynx — a far less interesting finding.

---

## In one sentence

Killing about 90% of the ~160 Nts neurons in RAm leaves a male mouse approaching a female normally but making no calls at all, so these neurons are **necessary** for vocalisation.

**→ Next:** necessity is half an argument. Step 4 asks the other half — switch them on, does sound come out?

---

## Coverage for this step

| Item | Status |
|---|---|
| Fig. 2 panels a–h | ✅ 8 of 8 explained |
| Results prose for this section | ✅ read in full |
| Methods for this experiment | ✅ read: coordinates, volumes, serotype, blinding, randomisation, detection thresholds |
| Ablation efficiency (~90%) | ✅ reported, from the Results text |
| Extended Data Fig. 3 | ⚠ caption read, figure not seen |
| Supplementary Videos 1–2 | ⚠ named, not watched |
| Source Data Fig. 2 | ⚠ not retrieved |
| Colour scale for g, h | ⚠ absent from the figure; direction given in the caption |
| Statistical scrutiny | ✅ multiple comparisons, test choice, normality, blinding, randomisation, sample size and regression to the mean all checked and reported above |

---

## Sources for every claim

| Claim | Source |
|---|---|
| ~160 Nts neurons; necessary and sufficient; controls volume | Abstract |
| Design, timeline, groups, n = 7 per group | Fig. 2 caption |
| P = 0.018, 0.053, 0.0014, 0.4 | Fig. 2 caption |
| Calls are >20 kHz; sub-20 kHz is movement noise | Fig. 2 caption, panels g–h |
| **~90% of RAm Nts neurons ablated; specific to RAm** | **Results text** |
| **AAV8 chosen because it avoids motor neurons** | **Results text** |
| **500–700 nl per side; coordinates relative to lambda; mice 6–8 weeks** | **Methods** |
| **Randomisation; blinded scoring of social interaction; MUPET thresholds; blinded manual check of syllables** | **Methods** |
| **Normality assumed but not tested; sample size not predetermined** | **Methods** |
| `Nts^Cre male` | **Read from the figure image**, panel a |
| Every ablated mouse falls to near zero | **Read from the figure image**, panel c right |
| No colour scale on g, h | **Observed absent in the figure image** |
| Ablation efficiency counts (868 neurons, 4 mice per group) | Extended Data Fig. 3 caption |
| Cre scissors analogy; caspase mechanism | Background knowledge, flagged in "What you need to know first" |
| The P = 0.053 drift argument is unavailable; the optogenetics parenthesis doesn't resolve the timescale confound; "it simply cannot call" was unhedged | **Our assessment**, following reviewer findings |

Approximate values (about 620 syllables, 138 s, 160 s) are read from bar heights and marked approximate. Exact values are in Source Data Fig. 2, which we did not fetch.
