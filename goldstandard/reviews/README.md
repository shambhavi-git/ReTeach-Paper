# Reader reviews of the gold-standard walkthroughs

The stage gates say things like "a reader can explain the key figures afterwards". That was unmeasurable until we put the walkthroughs in front of readers and tested their comprehension.

Three reviewers, one per audience, each with a **comprehension exam** rather than an opinion survey: write down what you still don't understand, try to answer it from the file alone, then sit a test from memory.

| Reviewer | Level | Report |
|---|---|---|
| **Priya** | 2nd-year undergraduate, no lab experience | [priya-undergraduate.md](priya-undergraduate.md) |
| **Marcus** | 5th-year PhD student | pending |
| **Prof. Restrepo** | PI, 18 years, reviews for Nature Neuroscience | pending |

## The headline from review 1

**The tool got terser exactly where it should have got more patient.** Priya understood the easier paper at about 8.5/10 and the harder one at 5/10, and the gap was not because the paper was harder. The hardest ideas in the hardest file were given three lines each.

> "File 1 I understood. File 2 I understood *the story of*, which is not the same thing, and I'd be bluffing if I claimed otherwise."

### What worked, and should become rules

1. **Reading instructions beat descriptions.** "Read the lines, not the dots" changed what she could see in a panel. "R² = 0.15" did not.
   - **Rule:** if a callout would still make sense with the image deleted, it is a caption, not a callout, and it is not doing its job.
2. **Anticipating the wrong conclusion.** One callout told her the noise below 20 kHz in both panels is cage noise, not calls. Without it she would have concluded the ablated mouse still vocalised, and **presented the result backwards**.
3. **"Don't double-count."** She would have counted panels c and d as two independent results. No one had told her papers show the same data twice.
4. **The honesty markers raised trust**, decisively, and for the right reason:
   > "A tool that says 'I don't have this part' is a tool I can calibrate against."
5. **Defining a figure type in one sentence works.** The sonogram definition (three axes, one sentence) let her read the image unaided.

### What failed, in priority order

1. **Hard ideas were name-dropped, not taught.** The circular-sort trap and the n hierarchy are the two most valuable ideas in the harder file, and she understood neither. Three lines on a hard idea leaves the reader **worse off than silence**, because now they know there is something important they cannot follow.
2. **Terms defined late or never:** SEM, two-tailed, stimulation efficacy, overshoot, epoch, excitatory, cross-validated, Sp5, Amb. R² was explained six lines after it first appeared, by which point she had already skipped the paragraph.
3. **Thirteen callouts in a row became a list, not a guide.** No signal about which panels carry the argument. The file revealed that panel E matters most halfway down, after she had already read all twelve at equal weight.
4. **Developer statistics leaked into the reader's document.** "Europe PMC's API delivered supplementary files for only about 2% of papers" — she briefly thought 2% was a result about the experiment.
5. **A pile of warnings with no advice.** Five holes listed, no guidance on whether that is a normal amount of hole for a paper, or what she could safely say in a seminar.
6. **The self-grading tables are about 25% of each file and she read none of them.** The coverage tick-list "reads as the tool grading its own homework in front of me."
7. **Length does not survive multiplication.** One step took 20–40 minutes. Seven steps is an afternoon. "Much shorter than a 40-page paper" needs checking against the whole walkthrough, not one step.

### The verdict that matters

> "I'd use it. I'd want file 2 rewritten first."

And on the competition:
> "I use ChatGPT for this and it's faster and it never makes me feel stupid. But I have been burned... These files tell me where the information came from and where it stops. **That's the actual selling point**, and I'd rank it above the teaching quality."

### What this changes in the product

- **"I didn't get this" moves up the build order.** She needed it four times in one file. It is no longer a stage 2 nicety; it is the answer to the failure mode this review found.
- **A new rule for every step: say which panels carry the argument, before walking through them.**
- **A new rule for hard ideas:** teach in five sentences with a concrete example, or move to an optional box the reader may skip without feeling they have failed. Never three dense lines.
- **Split the warnings:** "this limits what you can conclude" stays prominent; "our plumbing failed" goes to a footer.
- **End each step with what the reader can safely say**, not just what the paper shows.
- **Collapse the provenance tables by default.** Their existence builds trust; their bulk is not for the reader.
