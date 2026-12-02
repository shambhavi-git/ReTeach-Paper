# Gold standard 2 (stress test) — Step 2 of 5 (rebuilt)

> **Paper:** Robinson et al., *Targeted Activation of Hippocampal Place Cells Drives Memory-Guided Spatial Behavior*, Cell 2020. DOI [10.1016/j.cell.2020.09.061](https://doi.org/10.1016/j.cell.2020.09.061). PMC7754708. **CC-BY 4.0**.
>
> **Reader profile:** a PhD student in biology, not a neuroscientist.
>
> **Rebuild note (2026-12-02).** The first version claimed the Introduction, Results and Discussion were all missing from the open version. **That was false** — a parser bug was truncating sections. This version is built from the full text: 4,318 characters of Introduction, 40,377 of Results, **9,037 of Discussion** and 23,636 of Methods.
>
> This matters more here than in the other gold standard. The first version's critique of the paper's title said *"We cannot tell you how the authors addressed this, because the Discussion is not in the open version."* **The Discussion was there, and it addresses the point directly.** Reading it shows the critique was wrong twice over. Both errors are corrected below, and the reviews that caught them are in [../reviews/](../reviews/).

---

## Where you are in the argument

| Step | Question | Status |
|---|---|---|
| 1 | Can we watch and control individual neurons in a behaving mouse? | done |
| **2** | **If we switch on the neurons for "the reward spot", does the mouse act as if it's there?** | **you are here** |
| 3 | What else changes: running, trial outcomes, drift over time? | next |
| 4 | How does the stimulation interact with the rest of the network? | |
| 5 | Does it leave a lasting mark on the brain's map? | |

**The question.** The hippocampus contains **place cells**, neurons that fire when the animal is at one particular spot. For 50 years this has been called the brain's map, but a map you can only watch is correlation. **Does the animal use it?**

**Three panels carry this step:** D (does licking shift?), E (is it consistent within each mouse?), F (do the control conditions do nothing?). The other nine support them.

---

## What you need to know first

**1. Place cells and the virtual track.** A head-fixed mouse runs on a ball through a virtual corridor. At one point, the **reward zone**, it gets a drink if it licks. A place cell firing there is a **Reward-PC**; one firing at the start is a **Start-PC**. The **stimulation point is at 105 cm**; the reward zone is further along a 2 m track.

**2. Calcium imaging.** Neurons carry **GCaMP6f**, a protein that glows brighter when the cell is active. **ΔF/F** is how much brighter than baseline, as a fraction. The microscope recorded **605 ± 177 neurons per session**.

**3. Two-photon optogenetics.** The same neurons carry **C1V1**, a light-sensitive protein that makes a cell fire. It responds to a different colour from the one that makes GCaMP glow, which is what allows watching and controlling at once.

**4. "Targeted" is never perfect.** Light scatters in tissue, so aiming at one cell excites neighbours. **How precisely they can aim is the most important technical question in this paper**, and the evidence is in Supplementary Figure S1I–M, which we have not seen.

**5. The n hierarchy.** Four nested levels: **mice (7) → sessions (21) → cells (~600 imaged, ~45–49 targeted) → trials.** Different panels use different levels. Statistics computed across sessions are weaker than across mice, because one mouse contributes about three sessions and they are not independent.

---

## What they did

```
Head-fixed mouse runs a virtual corridor (2 m)
        │
   15 min baseline → identify place cells → choose an ensemble:
        │     Reward-PC  → cells coding the reward zone (the test)
        │     Start-PC   → cells coding the start (control: wrong place)
        │     Non-PC     → not place cells (control: wrong cells)
        │     No-stim    → nothing (control: session drift)
        │
   5 min no-stim (Pre) → 10 min stimulation → 5 min no-stim (Post)
        │
   Laser fires at a FIXED POINT (105 cm) on every trial
        │
        └── Does the mouse lick where it shouldn't?
```

**From the full text:** 44.4 ± 15.7 Start-PCs and 48.8 ± 26.1 Reward-PCs were targeted per session. Mice performed the task at **61.0% ± 18.8% correct** across 21 baseline sessions. A trial failed if the animal licked more than 10 times outside the reward zone.

---

## The figure, taught

![Figure 2](gr2.jpg)

*Figure 2 from the paper (CC-BY 4.0). 12 panels, A–L.*

### Panel A: does the stimulation work?
Two heatmaps, each row one of 156 neurons, colour is activity, horizontal is track position.
- ① **Top (baseline):** a clean diagonal — each neuron fires at a different spot.
- ② **Bottom (during stimulation):** same neurons, same order, with a bright vertical stripe where the laser fires.

> **The panel is used correctly, and here's the trap it avoids.** If you sort neurons by their peak *and* plot the data you sorted on, you get a convincing diagonal from pure noise. (Flip 100 coins ten times each, rank people by heads, and the ranking looks like a pattern — until you make them flip again.) Here the bottom panel **reuses the top panel's sort order**, which is the equivalent of the second set of flips, so the comparison is fair. Supplementary Figure S1G does the fully cross-validated version, sorting on odd trials and plotting even ones.
>
> *The first version of this file led with "It proves nothing" and only then explained that the paper does it properly. A reader reported spending the whole walkthrough suspicious of a panel that was fine. **A caveat without a verdict is worse than no caveat.***

### Panels B–F: the result and its controls
- ③ **Panel B:** licking on single trials, one row each. Red circles mark licks that failed the trial.
- ④ **Panel C:** average licking across the track. The stimulation curve has an **extra bump at the stimulation point**.
- ⑤ **Panel D:** the same, as *change* from baseline, so zero means no change. Orange (Reward-PC) rises after the dashed line; blue (Start-PC) does not. **n = 7 mice.**
- ⑥ **Panel E:** one line per mouse, Start-PC versus Reward-PC. **P = 0.016, n = 7 mice.** The paper's cleanest comparison: same animals, two conditions differing only in which cells were hit.
- ⑦ **Panel F:** the other controls, Non-PC (n = 6 mice) and no-stim (n = 9 mice), both flat and not significant.

### Panels G–I: does the effect track the stimulation?
Each dot is a **session**, not a mouse. There were **21 sessions across 7 mice**, so roughly three each.
- ⑧ **Panel G:** more responsive target neurons, bigger lick change, but only for Reward-PC (**R² = 0.34**). Start-PC and Non-PC are flat (0.07, 0.09).
- ⑨ **Panel H:** the total number of neurons does not predict anything (R² = 0.015). Good: the effect depends on hitting the *right* cells, not many.
- ⑩ **Panel I:** stimulation efficacy versus lick change, **R² = 0.15**.

> **Two honest limits.** Sessions from one mouse are not independent, so these R² values are weaker than panel E's within-mouse comparison, and the paper does not adjust for it. And **we cannot define "stimulation efficacy"** — the caption defers to STAR Methods, and we did not find a definition there. We are reporting a number whose axis we cannot explain.
>
> **A caption/axis disagreement, which we flag rather than resolve:** panel H's axis reads "Total number of **responsive** neurons" while the caption says "total number of **stimulated** neurons". Those are different quantities, and the paper distinguishes them carefully elsewhere.

### Panels J–L: the complication, read correctly this time
- ⑪ **Panel J:** change in licking **in the reward zone**. **All four groups decrease, including the no-stimulation control.** Reward-PC's decrease is the largest and the only one marked significant, but a session-wide drift is present with no laser at all.
- ⑫ **Panel K:** Reward-PC stimulation causes more "too many licks" failures; Start-PC causes more running overshoots.
- ⑬ **Panel L:** for Start-PC sessions, reward-zone licking drops further on overshoot trials.

> **Correction.** The first version said only that "Reward-PC shows the largest decrease of all groups" and never mentioned the other three bars. That made a session-wide drift look like a specific effect of stimulation, and the critique below was built on the misreading. A PhD-student reviewer caught it by checking the panel.

---

## What this step shows, and what it doesn't

**Try these before reading on:**
1. If stimulating "reward zone" cells makes the mouse act as though it's at the reward, what should happen to licking at the *real* reward zone?
2. What's the simplest explanation for more licking that has nothing to do with place?
3. The measurement is licking. What else would have to change before you'd call this "spatial behaviour"?

<details>
<summary>What the paper shows</summary>

- Stimulating reward-zone place cells **adds licking at the stimulation point**, about 60 cm before the real reward.
- The effect needs **place cells** (not Non-PC) and the **right** place cells (not Start-PC).
- Within the same mice, the difference is significant (**P = 0.016, n = 7**).
- It scales with how many target cells responded (R² = 0.34 across 21 sessions).
</details>

<details>
<summary>What it doesn't show</summary>

1. **The effect is small:** under about 1 lick per second of change. We did not read the baseline rate off panel C, so we cannot tell you what fraction that is.
2. **Correlations are across sessions**, about three per mouse, and the paper does not adjust for the nesting.
3. **The precision of the aiming** is in Supplementary Figure S1I–M, which we have not seen. The word "targeted" in the title rests on it.
4. **Whether the light-sensitive protein sits only in excitatory neurons** is in S4A–B, also unseen. *(The Discussion does address this: they validated by immunohistochemistry that C1V1 is predominantly in pyramidal cells, and argue that if off-target interneuron stimulation drove the suppression, Non-PC sessions — which used more targets and more light — should have shown it too, and did not.)*
5. **Licking is the only behavioural readout here.** For "spatial behaviour" you would want the animal's positional estimate to have moved, not just its licking. The paper addresses this in step 3 with running speed and deceleration.
</details>

---

## On the paper's title

**The first version of this walkthrough argued the title overclaims. That critique was wrong twice, and both errors are instructive.**

**First error: a misread panel.** It rested on Reward-PC showing the largest reward-zone decrease, without noting that **every group decreases, including no-stim.**

**Second error: it never considered the obvious rebuttal.** If stimulation makes the mouse behave as though it is *already at the reward*, then licking **less** when it reaches the true zone is **predicted** by the authors' account, not contrary to it. Panel J does not discriminate between the two readings in either direction.

**And the critique claimed it could not check what the authors said.** The Discussion was available and was not read. Reading it now:

- The authors **do not rest the memory claim on licking alone.** They write that *"animals underwent a degree of spatial learning as a result of driving Reward-PCs, evidenced by increased deceleration prior to the stimulation in later trials."* Deceleration is a second, independent readout, and it is in step 3.
- They **name the alternative we should have raised and address it**: that some targeted cells might encode *reward* rather than *place*. They estimate from published rates that only one or two reward-coding neurons were likely activated per stimulation, and say future work is needed to separate the populations fully.
- They **state the opsin-specificity caveat themselves** and give an internal-control argument for why it is unlikely to explain the result.

**So what is the honest position?**

Figure 2 shows a **positional bias in anticipatory licking**, well controlled, with the right comparisons. "Memory-guided spatial behaviour" is a larger claim than this one figure supports, and the authors do not claim otherwise — they build it from licking **plus** deceleration **plus** the remapping result in step 5. Judging a whole-paper title against one figure was a category error.

**What remains fair to say:** the behavioural effect is modest, licking is a narrow readout, and the reward-coding confound is acknowledged but not eliminated. Those are the caveats a reviewer would raise, and the authors raise two of them first.

---

## Supplementary material this step depends on

| Figure | Why it matters | Did we read it? |
|---|---|---|
| **S1I–M** | Precision of the aiming; off-target neurons. The title's "targeted" depends on it. | **Named, not read.** |
| **S1C** | Laser artefact subtraction | **Named, not read.** |
| **S1D–F** | How many targets responded — the x-axis of panel G | **Caption read.** The Results add that response magnitude and the proportion of responsive targets did not differ between session types (p = 0.33, p = 0.59). |
| **S1G** | The cross-validated version of panel A | **Caption read.** |
| **S4A–B** | Opsin restricted to excitatory neurons | **Named, not read.** The Discussion summarises the result. |

None of these is cross-referenced from the Figure 2 panels they validate — S1's caption says "Related to Figure 1" — so a reader following the paper's own pointers would never connect S1I–M to this claim. That is a real and useful observation.

---

## In one sentence

Switching on the few neurons that represent the reward zone makes a mouse lick in the wrong place, which is causal evidence that place-cell activity is read out for behaviour — though this figure alone shows a bias in licking, not the full "memory-guided" claim, which the authors build across several figures.

**→ Next:** step 3, what else changed — running speed, deceleration and trial outcomes.

---

## Coverage for this step

| Item | Status |
|---|---|
| Fig. 2 panels A–L | ✅ 12 of 12 explained |
| Introduction, Results, Discussion, Methods | ✅ all read |
| The authors' own answer to our critique | ✅ read and reported |
| Session count (21), ensemble sizes, task performance | ✅ from the Results |
| Supp. Figs S1C, S1I–M, S4A–B | ⚠ named, not read |
| "Stimulation efficacy" definition | ⚠ **not found**, though panel I's R² is quoted |
| Baseline lick rate | ⚠ not read off panel C, so the effect size has no denominator |
| Caption/axis disagreement on panel H | ⚠ flagged, not resolved |
| Statistical scrutiny | ⚠ **incomplete.** No check of multiple comparisons across the 12 panels, nor of test choice. |

---

## Sources for every claim

| Claim | Source |
|---|---|
| Panel descriptions A–L; n = 7, 6, 9 mice; P = 0.016 | Fig. 2 caption |
| R² = 0.34, 0.07, 0.09, 0.015, 0.15 | **Read from the figure image**, panels G–I |
| Panel A reuses the baseline sort order | Fig. 2 caption |
| **21 sessions; 61.0% ± 18.8% correct; 605 ± 177 neurons imaged; 44.4 Start-PCs and 48.8 Reward-PCs per session; stimulation point at 105 cm; >10 licks outside the zone fails a trial** | **Results text** |
| **Response magnitude and responsive proportion did not differ between session types (p = 0.33, p = 0.59)** | **Results text** |
| **Deceleration as a second readout; the reward-coding confound and its estimate; the opsin-specificity argument** | **Discussion** |
| All four groups decrease in panel J | **Read from the figure image** |
| Panel H's axis and caption disagree | **Read from the figure image**, compared with the caption |
| S1G sorts on odd trials; S1D–F content | Supp. Fig. S1 caption |
| The original critique was wrong on both counts | **Our assessment**, following reviewer findings and the Discussion |

Values read from plots are approximate. The paper publishes no per-figure source data.
