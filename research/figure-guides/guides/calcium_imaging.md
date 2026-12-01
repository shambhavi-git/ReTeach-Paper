---
id: calcium_imaging
name: Calcium imaging (ΔF/F traces, ROI maps)
family: neuro_phys_behav
related: [fiber_photometry, extracellular_spiking, heatmap, population_decoding, tuning_maps]
areas: [neurobiology]
---

# Calcium imaging (ΔF/F traces, ROI maps)

## What it is
Neurons express a genetically encoded calcium indicator (GCaMP6/7/8, jRGECO) whose fluorescence rises when intracellular calcium rises. Calcium rises mostly when the neuron fires action potentials. A microscope (two-photon, one-photon miniscope, widefield, or light-sheet in fish) films the tissue. Software then draws a **region of interest (ROI)** around each cell and extracts its fluorescence over time as **ΔF/F**, the change relative to baseline. A typical figure has:
- **A field of view (FOV)**: the mean or max projection image with ROI outlines, often colour-coded by response type.
- **Example traces**: stacked ΔF/F traces for a handful of neurons, with a vertical scale bar (e.g. "100% ΔF/F") and a horizontal time bar, and task events marked by shaded bars.
- **A trial- or neuron-sorted heatmap**: rows are neurons, columns are time aligned to an event, and colour is ΔF/F or a z-score.
- **Averages and fractions**: the mean trace ± SEM for "responsive" neurons, and pie or bar charts of the % of neurons that respond.

## What question it answers
- "Which neurons in this population are active during event X (stimulus, movement, reward, freezing), and when?"
- "How does the population's activity change with learning, a drug or a manipulation?" This is the key advantage over electrodes: the **same identified cells can be tracked across days**.
- "Is activity organised in space (maps, clustering of tuned cells) or by genetically defined cell type?"

It does **not** directly measure spikes, subthreshold voltage or inhibition. A neuron that fires a single spike, or bursts at high rate, may look the same or invisible depending on the indicator and the noise.

## How to read it, step by step
1. **Establish the preparation** from the methods or schematic: which indicator, which promoter or Cre line (all neurons vs a defined type), which region and layer, awake or anaesthetised, head-fixed or freely moving (miniscope), and the frame rate. The frame rate limits timing claims (a 30 Hz frame is 33 ms, a 4 Hz volumetric scan is 250 ms).
2. **Look at the FOV.** Are the ROIs crisp cell bodies with dark nuclei (good GCaMP expression), or filled, bright nuclei? Nuclear-filled cells are over-expressing and often unhealthy, with abnormal dynamics. Is the image sharp, which suggests motion correction worked?
3. **Read the example traces' scale bars.** Transients should have a fast rise and a slower decay (hundreds of ms for fast variants, around a second or more for slow ones). Symmetric, slow wobbles, or identical deflections in every neuron at the same moment, suggest motion artefacts or neuropil contamination, not spikes.
4. **Find the event alignment** (time 0, dashed line) in heatmaps and averages. Note the baseline window used for ΔF/F and z-scoring. A baseline that overlaps the anticipatory period hides ramping activity.
5. **Look at how neurons were sorted in the heatmap.** Sorting by peak time on the same trials that are displayed always produces a neat diagonal "sequence", even from noise. Look for cross-validated sorting (sort on odd trials, display even ones).
6. **Find how "responsive" or "tuned" neurons were defined**: the statistical test, the threshold, and the correction for the number of neurons tested. Then check whether later analyses use the same data that defined the selection (double dipping).
7. **Read the n carefully**: "312 neurons from 5 mice" means the between-animal claims rest on 5. Find out whether neurons were tracked across sessions (registration method stated) or re-sampled each day.
8. **Go to the summary statistics** and ask whether the effect is a change in the *fraction* of responsive cells, in the *amplitude* of responses, or in both. These mean different things.

## Required controls, and what's missing if they're absent
| Control | Why it matters | If it's absent |
|---|---|---|
| Motion correction, with a residual-motion metric or a structural/static channel (tdTomato) | Brain motion during licking or running produces fluorescence changes that track behaviour | "Movement-related neurons" may be motion artefacts |
| Neuropil subtraction or a demixing model (Suite2p, CNMF) | Out-of-focus fluorescence from surrounding processes leaks into every ROI | Neighbouring ROIs look correlated, and "population synchrony" is inflated |
| A GFP-only or static-fluorophore control (especially for one-photon or photometry) | Haemodynamic and movement signals change fluorescence without calcium | Can't separate neural from non-neural signal |
| Shuffled or circularly-shifted null for tuning and responsiveness | Defines what chance looks like for the selection criterion | "30% of neurons respond" has no baseline |
| Cross-validated cell selection and sorting | Avoids circularity | Sequences and selectivity are partly self-generated (Kriegeskorte et al. 2009) |
| Behavioural variables recorded and regressed (running, licking, pupil, face movement) | Much cortical activity tracks movement | A "stimulus" or "reward" response may be a movement response |
| Expression-level and health checks (no nuclear-filled cells, stable baseline) | Over-expression changes calcium buffering and dynamics | Abnormal kinetics, epileptiform events in some GCaMP lines |

## Statistics and n conventions
- **The animal is the unit for any claim about conditions or groups.** Neurons from the same mouse share expression levels, imaging quality, behaviour and state. Pooling hundreds of neurons across a few mice and running a test with n = neurons is pseudoreplication (Lazic 2010). Use mixed-effects models with mouse (and session, field of view) as random effects (Aarts et al. 2014), or report per-mouse summaries alongside the pooled data.
- **The "responsive neuron" threshold** must be corrected for the number of neurons and time windows tested, or established against a shuffle null. Without that, about 5% of neurons will "respond" at p < 0.05 to nothing.
- **ΔF/F is non-linear in spikes**, saturates at high rates, and depends on baseline calcium, expression level and indicator. Comparing ΔF/F amplitudes **across** animals, indicators or cell types is fraught. Within-cell comparisons across conditions are safer.
- **Deconvolved "spike rates"** (OASIS, MLspike, CASCADE) are estimates. Ground-truth studies show only modest agreement with real spikes in vivo, and isolated single spikes are often missed (Huang et al. 2021). Treat them as "inferred activity", not as spikes.
- **Tracking across days** needs a stated registration method and the fraction of cells matched. Cells that "appear" or "disappear" with learning may be registration failures.

## Common pitfalls and overclaims
- **"Neuron X encodes Y"** from correlation of a calcium trace with a variable, without controlling for movement, arousal or reward expectation, which are present in almost every task (see `behavior_assay`, `population_decoding`).
- **Double dipping**: selecting responsive neurons on the data, then showing that they respond (or are selective), using the same trials.
- **Spurious sequences** in heatmaps sorted by peak on the displayed trials.
- **"No response"** read as "silent". Low firing rates and single spikes can be below detection, especially with slow indicators or at depth.
- **Fast timing claims** (which neuron fired first, within tens of ms) from slow indicators and low frame rates.
- **"Population synchrony"** that is really neuropil or motion shared across ROIs.
- **Inferring inhibition from a decrease in ΔF/F** when the baseline was too low to show a decrease.
- **Treating one-photon miniscope ROIs as clean single cells**. Background is large, and source extraction (CNMF-E) decides what is a "cell".

## Vocabulary to expand
GCaMP (genetically encoded calcium indicator; 6s/6f/7/8 variants: slow/fast) · jRGECO (red indicator) · ΔF/F (fluorescence change over baseline) · F0 (baseline fluorescence) · z-score · two-photon microscopy · one-photon miniscope · field of view (FOV) · ROI (region of interest) · neuropil · motion correction (rigid / non-rigid) · source extraction / segmentation (Suite2p, CaImAn, CNMF, CNMF-E) · deconvolution / inferred spikes · transient · event-aligned · trial-averaged · peri-event time histogram · responsive / selective neurons · shuffle control · cross-registration across days · Cre line · AAV · head-fixed · GRIN lens.

## Example callout script
> ① The grey image is the view through the microscope in layer 2/3 of motor cortex. Each outlined shape is one neuron the software tracked, 412 in this mouse.
> ② Below are 8 example neurons. Each spike in a line means the neuron's calcium went up, which usually means it fired a burst of action potentials. The vertical bar is a 100% increase.
> ③ The blue stripes mark when the mouse pressed the lever. Neurons 1 to 4 light up at every press, and neurons 5 to 8 don't.
> ④ The heatmap shows all 412 neurons, one per row, lined up on the lever press (dashed line). Rows were sorted using half the trials and displayed with the other half, so the diagonal pattern is real, not a sorting artefact.
> ⑤ Panel D: the proportion of press-responsive neurons goes from about 15% on day 1 to 35% on day 7, measured in 6 mice. The evidence is the 6 mice, not the thousands of cells.
> ⑥ Keep in mind this is calcium, a slowed-down echo of spiking. It shows which cells were active around the press, not their exact firing.

## Plain-language one-liner
Each line is a neuron's "glow" going up when it's active. Look at when the glows line up with the event, and judge the result by the number of animals, not the number of neurons.

## Sources
- Chen TW et al. (2013). Ultrasensitive fluorescent proteins for imaging neuronal activity. *Nature* 499:295–300. doi:10.1038/nature12354
- Pachitariu M et al. (2017). Suite2p: beyond 10,000 neurons with standard two-photon microscopy. *bioRxiv*. doi:10.1101/061507
- Pnevmatikakis EA et al. (2016). Simultaneous denoising, deconvolution, and demixing of calcium imaging data. *Neuron* 89:285–299. doi:10.1016/j.neuron.2015.11.037
- Stringer C, Pachitariu M (2019). Computational processing of neural recordings from calcium imaging data. *Curr Opin Neurobiol* 55:22–31. doi:10.1016/j.conb.2018.11.005
- Huang L et al. (2021). Relationship between simultaneously recorded spiking activity and fluorescence signal in GCaMP6 transgenic mice. *eLife* 10:e51675. doi:10.7554/eLife.51675
- Kriegeskorte N, Simmons WK, Bellgowan PSF, Baker CI (2009). Circular analysis in systems neuroscience: the dangers of double dipping. *Nat Neurosci* 12:535–540. doi:10.1038/nn.2303
- Lazic SE (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? *BMC Neurosci* 11:5. doi:10.1186/1471-2202-11-5
- Aarts E et al. (2014). A solution to dependency: using multilevel analysis to accommodate nested data. *Nat Neurosci* 17:491–496. doi:10.1038/nn.3648

## Real open-access example
- **Cell 2023**, doi:10.1016/j.cell.2023.03.025 (PMC10156177), **Figure 3**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC10156177
- *What it shows (from the caption):* In vivo two-photon calcium imaging (GCaMP) of Rbp4-Cre neurons, showing two phases of increased spontaneous activity. ROI-based traces are shown.
- *Apply this guide:* Check how ROIs were defined, the neuropil correction, and whether 'active' neurons were selected on the same data later used to compare phases.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
