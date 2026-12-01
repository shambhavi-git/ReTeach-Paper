---
id: patch_clamp
name: Patch-clamp / intracellular electrophysiology traces
family: neuro_phys_behav
related: [bar_dot_plot, cumulative_distribution, opto_chemogenetic]
areas: [neurobiology]
---

# Patch-clamp / intracellular electrophysiology traces

## What it is
A glass pipette seals onto a single cell (usually a neuron in an acute brain slice or culture), and in whole-cell mode it gives electrical access to the cell's interior. Two modes:
- **Current clamp**: inject current, record **voltage**, i.e. membrane potential, action potentials, EPSPs/IPSPs and firing patterns.
- **Voltage clamp**: hold the voltage, record **current** in pA, i.e. synaptic currents (EPSCs, IPSCs, miniature events) and ion-channel currents.

Figures show raw **traces with scale bars instead of axes** (e.g. "20 mV, 100 ms" or "50 pA, 20 ms"), often with the stimulus protocol drawn beneath (current steps, a stimulation artefact, a blue bar for light). Summaries include firing frequency vs injected current (F–I curves), I–V curves, paired-pulse ratios, time courses of LTP/LTD (normalised fEPSP slope over 60 min), and mEPSC frequency and amplitude as bar plots and cumulative distributions.

## What question it answers
- **Intrinsic excitability**: does the cell fire more or less for a given input (rheobase, F–I slope, input resistance, AP threshold)?
- **Synaptic strength**: how big are synaptic responses, and is a change pre- or postsynaptic?
- **Plasticity**: does strength change after an induction protocol (LTP, LTD)?
- **Circuit connectivity**: does stimulating input X (optogenetically or electrically) evoke a response in cell Y, and is it monosynaptic?

## How to read it, step by step
1. **Identify the mode and the units from the scale bars.** mV means current clamp, pA means voltage clamp. Note the holding potential (−70 mV isolates EPSCs near the GABA-A reversal, 0 mV isolates IPSCs) and any blockers in the bath (TTX for minis, picrotoxin/gabazine for excitatory-only, NBQX/APV).
2. **Look at the stimulus line** (step size, light pulse, stimulation artefact) and align the response to it. The latency from stimulus to response matters for monosynaptic claims.
3. **Compare the control trace with the experimental trace at the same scale.** Traces are sometimes overlaid in black and colour. Ask whether the example looks like the average in the summary panel.
4. **For F–I curves**, read across the injected-current axis. A leftward shift or steeper slope means hyperexcitability. Check whether resting potential or input resistance also changed, which would mechanically explain it.
5. **For minis (mEPSC/mIPSC)**, separate frequency from amplitude. The classic heuristic: a frequency change suggests presynaptic release probability or synapse number, and an amplitude change suggests postsynaptic receptor number or properties. It's a heuristic, not a proof (silent synapses, dendritic filtering).
6. **For paired-pulse ratio (PPR)** (second response / first at short interval), a PPR change accompanying a change in strength argues for a presynaptic locus. An unchanged PPR suggests a postsynaptic change.
7. **For LTP/LTD time courses**, look at the baseline stability (at least 10 to 20 min flat), the post-induction plateau rather than the first minutes (post-tetanic potentiation), and the window where statistics were taken.
8. **For connectivity**, check for TTX + 4-AP rescue of light-evoked responses. That tests whether the connection is monosynaptic.

## Required controls, and what's missing if they're absent
| Control or report | Why it matters | If it's absent |
|---|---|---|
| Series (access) resistance monitored, with an exclusion criterion (e.g., < 20 to 25 MΩ, < 20% change) | High or changing Rs filters and shrinks currents and slows kinetics | Amplitude and kinetics differences may be recording quality, not biology |
| Liquid junction potential stated (corrected or not) | Shifts all voltages by several mV | Threshold and resting-potential comparisons across papers are off |
| Cell identity (morphology fill, reporter line, firing pattern, post hoc staining) | "Pyramidal cell" vs interneuron changes interpretation | Mixed populations averaged |
| Pharmacological isolation (blockers stated) | Defines which current is measured | "EPSC" may contain IPSC components |
| Stable baseline and time-matched controls in plasticity experiments | Rundown or washout mimics LTD | "Depression" may be rundown |
| Opsin-negative or light-only controls for optogenetic stimulation | Rules out light artefacts and heating | Spurious responses |
| Blinding to genotype during recording and analysis | Experimenters choose which cells to patch | Selection bias |

## Statistics and n conventions
- **The typical report is "n = 14 cells from 5 mice".** The cells are nested in animals and slices. Analysing cells as independent is pseudoreplication, common in slice electrophysiology (Lazic 2010). Good papers report both counts, keep the cells-per-animal balanced, and use mixed models or animal-level averages (Aarts et al. 2014).
- **Cumulative distributions of mini amplitudes** that pool thousands of events across cells, compared with Kolmogorov–Smirnov, give tiny p-values from huge n. The appropriate test is on per-cell medians or means.
- **Plasticity**: statistics should be on the average of a defined late window (e.g., 50 to 60 min) per cell or slice, with the control pathway or control slices run interleaved.
- **Report** resting membrane potential, input resistance, capacitance and Rs per group, to show groups were comparable in recording quality.

## Common pitfalls and overclaims
- **The representative trace is the best cell.** Compare its amplitude with the group mean.
- **Pre vs post locus claimed from a single measure** (frequency alone, or PPR alone). Converging evidence is needed (PPR, variance–mean analysis, CV analysis, release probability with MK-801 block).
- **Space-clamp error**: in neurons with large dendrites, voltage clamp at the soma doesn't control distal dendrites, so distal synaptic currents are attenuated and kinetically slowed. Conclusions about dendritic synapses from somatic recordings are limited.
- **"Hyperexcitable"** from more spikes per current step when input resistance increased because the cell is smaller or unhealthier.
- **Slice health and age**: juvenile slices (P14 to P21) are easier to record, but the results may not apply to adults.
- **Washout of intracellular factors** in whole-cell mode, which affects plasticity (LTP fails after long whole-cell times). Perforated patch avoids it.
- **"Monosynaptic"** claimed from short latency alone, without TTX/4-AP.

## Vocabulary to expand
whole-cell / cell-attached / perforated patch · current clamp vs voltage clamp · holding potential · series (access) resistance (Rs) · input resistance (Rin) · capacitance (Cm) · resting membrane potential (RMP) · rheobase · F–I curve · action potential (AP) threshold, half-width, afterhyperpolarisation (AHP) · EPSC / IPSC / EPSP / IPSP (excitatory/inhibitory postsynaptic current/potential) · sEPSC / mEPSC (spontaneous / miniature) · TTX (tetrodotoxin) · NBQX, APV (AMPA, NMDA receptor blockers) · picrotoxin / gabazine (GABA-A blockers) · AMPA/NMDA ratio · paired-pulse ratio (PPR) · LTP / LTD · fEPSP (field EPSP) slope · liquid junction potential · space clamp · acute slice · ACSF.

## Example callout script
> ① No axes here, so read the scale bars: up-down is 20 picoamps of current, left-right is 1 second. These are currents through receptors at the cell's synapses.
> ② Each small downward blip is one "mini", the response to a single packet of neurotransmitter, recorded with TTX blocking normal firing.
> ③ Top trace is a control neuron, bottom is a knockout. The knockout has noticeably fewer blips, but each blip is about the same size.
> ④ Panel B quantifies it: frequency drops about 50%, and amplitude is unchanged. That pattern usually points to the *sending* side (fewer release events or fewer synapses), not the receiving side.
> ⑤ Panel C supports this from a second angle. The paired-pulse ratio is higher in the knockout, as expected if each release site is less likely to fire.
> ⑥ The n is 18 cells from 5 control mice vs 16 cells from 5 knockouts. Check that the statistics respect the 5 mice.

## Plain-language one-liner
These squiggles are tiny electrical signals from one neuron. Compare how often and how big the blips are between control and treated cells, and check how many animals the cells came from.

## Sources
- Hamill OP, Marty A, Neher E, Sakmann B, Sigworth FJ (1981). Improved patch-clamp techniques for high-resolution current recording from cells and cell-free membrane patches. *Pflügers Arch* 391:85–100. doi:10.1007/BF00656997
- Neher E (1992). Correction for liquid junction potentials in patch clamp experiments. *Methods Enzymol* 207:123–131. doi:10.1016/0076-6879(92)07008-C
- Zucker RS, Regehr WG (2002). Short-term synaptic plasticity. *Annu Rev Physiol* 64:355–405. doi:10.1146/annurev.physiol.64.092501.114547
- Lazic SE (2010). The problem of pseudoreplication in neuroscientific studies: is it affecting your analysis? *BMC Neurosci* 11:5. doi:10.1186/1471-2202-11-5
- Aarts E et al. (2014). A solution to dependency: using multilevel analysis to accommodate nested data. *Nat Neurosci* 17:491–496. doi:10.1038/nn.3648
- Molecular Devices. *The Axon Guide: A Guide to Electrophysiology and Biophysics Laboratory Techniques* (3rd ed., 2012). Industry reference for amplifier, series-resistance and junction-potential practice.

## Real open-access example
- **Cell 2019**, doi:10.1016/j.cell.2018.12.037 (PMC6424821), **Figure 6**. Open access via Europe PMC: https://europepmc.org/article/PMC/PMC6424821
- *What it shows (from the caption):* Whole-cell patch-clamp recordings of nucleus accumbens fast-spiking interneurons and medium spiny neurons during optogenetic stimulation of dCA1 ChR2-eYFP axons. EPSCs, EPSPs and IPSCs are reported.
- *Apply this guide:* Read the scale bars (pA/mV and ms) instead of axes. Check cells per animal, and whether a short-latency response that TTX abolishes and TTX + 4-AP restores was shown before calling a connection monosynaptic.
- *Selection note:* chosen from the caption corpus by keyword match. The caption was read, but the image was not checked against this guide.
