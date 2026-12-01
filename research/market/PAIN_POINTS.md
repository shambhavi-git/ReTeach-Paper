# Pain points: what students, PhDs and postdocs struggle with when reading papers

Compiled 2026-12-01. This file covers **early-career readers**: undergraduates in labs, rotation students, PhD students and postdocs, with biology first.

Related files:
- [SENIOR_RESEARCHERS.md](SENIOR_RESEARCHERS.md) covers PIs and reviewers.
- [COMPETITORS.md](COMPETITORS.md) profiles the tools, and §4 holds the AI benchmark evidence.
- [GAPS.md](GAPS.md) ranks what no tool does.

This file does not repeat benchmark detail from those files. It cites them where they apply.

## How to read this file

**Sources and their limits**
- **Reddit was not reachable.** reddit.com and its mirrors refused automated fetching, and web search barely indexes it. Reddit evidence here is limited to two search-result paraphrases, both marked as such. This is the biggest hole in the evidence. The r/labrats, r/PhD and r/GradSchool sentiment should be checked by a human in a browser before anyone builds on it.
- **Other sources that were blocked:** Academia StackExchange, G2, Capterra, app-store review pages, and science.org (Science Careers).
- **What the evidence rests on instead:**
  - published studies and surveys;
  - GradCafe and Physics Forums threads;
  - Hacker News comments, pulled through the Algolia API;
  - Product Hunt and Trustpilot reviews;
  - Times Higher Education, Nature Careers reposts, and lab and student blogs;
  - a verbatim copy of Elisabeth Pain's 2016 Science Careers article "How to (seriously) read a scientific paper", hosted on cnblogs.

**How quotes were checked**
- Quotes are verbatim as returned by the fetch tool, which extracts text with a smaller model.
- Load-bearing quotes were re-checked: the Union College protocol trail and the LAB-Bench numbers.
- Spot-check any quote against its page before it goes into public material.
- `HN <id>` means `https://news.ycombinator.com/item?id=<id>`.

**How pain points are ranked**
- **Frequency:** how many independent sources raise it.
- **Strength:** emotional intensity in first-person accounts, plus the size of the effect in studies.

**A pattern to keep in mind throughout.** Some problems are well documented in studies but students rarely *complain* about them: statistics, retractions and miscitation. Students don't know they are being misled. These are **latent needs**. They make poor acquisition hooks, but they are good for building trust and for teaching. The pain points students *say out loud* are different: time, feeling lost, jargon, methods that can't be followed, and not trusting AI.

---

## 1. Pain points, ranked

| Rank | Pain point | Frequency | Strength | Voiced or latent |
|---|---|---|---|---|
| 1 | Time, volume and overwhelm | High | High | Voiced |
| 2 | Feeling stupid and lost, especially in a new field | High | Very high (emotional) | Voiced |
| 3 | Methods you can't follow ("as previously described"), and reproducibility | High | High | Voiced |
| 4 | Not trusting AI: hallucination, overgeneralisation, lost nuance | High | High | Voiced |
| 5 | Figures are hard to read, and AI misreads or skips them | Medium–high | High | Partly voiced |
| 6 | Jargon and missing background knowledge | High | Medium | Voiced |
| 7 | Judging statistics: n, error bars, tests | Low voiced, very high in studies | High | **Latent** |
| 8 | Supplements: buried, badly formatted, unread by tools | Medium | Medium | Partly voiced |
| 9 | Non-native English: reading takes far longer | Medium (strong data) | High | Voiced in surveys |
| 10 | Citing accurately, and retracted or questioned papers | Low voiced, very high in studies | High | **Latent** |
| 11 | Reading on a phone: fixed-layout PDFs | Medium (mostly non-biologists) | Low–medium | Voiced |
| 12 | Accessibility: screen readers, dyslexia, figure alt text | Low voiced, strong data | High for those affected | Voiced by few |
| 13 | Journal club preparation | Low (thin) | High when it appears | Voiced |
| 14 | Paywalls, access and tool pricing | Medium (review sites) | Medium | Voiced |

### 1. Time, volume and overwhelm

**Studies**
- Tenopir's surveys: scientists read about 22 articles a month, about 264 a year. Time per article fell from 48 minutes in 1977 to about 31 minutes and stayed there.
  - https://www.nature.com/articles/nature.2014.14658
  - https://dlib.org/dlib/november08/tenopir/11tenopir.html
- Half an hour per article is a skim, not understanding. In the same survey, students report hours per paper.

**Student voices**
- "The volume of papers was so overwhelming that I found myself procrastinating, making the problem even worse."
  - Maya Gosztyla, first-year neuroscience PhD student, Nature Careers blog repost: https://www.dementiaresearcher.nihr.ac.uk/how-to-find-read-and-organize-papers/
- "it take me anywhere between an hour to 1 1/2 hours to fully read and annotate a paper."
  - First-year immunology PhD student: https://forum.thegradcafe.com/topic/69592-how-to-really-read
- "I can 'read' a paper in 10 minutes no problem, I'll just have absolutely no idea what any of it meant."
  - New physics PhD student: https://www.physicsforums.com/threads/is-it-normal-to-feel-overwhelmed-in-a-physics-phd-program.732144/post-4631617
- "I have found that it takes me ~ 80 to 100 hours to read each paper."
  - Same student, same thread. This is an outlier.
- "I still struggle a lot with trying to get everything out of a paper in a reasonable amount of time."
  - Experienced researcher: https://forum.thegradcafe.com/topic/49091-difficulty-reading-research-papers
- "Expecting to digest and understand everything in it in one afternoon is a far-fetched idea."
  - Jeremy Borniger, neuroscience PhD candidate, in Pain 2016: https://www.cnblogs.com/yymn/p/5320830.html

### 2. Feeling stupid and lost, especially in a new field or rotation

This is the most emotional theme found. It is about **confidence**, not information.

**Voices**
- "But the problem is that I feel stupid and lost especially compared to others in my lab."
  - PhD student in a cancer and molecular biology lab: https://forum.thegradcafe.com/topic/62787-lost-and-confused-about-my-research-and-in-general
- "Maybe it's the vernacular used in certain papers, or maybe I'm just dumb."
  - GradCafe user: https://forum.thegradcafe.com/topic/49091-difficulty-reading-research-papers
- "I was terrified, afraid to be found out."
  - Scientist-educator remembering their first grad-school paper presentation: https://guitonlab.com/musings-of-a-scientist-educator/2022/10/27/im-up-for-journal-club
- "I didn't understand anything at all" and "Conversations I overheard between labmates were indecipherable."
  - Wet-lab student rotating into a computational neuroscience lab: http://www.ilenna.com/advice/2019/11/05/leap-of-faith.html
- "it's in an alien language"
  - Molecular and cell biology undergraduate: https://ugradresearch.uconn.edu/2021/09/23/i-dont-understand-anything-in-these-papers
- "papers are so incomprehensible (to me, at least) that I don't bother reading them"
  - Charles Fox, entomology professor, in Pain 2016: https://www.cnblogs.com/yymn/p/5320830.html
  - Even senior readers say this.
- Paraphrase from a search result only: a first-year MD/PhD student read structural biology papers and retained almost nothing, blaming missing physics and maths background.
  - https://forums.studentdoctor.net/threads/should-i-switch-fields-for-my-phd.1397205

**Study**
- Hubbard & Dunbar 2017 surveyed 260 biologists, from undergraduates to faculty.
  - "considerable experience of reading papers cannot substitute for a lack of prior knowledge"
  - Confidence rises at every career stage, including from postdoc to faculty.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC5746228/

### 3. Methods you can't follow, and reproducibility

**Voices**
- "Followed trail of references to get a protocol; got to last paper & found procedure was nothing like papers that cited it." Tagged #frustrated #fail.
  - Union College lab blog, 2016: https://muse.union.edu/cohenb/2016/01/06/followed-trail-of-references-to-get-a-protocol-go (verified)
- Paraphrase from a search result only: in the r/labrats March 2024 rant thread, a poster says almost every relevant paper was missing essential methods information, so the work couldn't be replicated (choosing a xenograft tumour-cell dose).
  - Mirror: https://reddit.birdcat.cafe/r/labrats/comments/1b3lzx0/monthly_rant_thread_march_2024_edition/kw6c2hw/?context=3
- "many could not even be started due to a lack of information"
  - Andrew Porter, CRUK Manchester, on the cancer replication project: https://news.cancerresearchuk.org/2022/12/07/research-with-integrity-the-madness-of-short-methods/
- "I find that keeping the Methods section at the end is inconvenient and counterproductive."
  - Gad Gilad, neuroscientist: https://www.the-scientist.com/the-methods-section-should-not-be-an-afterthought-in-scientific-papers-75031
- "I also tend to skip methodology since it means nothing to me yet"
  - Applicant: https://forum.thegradcafe.com/topic/49091-difficulty-reading-research-papers
- "a lot of what makes various labs good is knowledge of the things that aren't going into the papers"
  - HN 9585407

**Studies**
- Standvoss et al. 2024, PLOS Biology:
  - Shortcut citations ("as previously described") appear in 96% of neuroscience papers and 90% of biology papers.
  - They "significantly impair reconstruction of the original method".
  - Chains of shortcuts are common.
  - Fewer than a quarter of journals have any policy on them.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC10986953/
- Errington et al. 2021, Reproducibility Project: Cancer Biology:
  - "none of the 193 experiments were described in sufficient detail in the original paper to enable us to design protocols"
  - https://elifesciences.org/articles/67995
- Hubbard & Dunbar 2017: methods are the gap between novices and experts.
  - Only 24–29% of undergraduates found methods easy to read, against 76–83% of PhD students and above.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC5746228/
- Baker 2016, Nature survey of 1,576 researchers: about 70% failed to reproduce another lab's experiment.
  - The percentage was not verified verbatim because of the paywall.
  - https://pubmed.ncbi.nlm.nih.gov/27225100/

### 4. Not trusting AI: hallucination, overgeneralisation, lost nuance

Students **use** AI heavily and **distrust** it at the same time. Both are true.

**Surveys**
- Liao et al. 2024, 816 authors: 81% use LLMs in their research workflow, and use is higher among junior and non-native-English researchers.
  - https://arxiv.org/abs/2411.05025
- Wiley 2025, reported by Futurism: AI use rose from 45% to 62%, while concern about hallucinations rose from 51% to 64%.
  - https://futurism.com/artificial-intelligence/ai-research-scientists-hype
- Elsevier Insights 2024, about 3,000 respondents:
  - "86% of researchers and 85% of clinicians believe AI could cause critical errors"
  - 71% want results based only on trusted sources.
  - https://www.elsevier.com/en-au/about/press-releases/the-insights-2024-attitudes-toward-ai-report-reveals-researchers-and-clinicians-believe-in-ai-potential-but-demand-transparency-in-order-to-trust-tools
- OUP 2024, more than 2,300 respondents: 76% use AI, and "AI is most used for discovering, editing and summarising existing research".
  - https://www.timeshighereducation.com/news/use-ai-research-widespread-distrust-still-high-oup

**Studies**
- Peters & Chin-Yee 2025, 10 LLMs and 4,900 summaries: LLM summaries were nearly 5× more likely to overgeneralise than human summaries.
  - Asking the models to be accurate made it worse.
  - "Chatbots were nearly five times as likely to produce broad generalisations as their human counterparts."
  - https://www.uu.nl/en/news/most-leading-chatbots-routinely-exaggerate-science-findings

**User voices**
- "many of the references provided appeared to be fabricated or incorrect"
  - Clinical researcher on SciSpace: https://www.producthunt.com/posts/998692
- "It does not differentiate between psilocin and psilocybin, those are two different molecules."
  - On Elicit, HN 40379812
- "it begins to repeat its previous summaries and cite the wrong equations when repeatedly asked for details"
  - On ChatGPT, HN 35628058
  - Chat gets *worse* under follow-up questions.
- "If…a paper in my field only analysed three samples, I would toss it"
  - Chemistry PhD student whose paper's AI-generated Q&A said 3 measurements instead of 51: https://www.timeshighereducation.com/node/736456
- "sometimes, it makes an answer by itself with no relationship with PDF."
  - ChatPDF review: https://www.producthunt.com/products/chatpdf/reviews
- "I can't trust the source."
  - On Consensus, HN 43519382

### 5. Figures are hard to read, and AI misreads or skips them

**Studies**
- Hubbard & Dunbar 2017: 61% of academics rated figures and tables "very easy", against **9% of postdocs**.
  - Figure reading is a skill that keeps developing late into a career.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC5746228/
- Harsh et al. 2019, eye-tracking: experts look at titles, captions, variables and legends; novices hunt for answer cues.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC6755310
- Weissgerber 2015: 85.6% of physiology papers use bar graphs, which can hide bimodal data, outliers and unequal n.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC4406565
- Newman & Scholl 2012: readers judge points inside a bar as more likely to be in the data than points outside it.
  - https://link.springer.com/article/10.3758/s13423-012-0247-5

**AI on figures** (detail in COMPETITORS.md §4 and GAPS.md #1)
- LAB-Bench FigQA, 2024-era models: 0.46 against 0.77 for human experts. "This category presented the greatest challenge."
  - https://arxiv.org/html/2407.10362v3
  - Newer models score higher, so treat this gap as shrinking.
- "all tests failed to interpret color-coding between groups in the volcano plot."
  - GPT-4V on biomedical figures: https://pmc.ncbi.nlm.nih.gov/articles/PMC10997760/
- "NotebookLM skips over graphs, drawings, and flowcharts — the exact context I often need."
  - Tech journalist: https://www.androidauthority.com/notebooklm-lacks-crucial-feature-3603778/
- "Elicit currently cannot extract data from figures"
  - Research Synthesis Methods 2026: https://www.cambridge.org/core/product/C97DAEC70C3173A260F0B12E729E7250/core-reader

**Voices**
- "I try to identify the most prominent one or two figures, and I really make sure I understand what's going on in them."
  - Master's student, in Pain 2016: https://www.cnblogs.com/yymn/p/5320830.html
- "papers with three very pretty figures that are the equivalent of wedding centrepieces — pretty, but completely useless."
  - Graduate student column: https://the-peak.ca/2023/11/what-grinds-our-gears-poorly-constructed-scientific-papers/

### 6. Jargon and missing background

**Studies**
- Plavén-Sigray et al. 2017: readability of 709,577 abstracts has declined steadily since 1881, driven by general scientific jargon.
  - https://elifesciences.org/articles/27725
- Martínez & Mammola 2021: more jargon in the title and abstract goes with fewer citations.
  - https://doi.org/10.1098/rspb.2020.2581

**Voices**
- "all the jargon in a paper can cloud the whole point of the experiments in the first place"
  - Borniger, neuroscience PhD candidate, in Pain 2016: https://www.cnblogs.com/yymn/p/5320830.html
- "There are a lot of acronyms and jargon that can be subfield-specific"
  - Same source.
- "The jargon, graphs, equations etc. made it worst."
  - Chemistry applicant: https://forum.thegradcafe.com/topic/49091-difficulty-reading-research-papers
- "I like to read online so that I can easily cut and paste words I don't know into a browser"
  - Marcia McNutt, then Editor-in-Chief of Science, in Pain 2016. Even she looks words up.
- "Unless you are already an expert in your field, you may need to read many of the cited papers as well"
  - Ask HN thread: https://hn.svelte.dev/item/34513835

### 7. Judging statistics (latent)

No first-person biologist quote about error bars, n or test choice was found. The studies show the problem is everywhere, and that readers and authors both miss it.

- Belia et al. 2005: 473 researchers from psychology, neuroscience and medicine "hold serious misconceptions" about what error bars say about significance.
  - https://pubmed.ncbi.nlm.nih.gov/16392994/
- Nieuwenhuis et al. 2011: about half of the neuroscience papers that made an interaction claim made it with the wrong test. "78 used the correct procedure and 79 used the incorrect procedure."
  - https://pubmed.ncbi.nlm.nih.gov/21878926/
- Lazic et al. 2018: "only 22% of studies … replicated the correct entity-intervention pair". Pseudoreplication, or "what is n?", is the norm.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC5902037
- Weissgerber 2018: 95% of physiology papers that used ANOVA did not say which type.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC6326723
- Weissgerber 2016: about a third of top physiology departments do not require statistics for PhDs.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC4825954
- Kilkenny 2009 and Macleod 2015, animal studies:
  - 87% did not use randomisation and 86% did not use blinding (Kilkenny).
  - 1.4% reported a sample-size calculation (Macleod).
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC2779358
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC4603955
- The closest voice: "Often, conclusions can also be based on a limited number of samples, which limits their significance."
  - Lachlan Gray, HIV lab, in Pain 2016.

### 8. Supplements

**Evidence**
- LAB-Bench SuppQA: humans 0.85 against 0.20 for the best 2024-era model. "SuppQA is quite challenging for all models".
  - https://arxiv.org/html/2407.10362v3
- Reviewers often skip supplements (J Neurosci 2010 editorial; JEM "Enough is enough").
  - https://rupress.org/jem/article/208/7/1337/41126/Enough-is-enough
- Counter-evidence: in a BMJ Open 2018 survey, 80% of readers *said* they read the supplement of the last article they read.
  - https://bmjopen.bmj.com/content/8/9/e021753
  - The claim that "nobody reads supplements" overstates the case for readers. It holds better for reviewers and for AI tools.

**Voices**
- "the supplementary figures actually offer the most curious and interesting results"
  - Gary McDowell, developmental biology postdoc, in Pain 2016.
- "Most don't even offer a single download that includes the paper and supplementary materials."
  - HN 11095778
- "This is hidden in the supplementary material of the paper"
  - HN 34883541

### 9. Non-native English speakers

- Amano et al. 2023, PLOS Biology, 908 researchers: compared with native speakers, reading a paper takes a median **90.8% more time** for researchers from low-proficiency nationalities and 46.6% more for moderate-proficiency ones.
  - The authors equate this to about 3 extra weeks a year.
  - The data are self-reported and come from environmental scientists.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC10353817
- "If it wasn't for the language barrier, I could have made a much greater contribution to the advance of ecology..."
  - Japanese respondent, same paper.
- Liao et al. 2024: non-native speakers use LLMs more.
  - https://arxiv.org/abs/2411.05025

### 10. Citing accurately, and retracted or questioned papers (latent)

**Studies**
- Mogull 2017: the quotation error rate in medicine is about 14.5%, and 64.8% of those errors are major.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC5599002
- In one biomedical analysis, only 12 of 487 citations made after retraction acknowledged the retraction.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC9520488/
- Bik 2016: 3.8% of 20,621 papers had problematic images.
  - https://pmc.ncbi.nlm.nih.gov/articles/PMC4941872
- PubPeer, Hepkema et al. 2026, reported by Retraction Watch: more than half of citing authors called the critiques irrelevant to their own work.
  - "The majority of the respondents said they believed the comments didn't affect the results of their own study."
  - https://retractionwatch.com/?p=136553
  - **Readers don't actively want this information.**

**Voices**
- No student voice asking for retraction or PubPeer checks was found.
- The nearest are about memory, not accuracy: "I frequently misplaced my reading notes" (Gosztyla, link above) and "I make mistakes and miss things when reading them all the time." (HN 25349875, a person who reads biology papers for work).

### 11. Reading on a phone

The voices are mostly developers, not biologists.

- "Reading two column PDFs on a mobile phone sucks."
  - HN 41339233
- "IMO, Reading two-column papers on an iPhone (through PDF) is a real pain"
  - HN 15536973
- "PDFs are PDFs — they have a fixed layout and don't reflow."
  - Zotero staff: https://forums.zotero.org/discussion/comment/457223/
- "Currently, Humata's mobile capabilities are limited."
  - https://www.producthunt.com/products/humata/reviews
- Unverified: a California Digital Library report found interviewees mostly don't read academic content on phones.
  - https://cdlib.org/wp-content/uploads/2019/02/CDL_Mobile_Device_User_Research_final.pdf
- **Reading:** phones are used for *triage and catching up*, not deep reading. This argues for "phone-friendly", not "phone-first".

### 12. Accessibility

**Studies**
- Kumar & Wang 2024, about 20,000 scholarly PDFs: "less than 3.2% of tested PDFs satisfy all criteria, while a large majority (74.9%) fail to meet any criteria at all."
  - https://arxiv.org/abs/2410.03022
- SciA11y 2021: 2.4% of PDFs are fully accessible. A search snippet adds that about 7.5% have figure alt text.
  - https://arxiv.org/abs/2105.00076
- Taylor et al. 2023, eLife: "Communication in the sciences is often based on text, which places researchers with dyslexia at a disadvantage."
  - https://elifesciences.org/articles/93980v1

**Voices**
- "why should a blind researcher be unable to use their preferred reader for technical papers?"
  - Texas A&M team that includes a blind graduate student: https://www.w3.org/WAI/pages/about/projects/wai-coop/paper102.html
- Nothing first-person on ADHD was found.

### 13. Journal club preparation (thin)

- "I had no idea what I was doing, how to read the manuscript, what to focus on, etc."
  - https://guitonlab.com/musings-of-a-scientist-educator/2022/10/27/im-up-for-journal-club
- University guides describe a first presentation as "a stressful experience".
  - https://med.virginia.edu/pharm/current-students/degree-requirements/journal-club-tips/
- A blog thread argues journal club often decays into a recap of the paper.
  - https://bluelabcoats.wordpress.com/2009/10/24/i-hate-journal-club/
- **Only one first-person account was found.** The need is plausible, but this evidence doesn't prove it.

### 14. Paywalls, access and tool pricing

This is the most common complaint on review sites.

- "NO PAPER ACCESS is provided!"
  - SciSpace: https://ca.trustpilot.com/review/scispace.com
- "Very poor value for money - runs through credit in no time"
  - Elicit: https://www.trustpilot.com/review/elicit.com
- "your agent consume a lot of credits even on simple research and searching work"
  - SciSpace, Trustpilot (link above)
- "For most paywalled content, it is working from titles and abstracts only."
  - Aaron Tay on Consensus: https://aarontay.substack.com/p/a-2025-deep-dive-of-consensus-promises

---

## 2. What people say existing tools get wrong

A rough count across about 43 complaints collected from reviews, Hacker News and published evaluations. Tool-by-tool detail is in [COMPETITORS.md](COMPETITORS.md).

1. **They make things up** (about 13 items). Fabricated references, answers unrelated to the PDF, wrong numbers ("3 samples" when there were 51), and errors in domain terms (psilocin vs psilocybin).
   - Counter-evidence: dedicated tools such as Elicit and SciSpace fabricate *references* far less than general chatbots. Their failures are misreadings, not invented papers.
2. **They are shallow and overgeneralise** (about 11 items).
   - "it's fine for broad overviews not scholarly work" (https://wiki.ubc.ca/SciSpace)
   - "completely missed every significant point." (HN 35392685)
   - Peters & Chin-Yee's 5× overgeneralisation result.
   - "sometimes oversimplifies concepts" (SciSpace, Product Hunt).
3. **Cost, credits and billing** (about 9 items). Credit meters, charges after cancelling, uploads counted even when they fail.
4. **They ignore or misread figures and tables** (about 7 items).
   - NotebookLM converts the PDF to text and loses the figures.
   - Elicit can't extract from figures, and 66% of its unique errors were in tables (https://pmc.ncbi.nlm.nih.gov/articles/PMC12257877/).
   - GPT-4V failed on volcano-plot colour coding and on counting.
5. **Paywalls and abstract-only coverage, and mobile.** Tools quietly work from the abstract when they can't reach the full text, and the user isn't told.
6. **Chat gets worse the more you ask.** Repeated summaries and drifting citations under follow-up questions (HN 35628058). This supports the founder's view that chat should be a fallback, not the interface.

**Not found:** direct complaints that tools skip *supplements*. Users don't know what they're missing, so there is no complaint. The evidence that supplements are missed comes from benchmarks, not users.

---

## 3. Unmet needs we hadn't thought of

These come from the evidence and are not in [docs/USP.md](../../docs/USP.md).

1. **A guard against overgeneralisation.** Keep the scope qualifiers attached to every claim, every time: species or model system, sex, n, dose, time point, in vitro or in vivo. For example: "In male mice (n = 6 per group), at 4 weeks…".
   - Peters & Chin-Yee show this is exactly what LLMs drop, and that asking them to be careful makes it worse.
   - It is cheap to build into our extraction step, and a chat window doesn't do it.
2. **Normalising difficulty, and confidence-building.** The strongest emotion in the evidence is "I'm dumb / afraid to be found out", not "I need information". The tool could:
   - say plainly what is genuinely hard in *this* paper;
   - say what experts also skim;
   - mark which panels carry the argument.

   This turns "I didn't get it" from a failure into the expected path.
3. **Marking which figures carry the argument, inside full coverage.** Experts "identify the most prominent one or two figures". Full coverage shouldn't mean every panel gets equal weight. Mark the 2–3 panels the conclusion rests on, so a short read and a full read can share one walkthrough.
4. **The "n behind each bar" line, on every quantitative panel.** What n is (animals, cells, slices, wells), how many, and whether the bar hides the spread.
   - This is the latent statistics problem made concrete and per panel. Lazic finds only 22% of studies get it right.
   - It teaches statistics without a lecture.
5. **Methods placed beside results.** Gilad's complaint that "Methods at the end" is counterproductive. Show the relevant method step inline with each panel. This is already implied in the core, but it should be explicit as a selling point.
6. **Honesty about what the tool could not see.**
   - Say "I couldn't read the y-axis on panel 3e" or "the supplement wasn't available, so Fig. 4 controls are unverified" instead of filling the gap.
   - Never work silently from the abstract, as Consensus does with paywalled papers.
7. **Figure alt text and a reflowable, screen-reader-friendly paper, as a by-product.** Each panel's teaching text *is* rich alt text. Under 3.2% of scholarly PDFs are accessible. This is a free accessibility win, and a story for university disability services and libraries.
8. **One bundle per paper: main text, supplement and source data.** People complain that these come as separate downloads. Fetching them together is a small, visible convenience.
9. **Flat, predictable pricing with no credit meter.** Credit anxiety is the most common review-site complaint. "No subscription to a model" (USP C) is supported. The stronger message is "no credits to ration".
10. **First-language explanation that keeps the English technical terms.** Non-native speakers need the terms they will have to *use* in English, with the explanation in their own language. Translating everything would lose them.

---

## 4. Implications for ReTeach Paper

**Verdicts**
- **Supported:** first-person complaints *and* study data agree.
- **Weak:** the problem is documented, but readers don't ask for a fix, or the evidence is thin.
- **Unsupported:** no evidence found.

### The core

| USP | Verdict | Evidence |
|---|---|---|
| 1. Panel-level teaching | **Supported** | Postdocs 9% against academics 61% find figures "very easy"; novices read figures differently (eye-tracking); AI tools skip or misread figures (NotebookLM, Elicit, GPT-4V, FigQA). See GAPS.md #1. |
| 1+. Source data and re-plotting | **Weak** | Weissgerber and Newman & Scholl show bar graphs mislead. No reader asks for re-plots. Keep it as a quiet feature, not a headline. |
| 2. Coverage guarantee | **Supported** (moderate) | AI summaries drop sections (Osarfo-Mensah paraphrase; "completely missed every significant point"); SuppQA 0.20 against 0.85 for humans. Users don't ask for coverage, but it answers their trust problem visibly. |
| 2+. Supplements included | **Supported by data, weak in voice** | Benchmarks and reviewer behaviour support it. The BMJ survey says readers think they read supplements. Frame it as "the controls are in Supp. Fig. 4" moments, not as a feature name. |
| 3. Verification and traceability | **Strongly supported** | Trust is the main barrier: 86% fear critical errors, 64% worry about hallucination, 71% want trusted sources only, and there are many first-person fabrication complaints. This is the headline. |
| 4. Reading guides by figure type | **Supported** | Figure literacy develops slowly (Hubbard & Dunbar); "look up the type of plot" is common advice; AI fails on volcano plots and colour coding. |

### Candidate A: things no tool does well

| USP | Verdict | Evidence |
|---|---|---|
| Reconstructing the full protocol | **Supported, the strongest new candidate** | First-person frustration (Union College "#frustrated #fail", the r/labrats rant, CRUK); hard data (90–96% shortcut citations, RPCB 0/193). See the caveats below. |
| Experimental-design diagram | **Weak** | Indirect only: methods are the hardest section for novices and "Methods at the end" is resented. No one asks for timelines. Cheap if the pipeline already extracts the design, so build it as part of the core walkthrough rather than as a separate USP. |
| What happened after publication | **Weak as a draw, supported as a safety net** | The problem is real (retracted papers cited as valid; 3.8% of papers have problematic images). No student asks for it, and citing authors dismiss PubPeer critiques. Ship a small status badge (retraction, correction, PubPeer count), not a headline. Preprint-vs-published differences: no evidence. |
| A reviewer's eye | **Latent: strong data, little voice** | Statistical errors are everywhere and statistics training is missing, but students don't complain because they don't know. Deliver it through teaching inside each panel (the n line, the scope guard), not as a "critique report". The hook is "understand it"; the value it adds is "judge it". |

**Caveats on protocol reconstruction**
- **Access.** Chained sources are often paywalled or old, and Standvoss lists "inaccessible sources" as a failure type. Expect incomplete chains, and show the gaps honestly.
- **Drift.** The Union College post shows the end of the chain may differ from what the citing paper actually did. The output must flag drift and modifications, not present a clean protocol as if it were certain.
- **Audience.** It serves bench readers, a subset of users. It also needs validation with wet-lab users before we treat it as a headline.

### Candidate B: reasons people come back

| USP | Verdict | Evidence |
|---|---|---|
| Journal-club mode | **Weak (thin evidence)** | One first-person account of terror, plus institutional guides calling it stressful. Plausible and low cost, since it reuses the walkthrough, but unproven. Test it in interviews before investing. |
| A memory of what you know | **Unsupported directly** | Only indirect: Hubbard & Dunbar's "experience cannot substitute for prior knowledge". Nobody asked for it. Keep it as a later retention feature. |
| Ramping up on a new field | **Supported (moderate)** | Rotation and new-field accounts are among the most emotional ("didn't understand anything at all", "indecipherable"). This links to the confidence need in §3. |
| From reading to writing, preventing miscitation | **Weak** | Quotation errors are real (about 14.5%), but students don't voice the problem. The nearest voiced need is remembering what a paper said ("misplaced my reading notes"). Evidence cards, as a memory aid, have more pull than "miscitation checking". |

### Candidates C and D: access, lab and social features

| USP | Verdict | Evidence |
|---|---|---|
| AI built in, no model subscription | **Supported, reframed** | The most common review-site complaints are credits and billing. Sell "no credits, no meter" more than "no model choice". |
| Phone-first | **Weak; prefer "phone-friendly"** | Phone PDF pain is real, but the voices are mostly developers, and the evidence suggests phones are used for triage. A step-by-step format suits phones, but don't make phone-first the strategy. |
| First-language explanations | **Supported** | Amano: about 91% more reading time for low-proficiency nationalities; non-native speakers use LLMs more. A large, underserved, global group. |
| Dyslexia, narration, accessibility | **Supported by data, few voices** | Under 3.2% of scholarly PDFs are accessible. Panel alt text comes almost free from our pipeline (§3 item 7). |
| Links to data and code (GEO, SRA, PDB) | **Unsupported: not tested** | This pass didn't search for it. Check with bioinformatics users. |
| Shared lab walkthroughs | **Unsupported** | No evidence found. See SENIOR_RESEARCHERS.md for the PI side. |

### New USP ideas suggested by the evidence

1. **Scope-locked claims (anti-overgeneralisation).** Every claim carries its model system, n and conditions. Directly answers the best-documented LLM failure, and it is easy to show in a side-by-side demo against ChatGPT.
2. **"You're not behind" framing.** Difficulty markers ("this panel is hard for everyone; here's the one thing to take from it"), "what experts skim", and "the 3 panels the claim rests on". Addresses the strongest emotion in the evidence.
3. **The n-and-spread line on every quantitative panel.** Statistics literacy taught by stealth.
4. **Visible honesty about limits.** "Couldn't read", "supplement unavailable", "approximate value read off the plot". Turns the trust weakness into a selling point.
5. **Accessible-by-default output.** Alt text, reflow and narration as by-products, which opens an institutional channel through libraries and disability services.
6. **No-credit pricing** as an explicit promise.

### What the evidence suggests leading with, for students and postdocs

1. **Trust:** traceable statements, the coverage map and scope-locked claims.
2. **Figures:** panel teaching with reading guides.
3. **Confidence:** "you're not behind" framing and the load-bearing panels.
4. **Methods:** inline methods, then protocol reconstruction for bench readers.

Journal club, memory, post-publication status and the reviewer report are all reasonable to build later. The current evidence doesn't justify building any of them first.

### Biggest evidence gaps to close with interviews

- **Reddit and other communities:** r/labrats, r/PhD and r/bioinformatics sentiment, checked by hand.
- **Journal club:** how often students present, and how much it stresses them.
- **Protocol reconstruction:** whether wet-lab users would trust a reconstructed protocol.
- **Bioinformatics:** data and code-link needs.
- **Statistics:** whether students *want* statistics teaching, or only tolerate it.
