---
id: behavior_assay
name: Behavioural assay results
family: neuro_phys_behav
related: [opto_chemogenetic, bar_dot_plot, line_timecourse, experimental_design_schematic]
areas: [neurobiology]
---

# Behavioural assay results

## What it is
Panels that report what animals (mostly mice, rats, zebrafish and flies) did in a test. They usually come as a set:
- **The paradigm schematic**: arena or apparatus, timeline (training days, test day, drug or light epochs).
- **Example tracks or occupancy heatmaps**: the path of one animal in an open field, maze or place-preference box, coloured by time spent.
- **Summary measures**: freezing %, time in open arms, latency to platform, % correct, licks, distance travelled, discrimination index, usually as bar or dot plots per animal.
- **Learning curves**: performance across sessions or trial blocks, with repeated-measures statistics.

Increasingly there are also pose-estimation outputs (DeepLabCut, SLEAP), behavioural "syllables" (MoSeq), and head-fixed task performance (psychometric curves, reaction times).

## What question it answers
"Does this manipulation (gene, drug, circuit activation or silencing) change behaviour, in the specific way the paper's construct predicts?" Behaviour tests are proxies: freezing for fear memory, open-arm avoidance for anxiety-like behaviour, immobility in forced swim for "despair". The key question is always whether the measured behaviour actually supports the **construct** the paper names.

## How to read it, step by step
1. **Start with the paradigm schematic and timeline.** What was learned when, what was tested when, and when was the manipulation active (during learning, consolidation or recall)? The timing decides which memory phase the claim is about.
2. **Name the actual measurement** ("% time freezing during tone") before accepting the construct label ("fear memory"). Translate each panel back into what the animal did.
3. **Look for the locomotion control.** Distance travelled or velocity in the same session or an open field. A drug that sedates reduces open-arm entries and increases "freezing". A drug that hyperactivates reduces freezing. Many anxiety and memory effects are locomotion effects.
4. **Look at the baseline or pre-manipulation period.** Were groups equal before the intervention (pre-tone freezing, training performance)? A test-day difference with unequal training is a learning difference, not a memory one.
5. **For learning curves**, compare the slope (rate of learning) and the asymptote (final level) separately, and check whether statistics used repeated measures (session × group interaction).
6. **For opto or chemogenetic manipulations**, find the within-animal light-off vs light-on comparison and the fluorophore-only control group with the same light or CNO (see `opto_chemogenetic`).
7. **Look at individual animal points.** Behavioural data is noisy and often bimodal (responders vs non-responders). Check for a few animals driving the effect and for any exclusions.
8. **Check who and what**: sex of animals, age, housing, time of day, cohort, and whether scoring was blinded and automated.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Locomotor/sensory/motor control tests (open field, rotarod, hot plate, auditory startle) | Separates the construct from basic performance | "Memory deficit" could be a motor, sensory or motivational deficit |
| Fluorophore-only (e.g., eYFP) or vehicle/CNO-in-non-DREADD controls with identical treatment | Light, heat, CNO (via clozapine) and surgery affect behaviour on their own | Effect may be the procedure |
| Littermate, sex-balanced controls | Genetic background, maternal and cage effects are large | Strain or cage effects confound genotype |
| Blinded scoring, or automated scoring validated against blinded humans | Human scoring of freezing, grooming and social behaviour is subjective | Experimenter bias (ARRIVE 2.0 item 5) |
| Randomisation and counterbalancing (order, chamber, time of day) | Behaviour drifts across the day and the session | Order effects masquerade as treatment effects |
| Pre-registered or stated exclusion criteria | Animals are dropped for missed injections, off-target virus or "non-learners" | Post hoc exclusions can manufacture effects |
| Histological verification of virus expression and fibre or cannula placement, with off-target animals excluded or analysed | Circuit claims depend on hitting the target | Behaviour attributed to the wrong region |

## Statistics and n conventions
- **n = animals.** Trials, sessions and bouts are repeated measures within animals and must be modelled as such (repeated-measures ANOVA, mixed models). Pooling trials across animals is pseudoreplication.
- **Typical group sizes are 8 to 15 per group**, larger than for cellular assays, because between-animal variability is large. Small n combined with large effects is a red flag for overestimated effect sizes (Button et al. 2013).
- **The interaction is the claim.** "The drug impaired memory in WT but not KO" needs a significant genotype × drug interaction, not two separate tests (Nieuwenhuis et al. 2011).
- **Bounded measures** (% time, % correct) behave poorly near 0% and 100%. Transformations or appropriate models (logistic, beta) are better than t-tests on percentages near the ceiling.
- **Sex as a biological variable**: if both sexes were used, sex should be a factor in the analysis or at least shown.
- **Lab-to-lab variability is large.** Identical strains tested in different labs with standardised protocols produced different results (Crabbe et al. 1999), so single-cohort behavioural effects should be read as provisional until replicated in a second cohort.

## Common pitfalls and overclaims
- **Construct overreach**: "anxiety" from one test, "depression" from forced swim immobility (now widely considered a coping-strategy measure), "autism-like behaviour" from one social preference test. Converging tests are needed.
- **Locomotion confounds** in nearly every arena-based test.
- **Ceiling and floor effects**: if controls freeze 90%, an increase can't be detected, and if they barely learn, a deficit can't be detected.
- **Single-cohort results without replication**, with p-values just under 0.05.
- **Gain-of-function opto stimulation** (driving neurons at unnatural, synchronous rates) presented as showing the circuit's normal role. Loss-of-function and naturalistic activity patterns are stronger.
- **Mechanism claims across levels**: a cellular change in panel A and a behavioural change in panel F, linked as cause and effect without a manipulation that connects them.
- **Ignoring the reward, motivation or satiety state** in operant tasks. Water- or food-restricted animals change performance with their restriction level.
- **Over-trusting pose-estimation outputs** without labelled validation frames and reported tracking error (Mathis et al. 2018).

## Vocabulary to expand
open field · elevated plus maze (EPM) · light–dark box · Morris water maze (MWM) · Barnes maze · fear conditioning (contextual / cued; freezing) · extinction · novel object recognition (discrimination index) · three-chamber social test · conditioned place preference (CPP) · forced swim / tail suspension · rotarod · prepulse inhibition (PPI) · operant / lever press · head-fixed task · psychometric curve · reaction time · go/no-go · two-alternative forced choice (2AFC) · learning curve · probe trial · latency · DeepLabCut / SLEAP / MoSeq · counterbalancing · littermate · construct validity.

## Example callout script
> ① The drawing at the top shows the test: day 1, mice hear a tone paired with a mild foot shock. Day 2, in a new box, they hear the tone alone.
> ② The y-axis is the % of time the mouse freezes, which is the standard measure of a fear memory.
> ③ Look at "pre-tone" first: both groups freeze very little before the tone, so they start equal.
> ④ During the tone, control mice freeze about 60% of the time, and mice with the region silenced (orange) about 25%. That's the claim: silencing it blocks recall of the fear memory.
> ⑤ Before calling it a memory effect, check panel E. Silenced mice walk the same distance in an open field, so they aren't just more active.
> ⑥ Each dot is one mouse, 10 per group, both sexes (open and filled dots). The effect appears in both.

## Plain-language one-liner
These panels show what the animals did. Translate the measure back into plain behaviour, check the groups started equal and move normally, and count animals, not trials.

## Sources
- Percie du Sert N et al. (2020). The ARRIVE guidelines 2.0: updated guidelines for reporting animal research. *PLoS Biol* 18:e3000410. doi:10.1371/journal.pbio.3000410
- Crabbe JC, Wahlsten D, Dudek BC (1999). Genetics of mouse behavior: interactions with laboratory environment. *Science* 284:1670–1672. doi:10.1126/science.284.5420.1670
- Vorhees CV, Williams MT (2006). Morris water maze: procedures for assessing spatial and related forms of learning and memory. *Nat Protoc* 1:848–858. doi:10.1038/nprot.2006.116
- Krakauer JW, Ghazanfar AA, Gomez-Marin A, MacIver MA, Poeppel D (2017). Neuroscience needs behavior: correcting a reductionist bias. *Neuron* 93:480–490. doi:10.1016/j.neuron.2016.12.041
- Mathis A et al. (2018). DeepLabCut: markerless pose estimation of user-defined body parts with deep learning. *Nat Neurosci* 21:1281–1289. doi:10.1038/s41593-018-0209-y
- Button KS et al. (2013). Power failure: why small sample size undermines the reliability of neuroscience. *Nat Rev Neurosci* 14:365–376. doi:10.1038/nrn3475
- Nieuwenhuis S, Forstmann BU, Wagenmakers EJ (2011). Erroneous analyses of interactions in neuroscience: a problem of significance. *Nat Neurosci* 14:1105–1107. doi:10.1038/nn.2886
- Beery AK, Zucker I (2011). Sex bias in neuroscience and biomedical research. *Neurosci Biobehav Rev* 35:565–572. doi:10.1016/j.neubiorev.2010.07.002

## Real open-access example
- **Neuron 2026**, doi:10.1016/j.neuron.2026.08.012 (PMC13592531), **Figures 4 and 6**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC13592531
- *What it shows (from the caption):* Optogenetic activation of Drd2+ tail-of-striatum neurons drives freezing and avoidance without disrupting gross motor coordination (Fig. 4). Inhibition on interleaved trials of a discrimination task tests necessity (Fig. 6).
- *Apply this guide:* This one does what the guide asks: it gives a motor control alongside the freezing result. Next, check the opsin-free (fluorophore-only) control group, blinding, and the n of mice per group.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
