# Senior researchers: what they struggle with when reading and evaluating literature

Research for ReTeach Paper, compiled 2026-12-01. The audience is professors and PIs with 15–20+ years of experience, journal editors, reviewers and core-facility heads in neuroscience, biotech and bioinformatics. This file feeds section E of [docs/USP.md](../../docs/USP.md).

## How to read this file

- **Evidence grades.**
  - **Strong** means quantitative data from peer-reviewed studies or large surveys.
  - **Moderate** means smaller studies, publisher surveys or consistent expert commentary.
  - **Weak** means anecdote, a single source or inference.
- **Quotes are verbatim and under 25 words.** Paraphrases are marked as such.
- **Gaps in the sources.** Reddit (r/AskAcademia, r/professors, r/labrats) **could not be fetched**: the site blocks automated access, and web search returned no thread pages. I also did not collect X/Twitter or Bluesky threads. So "PI voice" quotes here come from Nature, *Times Higher Education* (THE), Chemistry World and The Scholarly Kitchen, not from forums. Forum mining is still worth doing by hand before we commit to features.
- **Figures I computed myself:**
  - PubMed counts from NCBI E-utilities (`YYYY[dp]`): 1,258,051 records for 2015, 1,740,224 for 2024 and 1,882,592 for 2025.
  - bioRxiv counts from `api.biorxiv.org/sum/y`: 43,632 new preprints in 2024, 49,318 in 2025, and about 4,000–5,200 per month during 2026.

---

## 1. Pain points ranked by evidence

| Rank | Pain point | Evidence that the problem exists | Evidence that seniors *feel* it and want a tool |
|---|---|---|---|
| 1 | Volume: keeping up, and telling what's genuinely new | Strong | Moderate |
| 2 | Peer-review and grant-review workload | Strong | Strong (they already use AI despite the bans) |
| 3 | Spotting problems: integrity, statistics, fake or retracted citations | Strong | Moderate |
| 4 | Not trusting AI output (overgeneralisation, weak on figures) | Strong | Strong |
| 5 | Reading outside their own expertise (methods, interdisciplinary panels) | Moderate | Moderate |
| 6 | Miscitation: does the cited paper actually support the claim? | Strong | Weak to moderate |
| 7 | Reproducibility and reusing methods | Strong | Moderate |
| 8 | Time fragmentation and administrative load | Moderate | Moderate |
| 9 | Supervision, journal clubs, teaching | Moderate (on the student side) | Weak to moderate |
| 10 | Grant significance arguments and how consensus has shifted | Weak (inferred) | Weak |
| 11 | Tracking competing labs and scooping | Moderate (the fear is overestimated) | Weak |

### 1. Volume: keeping up and identifying what's new (strong)

- **Output keeps growing.** PubMed indexed about 1.26 M records in 2015 and about 1.88 M in 2025, roughly 50% growth (my E-utilities counts). bioRxiv added 49,318 new preprints in 2025, against 43,632 in 2024 ([bioRxiv API](https://api.biorxiv.org/sum/y/json)).
- **The growth outpaces the workforce.** Scopus and Web of Science article counts in 2022 were about 47% above 2016, growing "far faster than the number of practising scientists" (paraphrase of [Hanson et al., *Quantitative Science Studies* 2024, "The strain on scientific publishing"](https://arxiv.org/abs/2309.15884)).
- **Reading time has hit a ceiling.** Tenopir's surveys show articles read per year rising from about 150 (1977) to about 264 (2012), then flattening. Time per article fell from 48 to about 30 minutes ([Nature 2014](https://www.nature.com/articles/nature.2014.14658); [Tenopir, D-Lib 2008](https://www.dlib.org/dlib/november08/tenopir/11tenopir.html)). The authors suggest the time available for reading "may be approaching a ceiling" (paraphrase).
- **Voices:**
  - "Let's face it, there's never enough time to read." Helen Sword, professor, University of Auckland ([THE, 2019](https://www.timeshighereducation.com/node/677844))
  - "There is just too much content published." Oliver Jones, associate professor, RMIT ([same THE piece](https://www.timeshighereducation.com/node/677844))
  - "'Read' here, for the most part, actually means skimmed." Nessa Carson, chemist ([Chemistry World, 2019](https://www.chemistryworld.com/opinion/how-many-papers-do-you-read-a-week/3009892.article))
  - Paraphrase: a researcher who could scan the day's literature in about an hour now needs two to three hours ([Landhuis, Nature 535, 2016, "Information overload"](https://www.nature.com/articles/nj7612-458a.pdf)).
- **What is not well evidenced:** I found no study that measures how hard seniors find it to judge *novelty relative to prior work*. That pain is plausible, and it is the same skill a reviewer is asked to exercise, but it is inferred.

### 2. Peer-review and grant-review workload (strong)

- **Scale.** Reviewers spent more than 100 million hours on peer review in 2020, and US reviewers' time was worth over $1.5 B ([Aczel, Szaszi & Holcombe, *Research Integrity and Peer Review* 2021](https://pmc.ncbi.nlm.nih.gov/articles/PMC8591820)).
- **Fatigue.** Editors needed 1.9 invitations per completed review in 2013 and 2.4 in 2017 ([Publons 2018, via Nature Index](https://www.nature.com/nature-index/news/peer-reviewers-unmasked-largest-global-survey-reveals-trends)). In a 2024 log study, senior emergency-medicine faculty received "copious peer review requests and declined or ignored many" ([eScholarship](https://escholarship.org/uc/item/97b8m25v)). Caveat: busyness explains more declines than fatigue as such ([APSR survey](https://resolve.cambridge.org/core/product/9D9B9CAD5FE19E9411CB4FE936BEAE74/core-reader)).
- **Funders are strained.** NIH moved all peer review into CSR in 2025, and the new study sections are being carved out of existing ones, which are "now oversubscribed" ([NIH Nexus 2026](https://grants.nih.gov/news-events/nih-extramural-nexus-news/2026/04/one-year-later-how-centralized-nih-peer-review-is-strengthening-efficiency-competition-and-transparency)).
- **Reviewers already use AI, often against policy. This is the strongest demand signal in this file.**
  - 53% of reviewers use AI tools ([Frontiers, Dec 2025, n=1,645](https://www.frontiersin.org/news/2025/12/15/most-peer-reviewers-now-use-ai-and-publishing-policy-must-keep-pace)).
  - In IOP Publishing's 2025 survey, 32% admit using AI in review. About 13% upload "entire manuscripts into AI chatbots to summarise or digest them" ([IOP 2025](https://ioppublishing.org/ai-and-peer-review-2025-discussion/); [THE](https://www.timeshighereducation.com/news/researchers-polarised-over-use-ai-peer-review)).
  - The most common use is **summarising and digesting the manuscript**. That is a *reading* job, exactly what ReTeach Paper does, and it is exactly what the policies forbid for unpublished work.
- **Backlash against AI-written reviews.**
  - An AI-assisted review "will result in uniform, uncontroversial and ordinary research." Cornel Nesseler, professor ([THE, July 2026](https://www.timeshighereducation.com/opinion/ai-assisted-reviews-will-result-ordinary-uncontroversial-research))
  - 57% of IOP respondents would be unhappy if a reviewer used generative AI on their paper ([THE](https://www.timeshighereducation.com/news/researchers-polarised-over-use-ai-peer-review)).

### 3. Spotting problems: integrity, statistics and fake citations (strong)

- **Image duplication.** 3.8% of 20,621 biomedical papers had "at least one figure containing inappropriate duplications", and about half of those suggested deliberate manipulation ([Bik, Casadevall & Fang, mBio 2016](https://pmc.ncbi.nlm.nih.gov/articles/PMC4941872)).
- **Reviewers miss most errors.** BMJ reviewers found on average 2.58 of 9 major errors that had been inserted deliberately. The authors' conclusion: "editors should not assume that reviewers will detect most major errors" ([Schroter et al., JRSM 2008](https://pmc.ncbi.nlm.nih.gov/articles/PMC2586872)).
- **Paper mills.**
  - Suspected paper-mill output is doubling every 18 months. Only about 25% of it will ever be retracted ([Richardson et al., PNAS 2025, via Retraction Watch](https://retractionwatch.com/2025/08/04/fighting-coordinated-publication-fraud-is-like-emptying-an-overflowing-bathtub-with-a-spoon-study-coauthor-says/)).
  - "There's probably no publisher left today that hasn't published a fake article." Anna Abalkina ([Retraction Watch 2025](https://retractionwatch.com/2025/02/01/weekend-reads-invasion-of-the-journal-snatchers-our-paper-mill-investigation-highly-cited-highly-retracted)).
  - More than 10,000 retractions in 2023, a record ([IFLScience, summarising a Nature analysis](https://www.iflscience.com/10000-research-papers-were-retracted-in-2023-breaking-annual-records-72071)).
- **Fake, AI-generated references.**
  - A Nature analysis with Grounded AI estimates that tens of thousands of 2025 papers contain invalid AI-generated references (about 2.6% of 2025 papers, against about 0.3% in 2024) ([Nature d41586-026-00969-z, via reprint](https://research.bidmc.org/files/centerforcareerdevelopment/files/documents/hallucinations.pdf)).
  - Fabricated references in PubMed Central papers rose from 1 paper in 2,828 (2023) to 1 in 458 (2024), and 98.4% of those papers were not retracted ([Lancet audit, via Fortune](https://fortune.com/2026/05/24/ai-hallucinations-scientific-research-authors-medical-journal-treatment/)).
  - "It looks real to a human being, but is not actually a reference to a real thing." Joe Shockman, Grounded AI (same Nature piece)
- **Statistical errors.** Half of psychology papers contain at least one inconsistent p-value, and one in eight has a gross inconsistency ([Nuijten et al. 2016](https://link.springer.com/article/10.3758%2Fs13428-015-0664-2)). This is psychology data; I found no equivalent figure for biology.

### 4. Not trusting AI output (strong; this is the gate for seniors)

- **Trust is low and seniors are the most cautious group.**
  - Only 22% of researchers think AI tools are currently trustworthy. 39% call them unreliable ([Elsevier, *Researcher of the Future*, 2025, n=3,200](https://www.elsevier.com/about/press-releases/elseviers-global-survey-of-3-000-researchers-reveals-less-than-half-have)).
  - Late-career researchers are more cautious about AI: 41% have used it, against 57% of early-career researchers ([Wiley 2024, via eWeek](https://www.eweek.com/news/ai-usage-researchers-wiley-study)).
  - Junior researchers are more positive than senior colleagues ([IOP 2025](https://ioppublishing.org/ai-and-peer-review-2025-discussion/)).
- **What would build trust.** Respondents asked for "transparency and clear citations" (59%), up-to-date literature (55%) and human validation (49%) ([Elsevier 2025](https://www.elsevier.com/en-us/insights/confidence-in-research/researcher-of-the-future)). 64% cite hallucinations as a barrier ([Wiley 2025](https://newsroom.wiley.com/press-releases/press-release-details/2025/AI-Adoption-Jumps-to-84-Among-Researchers-as-Expectations-Undergo-Significant-Reality-Check/default.aspx); the 64% figure comes via a secondary source).
- **Researchers don't trust AI companies with data.** Only 8% believe AI companies won't use their research data without permission ([OUP 2024 survey, via THE](https://www.timeshighereducation.com/news/use-ai-research-widespread-distrust-still-high-oup)).
- **Known failure modes that an expert will catch quickly:**
  - **Overgeneralisation.** LLM summaries were "nearly five times more likely to contain broad generalizations" than expert summaries. Prompting for accuracy did not fix this ([Peters & Chin-Yee, R. Soc. Open Sci. 2025](https://www.uu.nl/en/news/most-leading-chatbots-routinely-exaggerate-science-findings)).
  - **Figures.** An expert panel found LLMs "totally incapable" at engaging with data visualisation. Eun-Ah Kim, Cornell ([PNAS study, March 2026](https://news.cornell.edu/node/332605)). **This is ReTeach Paper's thesis, independently confirmed.**
  - **Lost detail.** One researcher said AI tools "tend to lose some info that may be pivotal" ([Nature 2023](https://www.nature.com/articles/d41586-023-01907-z)).

### 5. Reading outside their own expertise (moderate)

- **Interdisciplinary proposals fare worse.** In the Australian Research Council's Discovery programme, interdisciplinary distance "is consistently negatively correlated with funding success" ([Bromham et al., Nature 2016](https://researchportalplus.anu.edu.au/en/publications/interdisciplinary-research-has-consistently-lower-funding-success/)). The cause is untested: it could be reviewer bias or proposal quality.
- **Distance from the reviewer's field changes scores.** A randomised evaluation found that reviewers scored proposals systematically differently by intellectual distance and penalised novelty ([Boudreau et al., Management Science 2016](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC5062254/)). Panels show "cognitive particularism" ([Oxley, Research Evaluation 2025](https://econpapers.repec.org/RePEc:oup:rseval:v:34:y:2025:i::p:rvaf037.)).
- **Specialists outside their area.** When specialists review outside their expertise, peer review becomes "a measure of reviewer comfort." Christopher Lee ([Nature blogs](https://blogs.nature.com/blog/perspective_peer_review_of_int/))
- **Computational methods are a specific gap.** In the PLOS/Mozilla pilot, "none of the reviewers felt able to assess whether the code implemented the science effectively" ([arXiv 1311.2412](https://arxiv.org/pdf/1311.2412)). Most biomedical reviewers lack formal statistical training ([PMC7529205](https://pmc.ncbi.nlm.nih.gov/articles/PMC7529205)).
- **Methods that experts themselves dispute.** Single-cell UMAP and t-SNE plots are argued to be "as arbitrary and misleading as the Picasso elephant" ([Chari & Pachter, PLOS Comp Biol 2023](https://pmc.ncbi.nlm.nih.gov/articles/PMC10434946)), and that is contested by [Lause et al. 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC11446450/). A neuro PI reading a single-cell paper cannot be expected to know this debate, and it is exactly the kind of thing a method reading guide should carry.
- **Gap in the evidence:** there is little first-person testimony from biology PIs about reading outside their field. The case rests on panel and review studies, not on PI complaints.

### 6. Miscitation (strong that it exists, weak that seniors ask for a fix)

- **About 25% of quotations are wrong.** A meta-analysis of medical journals found a total quotation-error rate of 25.4%, with 11.9% major errors where the cited source does not support the claim ([Jergas & Baethge, PeerJ 2015](https://peerj.com/articles/1364)). An update was published in 2025 ([Research Integrity and Peer Review](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12285159/)).
- **Citation distortion builds false consensus.** In one citation network, 94% of citations went to supportive primary papers, which created "unfounded authority". The same distortions were found in NIH grant text ([Greenberg, BMJ 2009](https://pubmed.ncbi.nlm.nih.gov/19622839/)). This matters directly for grant significance sections and review articles.
- **Citations to retracted work.** More than 1.1 M papers cite about 12,000 annulled studies, per Cabanac's Feet of Clay detector ([THE](https://www.timeshighereducation.com/node/741371)).

### 7. Reproducibility and reusing methods (strong)

- **Methods were never complete enough.** "None of the 193 experiments were described in sufficient detail in the original paper to enable us to design protocols" ([Errington et al., eLife 2021](https://elifesciences.org/articles/67995)).
- **Data and protocols needed changing.** Data could not be obtained for 68% of experiments, and 67% of protocols needed modification. This supports the USP's "reconstruct the full protocol" idea for lab heads and core-facility heads.

### 8. Time fragmentation and administrative load (moderate)

- **Administration eats research time.** PIs spend 44.3% of their research time on administrative tasks ([FDP Faculty Workload Survey 2018](https://sites.nationalacademies.org/cs/groups/pgasite/documents/webpage/pga_087667.pdf)). Only 45% of researchers say they have enough time for research ([Elsevier 2025](https://www.elsevier.com/about/press-releases/elseviers-global-survey-of-3-000-researchers-reveals-less-than-half-have)).
- **Reading in fragments.** "I do much of my reading incidentally, via Twitter, while doing other things like cooking dinner." Verity Archer, lecturer ([THE 2019](https://www.timeshighereducation.com/node/677844))
- **Mobile reading evidence is dated (mid-2010s).** Only about 18% read scholarly work on mobile devices monthly, and PDFs leave "graphs, tables and formulae unreadable" on phones ([THE](https://www.timeshighereducation.com/node/111294)). There is no recent data, so phone-first reading for seniors is a hypothesis.

### 9. Supervision, journal clubs and teaching (moderate on the student side, weak on the PI side)

- **AI use among students is near universal.** It rose from 66% to 92% of about 3,800 PhD students in a year. One professor says AI "should not replace" thinking ([Nature, March 2026](https://media.nature.com/original/magazine-assets/d41586-026-00843-y/d41586-026-00843-y.pdf)). Supervisors respond by asking for students' AI logs (Nature Careers essay, same source).
- **Journal clubs work when sustained.** They build critical-appraisal skill, and four sessions beat one, but most studies measure confidence rather than skill ([PMC review](https://pmc.ncbi.nlm.nih.gov/articles/PMC6935270)).
- **Gap in the evidence:** I found no study of how PIs *check* whether a student understood a paper. The need is inferred from the supervision literature and from AI-shortcut worries.

### 10. Grant significance and how consensus has shifted (weak)

- **Direct evidence is thin.** The closest is Greenberg's work on citation distortion in grant text (§6), together with the general volume problem. Treat this as a hypothesis to test in interviews.

### 11. Tracking competing labs and scooping (fear is overestimated)

- **The real risk is small.** Structural biologists estimated a 27% chance of being scooped; the actual rate was about 3%. Scooped papers lose about a quarter of their citations, not the 59% respondents expected. Racing lowered the quality of structures ([Hill & Stein, via Berkeley Haas 2025](https://newsroom.haas.berkeley.edu/research/how-the-fear-of-coming-in-second-hurts-scientific-progress/)).
- **Implication:** the fear is real but out of proportion to the risk. A "competitor tracker" would feed anxiety more than it solves a problem. It ranks low.

---

## 2. Existing tools and where they fall short

| Pain | Tools | Where they fall short |
|---|---|---|
| Volume and novelty | Google Scholar alerts, PubMed alerts, Semantic Scholar feeds, ResearchRabbit, Connected Papers, Elicit, Undermind, Consensus, ChatGPT, Gemini and Claude "deep research" | They find and rank papers; they don't judge *what changed relative to what the reader already knows*. Summaries overgeneralise ([Peters 2025](https://www.uu.nl/en/news/most-leading-chatbots-routinely-exaggerate-science-findings)). Undermind deliberately keeps summaries short. None reads figures well ([PNAS 2026](https://news.cornell.edu/node/332605)). Edinburgh advises against fully automated reviews ([guide](https://usher.ed.ac.uk/behavioural-research-uk/learning-resources/ai-lit-review)). |
| Peer-review load | Publisher-internal tools: Springer Nature's Snapp checks, and a Springer Nature + Google DeepMind reviewer-assistant **prototype** (Oct 2026) ([THE](https://timeshighereducation.com/news/google-deepmind-and-springer-nature-create-ai-peer-review-tool)). q.e.d Science, Reviewer3, OpenAIReview (UChicago). | Publisher tools are confined to one publisher, not shipped yet, and run on the editor's side. Reviewers using consumer chatbots break policy. q.e.d targets *authors* (bioRxiv pilot) and drew criticism for its unvalidated "QED score" ranking ([JMIR 2026](https://www.jmir.org/2026/1/e109605)). AI-written reviews are "overly positive" and generic ([Fichtl et al. 2026](https://arxiv.org/abs/2608.03581)). |
| Image problems | Proofig (Science journals, MDPI), ImageTwin (ASM and others), the STM Integrity Hub | Sold to publishers and checked at submission, not built into reading. Bik says both "have trouble" detecting AI-generated images ([THE](https://www.timeshighereducation.com/node/744437)). False positives on low-contrast images; human review is required ([ASM pilot](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC12505991/)). Vendor accuracy figures are not independently validated. |
| Paper mills | Problematic Paper Screener (tortured phrases and 8 other detectors; scans 130 M papers weekly), Clear Skies Papermill Alarm, STM Integrity Hub, Springer Nature's non-standard-phrase tool | Built for publishers and sleuths. The screener is a public website, not part of the reading flow. Its flags are signals that need human assessment. The Papermill Alarm is tuned to cancer research. |
| Statistics | statcheck, GRIM and SPRITE-style checks | statcheck parses **APA-format** results only. When it flags something it is right 60% of the time, and it catches 52% of true errors ([Wikipedia summary of validation](https://en.wikipedia.org/wiki/Statcheck)). Biology papers rarely report statistics in APA format, so it is close to useless for our corpus. Nothing checks n, error bars and the stated test in biology figures. |
| Retracted or questioned papers | Zotero + Retraction Watch, the PubPeer browser extension, RetractCheck, RedacTek, Feet of Clay | Fragmented across several plug-ins. Status flags with no explanation of *what was wrong* and *which conclusions it touches*. Crossref and PubMed retraction data are incomplete. |
| Fake references | Grounded AI's Veracity (publisher-facing), reference checkers | Built for publishers. Readers have no easy check. |
| Miscitation | scite (Smart Citations: supporting, contrasting, mentioning) | It classifies citation *statements* but does not verify that the cited paper actually contains the claim. Coverage is limited to full texts scite can access. |
| Methods and reproducibility | protocols.io, STAR Methods, Bio-protocol | Only works when authors deposit protocols. Nothing follows "as described previously [23]" chains. |
| Outside-field reading | General chatbots, NotebookLM, SciSpace, Explainpaper | Explain text, not figures. No method-specific "what an expert in this technique would check". Tone is aimed at novices. |
| Supervision | Journal Club apps, Perusall (social annotation), Hypothesis | Generic annotation tools. They don't show *which step of the argument* a student failed to grasp. |

---

## 3. Regulatory and confidentiality constraints for review use

### Funders

- **NIH: [NOT-OD-23-149](https://grants.nih.gov/grants/guide/notice-files/NOT-OD-23-149.html), June 2023, still in force.** NIH reaffirmed it in a [May 2026 Nexus reminder](https://www.grants.nih.gov/news-events/nih-extramural-nexus-news/2026/05/helpful-reminders-to-ensure-integrity-of-nih-supported-research-when-using-artificial-intelligence).
  - **What it covers:** uploading "content or original concepts from an NIH grant application, contract proposal, or critique to online generative AI tools violates…" the confidentiality rules.
  - **The stated reason:** AI tools have "no guarantee of where data are being sent, saved, viewed, or used in the future."
  - **The critique is included.** The reviewer's *own critique and notes* on an NIH application are covered too, so "upload only your own notes" is **not** a compliant route for NIH.
  - **Who it covers:** it extends to Advisory Council members. Reviewers certify it in their confidentiality agreement.
  - **One exception:** accessibility technology, disclosed to the Designated Federal Officer.
- **NIH applicants: [NOT-OD-25-132](https://www.grants.nih.gov/grants/guide/notice-files/NOT-OD-25-132.html), from the 25 Sep 2025 receipt date.**
  - Applications "substantially developed by AI" are not accepted.
  - Each PI is capped at 6 applications a year.
  - **Product consequence:** any grant-writing help must produce *evidence and reading*, not drafted prose.
- **NSF ([notice](https://www.nsf.gov/policies/ai/merit-review))**
  - Reviewers may not put proposal content or review information into non-approved generative AI tools.
  - Reviewers *may* use generative AI with **publicly available information**, so the public literature is allowed.
  - NSF runs some approved internal tools.
- **Others:**
  - NEH bars uploading applications to third-party platforms.
  - The Australian Research Council reportedly banned AI in assessment after ChatGPT-written reviews ([UTA summary](https://resources.uta.edu/research/policies-and-procedures/generative-artificial-intelligence.php); secondary source).
  - **I did not verify ERC, UKRI, Wellcome, DFG or HHMI.** Check them before targeting EU or UK panels.

### Journals and publishers

- **ICMJE** ([AI and reviewers](https://icmje.acponline.org/recommendations/browse/artificial-intelligence/ai-use-by-reviewers.html)):
  - "Editors, reviewers, or publishers should not upload submitted manuscript into AI systems where confidentiality cannot be assured without authors' explicit permission."
  - Reviewers must follow each journal's policy.
- **Springer Nature (including Nature)** ([policy](https://group.springernature.com/gp/group/ai/ai-guidance-for-our-researchers-and-communities); [editorial policy](https://www.nature.com/npjqi/editorial-policies/ai)):
  - Asks that "peer reviewers do not upload manuscripts into generative AI tools."
  - Reviewers must declare any AI that supported their evaluation.
  - The publisher is building its own secure tool (the DeepMind prototype).
- **Elsevier and Cell Press** ([reviewer policy](https://www.elsevier.com/about/policies-and-standards/the-use-of-generative-ai-and-ai-assisted-technologies-in-the-review-process); [Aug 2026 update](https://www.elsevier.com/connect/using-ai-in-peer-review-with-confidence)):
  - "Reviewers should not upload the material/manuscript or any part thereof into a generative AI tool."
  - The 2026 update allows **private** AI tools, meaning one that "does not retain, reuse, share or learn from the content submitted to it", for language and structure of the reviewer's *own* report. The manuscript itself must still not be pasted in.
  - Confidentiality also covers reports and correspondence.
- **Wiley:** prohibits uploading unpublished manuscripts to AI tools ([via IOP](https://ioppublishing.org/ai-and-peer-review-2025-discussion/)).
- **IOP:** AI allowed only to improve the language of the review report.
- **Science/AAAS and the JCI family:** prohibit AI use by reviewers ([JCI](https://jci.org/articles/view/214485); Science per secondary sources, because science.org blocked fetching).
- **Coverage:** 83% of high-impact journals have an explicit reviewer AI policy ([NISO 2026](https://www.niso.org/niso-io/2026/01/new-report-highlights-growth-use-ai-peer-reviewers)).

### What is allowed, and what a compliant design looks like

| Use | Status |
|---|---|
| Reading **published** papers and preprints, including those cited by the manuscript under review, with any tool | **Allowed.** Public information; NSF says so explicitly. |
| Learning a method or field to prepare for a review, using public literature only | **Allowed** |
| Uploading the manuscript or grant under review to a cloud AI | **Prohibited** by NIH, NSF, Springer Nature, Elsevier, Wiley, AAAS and IOP |
| Uploading the reviewer's own notes or critique to a cloud AI | **Prohibited for NIH** (the critique is named). Elsevier: only to a "private" tool, for language. Others: unclear, so assume no. |
| A fully local, on-device model processing the manuscript | **Grey zone.** NIH's ban is on generative AI in review as such, not just online tools, so no for NIH. Elsevier's "private tool" wording suggests possibly yes for language only, but the manuscript still may not be pasted in. Not a safe product claim. |
| A publisher-sanctioned enterprise tool | Allowed where the publisher provides it. This is a B2B route, long-term. |
| Free-text searches that encode the manuscript's unpublished idea | **Risky.** NIH bans sharing "original concepts", so searches are a leak path. |

**Design rules that follow:**

1. **Never accept unpublished manuscripts or grant applications in the product.** Say so on the upload screen, and block files that look like submissions, such as files with line numbers or "Confidential" watermarks.
2. **Review prep happens on the public literature only.** The reviewer enters DOIs or PMIDs of the cited or related *published* papers, never the manuscript. The tool builds a "context pack": the state of the field, what the key cited papers *actually* showed, how they fared after publication, and method reading guides.
3. **Don't log, retain or train on queries,** and make that verifiable. This matters because searches can leak "original concepts". Offer an ephemeral mode with no history.
4. **Don't generate review text.** It's banned in most places, critics loathe it, and it produces "overly positive", generic output.
5. **Treat a local model as a later option, not a promise.** It could be marketed only for journals whose policy allows private tools, and never for NIH, NSF or other federal panels.

---

## 4. Implications for ReTeach Paper

### What seniors will value (ranked by evidence × fit with our core)

1. **Expert brief.** Expert mode is a different rendering of the *same* analysis, not a separate product. See the design below.
2. **Integrity and provenance panel, built into the reading flow.** For the paper **and its reference list**:
   - retraction, correction and expression-of-concern status;
   - PubPeer threads;
   - whether each reference exists (catches fabricated references);
   - citations to retracted work;
   - statistical consistency where the data allow: does the n in the legend match the dots, does the stated test fit the design, are error bars defined.

   Present these as **flags with the reason and the conclusion they affect**, never as verdicts or scores. The specialist tools exist but are publisher-facing and scattered across plug-ins; nobody puts them in the reader's flow. The evidence of need is strong (§3 and §6).
3. **Claim–citation check.** For the paper's load-bearing claims, open the cited paper, if it is open access, and show the sentence or panel that supports the claim, or say "not found". This is the strongest overlap between senior and student needs: reviewers, grant writers and review-article authors need it, and so do students writing literature reviews. The quotation-error rate is about 25% (§6).
4. **"Outside my field" mode.** The full step-by-step walkthrough, but it *assumes biology fluency* and teaches only the unfamiliar method, plus "what an expert in this method would check". Examples:
   - single-cell: doublets, batch effects, and why UMAP distances shouldn't be over-read;
   - cryo-EM: global versus local resolution, the FSC curve;
   - fibre photometry: motion and isosbestic controls.

   This reuses the figure-type reading guides directly.
5. **Context pack for compliant review prep** (§3). Built only from published literature: what the cited prior work actually showed, what has happened to it since, and what changed in the field. It is the legal version of what 13% of reviewers do illegally today.
6. **Delta digest against the reader's own work.** Seed it from ORCID and the PI's own papers. Each week: "3 of 41 new papers in your area change something. Here's what and why." Allow "nothing important this week". The pain is strong; the risk is becoming another alert flood, so cap the digest and rank ruthlessly.
7. **Supervision pack.**
   - Share a walkthrough with a student.
   - Add checkpoint questions per step.
   - **Opt-in** aggregate view of the steps where the lab struggled.
   - Journal-club handout with likely questions.

   Students get the same value regardless. The evidence for PI demand is weaker, so build it after 1 to 5.
8. **Protocol reconstruction** (already USP A). Core-facility and lab heads gain the most; Errington's finding that none of 193 experiments was reproducible from the paper gives it a strong evidential base.

### Expert mode design

The principle comes from the **expertise reversal effect**: guidance that helps novices *hinders* experts by adding redundant load ([Kalyuga 2007](https://link.springer.com/article/10.1007%2Fs10648-007-9054-3)). The research basis is good, though most of it comes from one group. So "teaching" framing *will* feel condescending to a PI in their own field, and the remedy is density and choice, not a different engine.

- **Default screen, phone-length (about 1 screen):**
  1. **Claim ledger.** Each major claim with its strength (direct / indirect / correlative), the panels that support it, and the key control. Tap to jump to the panel.
  2. **What's new.** What this adds beyond the 3–5 closest prior papers, with citations, and what is restated rather than new. Say so honestly when nothing is new.
  3. **Concerns first.**
     - missing controls;
     - n and the unit of replication;
     - how the stated test fits the design;
     - claims that outrun the data, quoting the exact sentence against the exact panel;
     - the integrity panel.
  4. **Status since publication.** Retractions, PubPeer, replications and contradictions, and how the preprint differs from the published version.
  5. **Method notes,** only where the method sits outside the reader's declared expertise.
- **Expertise profile instead of a single level.** The PI declares their fields and methods, for example "expert in in vivo electrophysiology and mouse behaviour; novice in scRNA-seq and cryo-EM". The tool goes dense in the expert areas and teaches in the novice ones. It is the same walkthrough with the novice steps expanded.
- **Language:**
  - No "Great question!", no "Let's learn…", no analogies unless asked.
  - Use field vocabulary without defining it.
  - Hedging must mirror the paper's own hedging, as protection against the 5× overgeneralisation failure.
- **Every line is traceable.** Each statement links to its panel, sentence or source-data cell. Elsevier's top trust marker is "transparency and clear citations" (59%). Seniors will test this, and the first untraceable claim loses them.
- **Disagreement is a first-class action.** The reader can mark a line "I disagree" and add a note. For a PI this is a feature in its own right: their annotated critique becomes the lab's reading (USP D), and the feedback improves the engine.
- **Visible coverage map.** "18/18 panels checked; Supp. Fig. 6 not machine-readable." Experts trust a tool that tells them what it did *not* do.

### What to avoid

- **Generating review reports or grant critiques.** It is banned (NIH, most journals), it produces generic and "overly positive" text, and the backlash is loud.
- **Asking for or accepting unpublished manuscripts or applications,** even "just to summarise" (§3).
- **Scores and rankings of papers,** such as a "quality score" or "top 1%". q.e.d drew criticism for exactly this, and a single number invites distrust.
- **Calling a flag "fraud".** Integrity tools have real false-positive rates. Show the evidence and let the expert decide. Legal and reputational risk sits here too.
- **Novice tone by default, gamification, streaks.**
- **Summaries that compress hedges.** The overgeneralisation evidence is the single most damaging finding for AI reading tools among experts.
- **A competitor-tracking product.** The scooping fear is overestimated about 9× (27% expected against 3% actual). Don't build features that feed it.
- **Grant-text drafting.** NIH rejects applications "substantially developed by AI". Provide evidence cards and citation checks, not prose.

### Shared core versus separate features

```
                 ONE ANALYSIS PER PAPER (cached, shared)
  claims graph · panel annotations · methods chain · source data ·
  citation→claim checks · integrity & post-publication status ·
  reading guides per figure type and method
        │                      │                        │
  Student walkthrough     Expert brief           Outside-my-field
  (teach everything)      (claims, delta,        (dense on known areas,
                           concerns first)        taught on the new method)
        │                      │                        │
  journal-club prep,       review context pack,    grant panels,
  "I didn't get this",     delta digest            collaborations
  reading profiles
        └──── Supervision layer (PI ↔ student, opt-in) ────┘
```

- **Shared core, built once:**
  - panel annotation;
  - the claim ledger;
  - the citation–claim check;
  - post-publication status and the integrity panel;
  - method reading guides;
  - protocol reconstruction.

  Every one of these serves both audiences. The student version *explains* a concern ("why n = 3 cells from 1 mouse is weak"). The expert version *states* it ("n = 3 cells / 1 animal; unit of replication is cells").
- **Different renderings only:** the student walkthrough versus the expert brief versus the outside-my-field mode. This is a rendering choice per reader profile, so it costs little once the core exists.
- **Separate features for seniors:**
  - the compliant review context pack (it needs the no-retention infrastructure);
  - the ORCID-seeded delta digest;
  - the supervision dashboard;
  - later, publisher or institutional enterprise deployment.
- **Strategic point.** Seniors are the harshest test of the core. If the expert brief survives a PI's scrutiny, especially on figures, where LLMs are known to be weak, the student product inherits that credibility. PIs also choose what their lab uses. So the expert brief should be built **early, as a rendering of the core**, not as a later add-on.

### Open questions to test in interviews (the evidence is thin here)

1. Do PIs want "what's new against my own work" weekly, or would they ignore it like alerts?
2. Will PIs use a student-struggle view, or will they and their students find it intrusive?
3. Which policies govern EU and UK panels (ERC, UKRI, Wellcome)?
4. How much does the integrity panel need to show before a PI trusts it, and how many false flags does it take to lose them?
5. Forum validation: mine r/labrats, r/professors and Bluesky by hand for first-person PI language.
