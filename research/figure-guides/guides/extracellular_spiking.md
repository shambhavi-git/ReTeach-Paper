---
id: extracellular_spiking
name: Extracellular units: rasters and PSTHs
family: neuro_phys_behav
related: [calcium_imaging, tuning_maps, population_decoding, opto_chemogenetic]
areas: [neurobiology]
---

# Extracellular units: rasters and PSTHs

## What it is
Electrodes in the brain (tetrodes, silicon probes, Neuropixels, multi-electrode arrays) pick up the action potentials of nearby neurons. Spike sorting assigns each detected spike to a putative neuron, a **"unit"**. The two canonical displays are:
- **The raster plot**: one row per trial, one tick per spike, with time aligned to an event (stimulus onset, cue, lever press, laser on) at time 0. Trials are often sorted or colour-grouped by condition.
- **The PSTH (peri-stimulus time histogram)**: spikes counted in time bins, averaged across trials and converted to firing rate (spikes/s, Hz), usually drawn beneath the raster with a shaded SEM band.

Around these you'll also see waveform insets (the unit's average spike shape on several channels), autocorrelograms, population heatmaps of z-scored PSTHs (one row per unit), and cell-type labels from waveform width or optotagging.

## What question it answers
"When and how strongly does this neuron (or population) change its firing in relation to an event, and does that response differ between conditions?" Spikes are measured directly with millisecond precision, so this is the method for **timing** claims (latency, phase locking, sequence order) and for fast-spiking activity that calcium imaging smooths over.

## How to read it, step by step
1. **Find time 0 and what it is.** Read the x-axis range. Is there a pre-event baseline (e.g., −500 to 0 ms) long enough to show what "normal" firing looks like?
2. **Read the raster before the PSTH.** Is the response consistent across trials (a vertical band of ticks in most rows) or driven by a few trials with bursts? A PSTH can hide that a "response" is present in 20% of trials.
3. **Check how trials are ordered.** If sorted by a behavioural variable (reaction time), a curved band shows locking to that variable, not to time 0. Re-aligning on that variable is the proper test.
4. **Read the PSTH's y-axis and bin width.** Baseline rate tells you the cell's character (fast-spiking interneurons fire at tens of Hz, many pyramidal cells at under 5 Hz). A change from 1 to 3 Hz is "3-fold" but only a few extra spikes. Wide bins or heavy smoothing (Gaussian kernels) blur latency.
5. **Look at the waveform and isolation evidence.** Is it a well-isolated single unit (stable waveform, clean refractory period in the autocorrelogram, quality metrics) or multi-unit activity (MUA)? Claims about *a neuron* need single units.
6. **For population heatmaps**, check the normalisation (z-score vs baseline, or peak-normalised) and how units were sorted. As with calcium heatmaps, sorting on the displayed trials creates artificial structure.
7. **Find the unit and animal counts**: "87 units from 4 rats" and how many units per session. Then check whether the examples shown are typical (what fraction of units behaves like this).
8. **For optotagging** (identifying cell type by short-latency light-evoked spikes), check that the latency is short (a few ms), the jitter is low, and the light-evoked waveform matches the spontaneous one.

## Required controls, and what's missing if they're absent
- **Spike-sorting quality metrics reported per unit**: isolation distance, L-ratio, refractory-period violations (ISI < ~1.5 to 2 ms), amplitude stability across the session (Hill et al. 2011). Without them, "single units" may be mixtures, and opposite-tuned neurons may be averaged together.
- **Drift handling** for long or chronic recordings (drift correction, unit tracking criteria). Units can be lost or gained as the probe moves.
- **Histological verification of probe location** (dye-coated tracks, electrolytic lesions, atlas registration). Without it, the brain region claim rests on stereotaxic coordinates alone.
- **A null for "responsive"**: comparison against a pre-event baseline window with correction for the number of units and windows, or a shuffle. Without it, some units will look responsive by chance.
- **Movement and arousal controls** (video, EMG, pupil, licking). Much activity in many regions tracks movement (see `behavior_assay`).
- **For optogenetic manipulation during recording**: light-only controls in opsin-negative animals (light can heat tissue and evoke artefacts), and electrical artefact checks (photoelectric artefact at light onset).

## Statistics and n conventions
- **Units from the same animal and session are not independent.** Population claims ("40% of units respond") should be supported per animal or with mixed models (Aarts et al. 2014). Check that one animal doesn't contribute most of the units.
- **Firing rates are counts**: Poisson-like at best, often over-dispersed. Use appropriate tests (Wilcoxon signed-rank on baseline vs response, GLMs, permutation tests), and correct for multiple windows and units (Kass et al. 2005).
- **Trial-averaged PSTHs hide trial-to-trial variability.** A smooth ramp in the average may be abrupt steps at different times on single trials.
- **Smoothing and binning choices change latency estimates.** Latency should be defined by a stated criterion (first bin exceeding baseline + k SD for N consecutive bins).
- **Classification of cell type by waveform** (narrow = putative interneuron) is probabilistic and region-dependent. Optotagging or juxtacellular labelling is ground truth.

## Common pitfalls and overclaims
- **Multi-unit activity described as "a neuron".**
- **Cherry-picked example units.** The paper should state the fraction of units with this response pattern.
- **"Encodes" claims from a correlation with one variable** without regressing out co-varying ones (movement, reward expectation, time in trial).
- **Selection bias in recordings**: sorters and electrodes favour large, high-firing neurons, so populations over-represent them, and sparse-firing cells are under-sampled.
- **Latency or ordering claims** at a resolution finer than the smoothing kernel.
- **Light artefacts mistaken for optogenetically evoked spikes**: the very short latency of an artefact is also what a real optotag looks like, so waveform comparison is essential.
- **Pooling across days** with chronic probes without showing the same units are tracked.

## Vocabulary to expand
single unit vs multi-unit activity (MUA) · spike sorting (Kilosort, MountainSort) · isolation distance / L-ratio · refractory period · ISI (inter-spike interval) · autocorrelogram · waveform (trough-to-peak width) · raster · PSTH (peri-stimulus time histogram) · firing rate (Hz) · baseline · z-score · latency · jitter · phase locking · LFP · tetrode · silicon probe · Neuropixels · optotagging · putative pyramidal / fast-spiking interneuron · drift · histology/probe track.

## Example callout script
> ① Each row is one trial and each tick is one spike from the same neuron. Time 0 (dashed line) is when the tone played.
> ② Before the tone, ticks are sparse, about 2 spikes per second. Right after it, a dense band appears in almost every row, so the neuron responds reliably, not just on a few trials.
> ③ The graph underneath adds up all trials into a firing rate. It jumps to about 25 spikes per second within 20 milliseconds of the tone.
> ④ Blue rows are trials where the mouse later licked, and grey rows are trials where it didn't. The response is stronger on lick trials, which is the paper's claim.
> ⑤ The small inset shows the spike's shape on 4 recording sites. It stays the same throughout, and the gap after each spike (right inset) shows it's a single neuron, not several mixed together.
> ⑥ This is one example. Panel E says 31 of 120 neurons from 5 mice behave like this.

## Plain-language one-liner
Each tick is a neuron "firing", lined up on an event. A dense column of ticks right after time 0 means the neuron reliably reacts, and the graph below shows how strongly.

## Sources
- Kass RE, Ventura V, Brown EN (2005). Statistical issues in the analysis of neuronal data. *J Neurophysiol* 94:8–25. doi:10.1152/jn.00648.2004
- Hill DN, Mehta SB, Kleinfeld D (2011). Quality metrics to accompany spike sorting of extracellular signals. *J Neurosci* 31:8699–8705. doi:10.1523/JNEUROSCI.0971-11.2011
- Harris KD, Quian Quiroga R, Freeman J, Smith SL (2016). Improving data quality in neuronal population recordings. *Nat Neurosci* 19:1165–1174. doi:10.1038/nn.4365
- Jun JJ et al. (2017). Fully integrated silicon probes for high-density recording of neural activity. *Nature* 551:232–236. doi:10.1038/nature24636
- Aarts E et al. (2014). A solution to dependency: using multilevel analysis to accommodate nested data. *Nat Neurosci* 17:491–496. doi:10.1038/nn.3648
- Kriegeskorte N et al. (2009). Circular analysis in systems neuroscience: the dangers of double dipping. *Nat Neurosci* 12:535–540. doi:10.1038/nn.2303

## Real open-access example
- **Neuron 2025**, doi:10.1016/j.neuron.2025.09.012 (PMC7618225), **Figure 4**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC7618225
- *What it shows (from the caption):* Dual-site tetrode ensemble recording of CA1 and CA3 principal cells, comparing firing responses to two classes of sharp-wave ripples (rasters and firing rates).
- *Apply this guide:* Look for the unit isolation-quality metrics, how many units came from each animal, and whether the event classes were defined independently of the firing being compared.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
