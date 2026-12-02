# Reader reviews of the gold-standard walkthroughs

The stage gates say things like "a reader can explain the key figures afterwards". That was unmeasurable until the walkthroughs were put in front of readers and their comprehension tested.

Three reviewers, one per audience. Each sat a **comprehension exam** rather than an opinion survey: list what you still don't understand, try to answer it from the file alone, sit a test from memory. Each then sent **live questions to the tool**, which answered as the product would, and graded the answers.

| Reviewer | Level | Verdict |
|---|---|---|
| **Priya** | 2nd-year undergraduate, no lab experience | "I'd use it. I'd want file 2 rewritten first, and the green tick fixed before anything else." |
| **Marcus** | 5th-year PhD, molecular neuroscience | "Fix the Methods extraction and the two false markers and this is a tool I would actually keep open while reading." |
| **Prof. Restrepo** | PI, 18 years, reviews for Nature Neuroscience | "Stage 0 has not passed. Act accordingly, and I would be willing to look again." |

## Errors they found, and what was done

All three found real defects. Every one has been acted on.

### 1. A parser bug that lost the Methods (Marcus) — **fixed**
Both walkthroughs claimed to be built partly on the Methods, and contained no titre, coordinate or threshold. Marcus checked the extracted source and found the Methods bodies empty.

He was right, and the cause was a bug in the JATS reader, not the writing. **JATS nests sections**, and a non-nesting regex stopped at the first closing tag, so "Methods" held only the text before its first subsection.

| Paper | Methods before | After |
|---|---|---|
| PMC10689238 | 792 chars | **14,264** |
| PMC7754708 | 4,078 chars | full STAR Methods |

Injection volumes, stereotaxic coordinates and detection thresholds are now extracted. **The committed "rebuild the protocol" USP had no foundation without this.** One root cause behind five of Marcus's eleven live questions failing.

### 2. A misread figure panel under the headline USP (Marcus) — **fixed**
The walkthrough said *"Reward-PC stimulation shows the largest decrease of all groups"* in panel J. Checking the image: **all four bars decrease, including the no-stimulation control.** A session-wide drift was reported as if specific to stimulation, and the title critique was built on it.

Worse, both Marcus and Prof. Restrepo independently raised the **rebuttal the critique omitted**: if the mouse behaves as though already at the reward, licking less at the true zone is *predicted* by the authors' account. Panel J does not discriminate in either direction.

### 3. A false "included" tick (Priya) — **fixed**
The coverage table marked supplementary figures ✅ **included** when the tool had only listed their names. The word "targeted" in the paper's title rests entirely on one of them.

> "I nearly walked into a seminar believing the central technical claim had been verified on my behalf. That's the single most dangerous thing in either document, and it's dangerous precisely *because* the rest of the honesty is so good — the warnings trained me to trust the ticks."

She also spotted that file 1 marks its unfetched data honestly while file 2 did not: same tool, same situation, two different symbols.

### 4. A false premise at the top of both files (all three) — **corrected with banners**
Both opened by stating the Results prose was missing. Stage 1a had already proved that false. Prof. Restrepo was blunt about the governance failure:

> "Both gold standards are shipped with a false, bolded, top-of-document warning, and the correction lives in a third file the reader of the walkthrough never opens."

### 5. Statistical errors (Prof. Restrepo) — **pending**
- P = 0.053 at n = 7 is uninformative about direction. The walkthrough converted a null result into supporting evidence.
- The right analysis is a **group × time interaction**, not two separate paired tests. Not raised.
- *"It simply cannot call"* is unhedged. Time-in-proximity does not exclude a laryngeal, respiratory or arousal deficit.
- Missing: multiple-comparison correction, test choice, blinding, exclusions, regression to the mean, Cre-line fidelity, viral spread.

## The finding that changes the product

**The interactive answers were better than the documents.** Marcus graded 11 live questions: eleven for eleven on honesty, zero invented numbers, zero defensive answers. On the question where he offered a conclusion on a plate, the tool refused it.

> "The walkthrough is the tool performing expertise; the answers are the tool actually teaching." — Priya

> "The interactive layer is currently *more trustworthy than the document it's built on*. A reader who doesn't think to ask keeps the error." — Marcus

**Architecture consequence:** corrections surfaced in Q&A must propagate back into the walkthrough automatically, or the document and the chat drift apart.

## The pedagogical finding

Priya felt fine while reading. Only when forced to close the file and list what she didn't know did she find that **7 of her 16 real questions had no answer in the files** — and she had noticed none of it while reading.

> "An 'I didn't get this' button relies on me *noticing* I didn't get it, and I demonstrably don't."

**So the tool must ask the reader a question at the end of each section, rather than waiting to be asked.**

A second, subtler finding from the same reader: **a half-raised caveat is worse than no caveat.** The file alarmed her about a sorting trap and never said the paper avoided it; it complained about permanent ablation without connecting it to the paper's own optogenetics. Both left her with an actively wrong belief while feeling appropriately cautious.

> "Every caveat needs a verdict attached — flaw, or not a flaw."

## What worked, and became rules

1. **Reading instructions beat descriptions.** "Read the lines, not the dots" changed what Priya could see. "R² = 0.15" did not.
   - *Rule:* if a callout still makes sense with the image deleted, it is a caption, not a callout.
2. **Anticipating the wrong conclusion.** One callout told her the noise below 20 kHz is cage noise, not calls. Without it she would have **presented the result backwards**.
3. **"Don't double-count."** She would have counted one result shown twice as two.
4. **The per-claim sources table is the best feature in the format.** It is how Marcus found the panel J error: the table told him that claim was a vision read, so he checked the vision read.
   > "Build the product around that table." — Marcus
   > "It is the thing that makes an AI reading tool auditable by a professional, and it should be the headline." — Prof. Restrepo

## The structural challenge (Prof. Restrepo)

Her most serious point is not an error but a sequencing argument:

> "The hardest problem is not segmentation. It is judgement, and it is deferred to stage 3... the project will not learn whether its core intellectual claim is achievable until years of engineering have been committed."

Her evidence: the critiques in these hand-written gold standards, with unlimited time and no pipeline, already miss the interaction test, the Cre-line objection and the obvious rebuttal. A stage-3 gate that tests recall of *planted* errors will not catch that.

Her proposed fix: pull a **critique benchmark** forward beside the stage 1b panel benchmark. Ask 2–3 researchers for *their objections*, not their readings, and score the tool on overlap. "If the tool recovers 30% of what a PI objects to, that is a product; if it recovers 5%, the reviewer's-eye USP is not real and the founder needs to know in month three, not year two."

She also notes stage 0's gate has not passed while stage 1 work proceeded, and that "the founder signs off the format" cannot test scientific accuracy. **Her proposed addition: an independent subfield expert checks each gold standard for errors and omitted caveats, with the counts recorded.**

## Still to do

| Item | From |
|---|---|
| The statistical corrections in §5 | Restrepo |
| Propagate Q&A corrections into the document automatically | Marcus |
| Ask the reader a question at the end of each section | Priya |
| Give every caveat a verdict: flaw or not a flaw | Priya |
| Define terms at first use (SEM, two-tailed, overshoot, epoch, efficacy) | Priya |
| Say which panels carry the argument, before walking through them | Priya |
| Re-word the README's "caught a circular analysis" — it was a standard convention used correctly | Marcus |
| Separate reader warnings from developer plumbing notes | Priya |
| Run the baseline: same papers through a frontier chatbot, scored the same way | Restrepo |
| A third gold standard outside mouse neuroscience, before the format is locked | Restrepo |
| A critique benchmark at stage 1b | Restrepo |
