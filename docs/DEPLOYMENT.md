# ReTeach Paper: deployment at minimum cost

Written 2026-12-04. Question: what is the cheapest credible way to put this in front of real student users, and what does it cost per month at 10, 100 and 1,000 users?

**How to read the numbers.** Each figure is tagged **[S]** (taken from a source, linked at the bottom) or **[E]** (my estimate, with the assumption stated). Prices change often and several sources disagreed, so re-check the vendor page before paying.

## 1. The answer in one table

| Active users | Hosting | Storage | Model bill (base case) | **Total per month** | Model bill with the cost cuts in section 7 |
|---|---|---|---|---|---|
| 10 | $0 to $7 | $0 | about $48 | **about $50 to $55** | about $45 |
| 100 | $7 to $15 | under $1 | about $390 | **about $400** | about $290 |
| 1,000 | $15 to $40 | about $1 to $5 | about $3,000 | **about $3,000** | about $1,200 to $1,700 |

All totals are [E]. The pattern is the point: **hosting is a rounding error. The model bill is 95%+ of the cost at every scale.** Everything below is built around that.

**Recommended plan in two lines.**
1. Static front end on Cloudflare Pages (free), one small always-on server (Fly.io or a Hetzner VPS, about $7) running the Python app, a job worker and SQLite, with backups to Cloudflare R2 (free at this size). No managed database, no serverless.
2. Treat the Anthropic bill as the real budget: put a per-user cap on new analyses from day one, pre-analyse popular papers in batch, route personalisation to Haiku, offer bring-your-own-key, and apply for Anthropic AI for Science credits before reaching 100 users.

## 2. Hosting

The workload: a Python process that renders PDF pages with PyMuPDF and Pillow, then runs an analysis job that lasts **minutes** and calls the Claude API. It needs a long-running worker and enough RAM for image work. It does not need a GPU.

| Option | Price and limits | Runs PyMuPDF + Pillow? | Verdict |
|---|---|---|---|
| **Cloudflare Pages / Workers static assets** | Static asset requests free and unlimited [S] | Static only | **Use for the front end** |
| **GitHub Pages** | Free static hosting [E, well known] | Static only | Fine alternative for the front end |
| **Fly.io** | shared-cpu-1x 256 MB about $2.19 per month; extra RAM $6 per GB per month; volumes about $0.15 per GB per month. Fly's own docs page still shows $1.94 and $5 per GB, so figures disagree [S, conflicting] | Yes, it is a normal Docker VM | **Good first choice.** 1 GB RAM is about $7 per month [E: 2.19 + 0.75 GB x 6] |
| **Hetzner Cloud** | CX23 2 vCPU, 4 GB, 40 GB: EUR 5.99 per month; CAX11 (ARM) EUR 6.49; 20 TB traffic included [S: Hetzner page]. The page showed every Cost-Optimized plan as **unavailable** on the day I checked, and a third-party report says this recurred from September 2026 [S] | Yes | **Best value if you can get one.** 4 GB RAM for about $7 is far more headroom than Fly. Check stock first |
| **Railway** | Hobby $5 per month, counted as usage credit; Pro $20 [S]. Some sources report a 2026 increase that I could not confirm | Yes | Similar cost to Fly; usage billing is harder to predict |
| **Render** | Free service has 512 MB RAM; paid "less than 1 CPU" 512 MB plan $7 per month; disk $0.25 per GB per month; free Postgres 256 MB RAM [S]. Free services spinning down after inactivity is from my memory, not verified here | Yes, but 512 MB is tight for page rendering [E] | Skip. Costlier per GB of RAM than Fly or Hetzner |
| **Vercel Hobby** | Python functions: 300 s maximum duration, 2 GB memory, 500 MB Python bundle; **non-commercial use only** [S] | Probably (wheels fit) [E] | Possible for the API, but the 300 s cap and no persistent disk push you toward a queue plus external database. Not worth the complexity |
| **Cloudflare Workers (free)** | 100,000 requests per day, **10 ms CPU time**, 128 MB memory [S] | No | Cannot do PDF work |
| **Cloudflare Workers (paid, $5 per month)** | 5 minute CPU time ceiling [S]. Whether PyMuPDF runs in Python Workers is **not verified** | Unverified | Do not bet on it |
| **Cloudflare Containers** | Needs Workers Paid ($5). Includes 25 GiB-hours memory and 375 vCPU-minutes per month; overage $0.0000025 per GiB-second and $0.000020 per vCPU-second; egress $0.025 per GB after 1 TB [S] | Yes (it is Docker) | Credible for 10 to 100 users, but per-second pricing makes the bill harder to forecast than a flat VPS |
| **Oracle Cloud Always Free (ARM)** | Historically 4 OCPU and 24 GB. A July 2026 report says Oracle quietly halved it, and community reports say instances were disabled after an August 2026 update. Idle instances can be reclaimed (7-day window, 20% CPU at the 95th percentile) [S, mostly secondhand] | Yes | **Do not build on it.** Free capacity that can vanish is not credible for students relying on it |
| **PythonAnywhere free** | 100 CPU seconds, 512 MiB disk, one web app, restricted outbound internet [S] | Unknown | No. Restricted outbound access means it cannot reliably call the Claude API, and 100 CPU seconds is gone after one PDF |
| **Deno Deploy** | Not verified | JavaScript runtime, not Python | No |

**Recommendation:** Fly.io (1 GB, one volume) or Hetzner CX23 for the Python app; Cloudflare Pages for the front end. Pick Hetzner if stock exists (more RAM per dollar, 20 TB traffic included). Pick Fly if not. Either way: one VM, one process manager, no orchestration.

**Licence note.** PyMuPDF is dual-licensed AGPL or commercial [S]. Running it behind a public web service under AGPL means publishing the service's source. For a free, open tool this is fine, but decide on purpose and keep the repo public (or buy the commercial licence) before launch.

## 3. The model bill

### Prices that matter [S: Anthropic pricing page, fetched 2026-12-04]

| Model | Input per MTok | Output per MTok | Cache read | Batch input / output |
|---|---|---|---|---|
| Claude Sonnet 5.5 | $2 | $10 | $0.10 | $1 / $5 |
| Claude Sonnet 5 | $2 | $10 | $0.20 | $1 / $5 |
| Claude Haiku 5.5 (prompts up to 100k tokens) | $0.10 | $0.50 | $0.01 | $0.05 / $0.25 |
| Claude Haiku 4.5 | $1 | $5 | $0.10 | $0.50 / $2.50 |
| Claude Opus 5.5 | $4 | $20 | $0.20 | $2 / $10 |

- Batch API: 50% off input and output. Cache reads: 0.05x to 0.1x of input price. The two stack [S].
- The Claude API has **no free tier** and new accounts get **no free credits**; minimum purchase is $5 [S].
- Models from 4.7 onward use a tokenizer that produces **about 30% more tokens** for the same text [S]. The project's $1.2 to $1.7 per paper figure may predate this. **Re-measure the real cost per paper on the model you ship before trusting any number in this document.** I did not re-derive it.

### The five levers

1. **Shared-analysis cache (the big one).** Analyse once, serve everyone. The saving depends entirely on the hit rate, which is unknown until real users arrive (section 8).
2. **Batch processing: 50% off.** It is asynchronous, so it cannot serve a user who is waiting. Use it for pre-analysing seed and popular papers and for any step that can run overnight. Live, on-demand analysis stays at list price.
3. **Prompt caching.** A paper analysis re-reads the same paper text and figure images across many calls (per-panel, verifier, review). Cache reads cost 5% to 10% of input price [S], so put the paper at the front of every prompt and cache it. Worth doing from day one; it lowers the $1.2 to $1.7 figure, but I have not quantified by how much.
4. **Route cheap work to Haiku.** Haiku 5.5 at $0.10 / $0.50 per MTok is one-twentieth of Sonnet 5.5 [S]. Candidates: re-explanations, reading-profile rewrites, translation, glossary lookups, evidence-card formatting. Keep Sonnet (or better) for panel understanding and the traceability verifier, where errors damage the product's main promise. Personalisation at about $0.08 instead of about $0.20 per read is my estimate [E].
5. **Per-user caps.** The only lever that bounds the worst case (section 7).

### Monthly model cost by scale

Assumptions [E], all editable:
- **Reads per active user per month: 4.** Undergraduates probably 1 to 3, PhD students and postdocs more. A guess; it is the second riskiest number after the hit rate.
- **Cache hit rate:** 10% at 10 users, 30% at 100, 50% at 1,000. A paper read for the first time by anyone is a miss. Friends reading unrelated papers barely overlap; at 1,000 users, course syllabi and journal clubs create real overlap.
- **Analysis cost per new paper: $1.10 blended** (mix of $1.50 live list price and about $0.75 batch for pre-analysed papers).
- **Personalisation: $0.20 per read** (from the project's $0.15 to $0.30 range), charged on every read including cache hits.

| Users | Reads | New analyses | Analysis cost | Personalisation | **Base total** |
|---|---|---|---|---|---|
| 10 | 40 | 36 | $40 | $8 | **about $48** |
| 100 | 400 | 280 | $308 | $80 | **about $390** |
| 1,000 | 4,000 | 2,000 | $2,200 | $800 | **about $3,000** |

**With the cuts from section 7** (cap on new analyses, Haiku personalisation at $0.08, 10% to 20% of users on their own key, hit rate nudged up by pre-analysis to 35% and 60%):

| Users | Funded reads | New analyses | Cost |
|---|---|---|---|
| 10 | 40 | 36 | about $45 |
| 100 | 360 | 234 | about $290 |
| 1,000 | 3,200 | 1,280 | about **$1,700** |

**Sensitivity at 1,000 users** [E]:
- Hit rate 70% instead of 50% (strong course overlap): analyses fall to 1,200; total about $2,100 at base prices, about $1,200 with the cuts.
- Hit rate 20% (readers pick niche papers): about $5,000 before cuts.
- 8 reads per user instead of 4: the bill roughly doubles.
- Worst case, no batch, no Haiku, 20% hit, 8 reads: about $10,000 per month. **This is why the cap is not optional.**

## 4. Storage

The project deliberately does not store PDFs. What it needs to keep:

| Item | Size [E] | Where |
|---|---|---|
| Paper analysis (walkthrough plan, claims, panel annotations, evidence cards, provenance, coverage map) | roughly 0.2 to 0.5 MB of JSON per paper | SQLite |
| User profile, reading profile, "what I know", library, "I didn't get this" history | a few KB per user | SQLite |
| Panel crops (40 to 80 panels per paper) | roughly 4 to 8 MB per paper | Object storage, **open-access papers only** (see below) |
| Post-publication status cache (Crossref, PubPeer) | tiny | SQLite |

At 1,000 users the first year is perhaps 5,000 to 10,000 unique papers: **under about 5 GB of JSON and under about 80 GB of crops** [E].

**Costs [S for prices, E for sizes]:**
- **SQLite on the VM's volume.** Fly volume about $0.15 per GB per month, so 10 GB is about $1.50. On Hetzner the 40 GB disk is included. One writer process is fine for this load.
- **Backups:** Litestream (or a nightly `sqlite3 .backup`) copied to Cloudflare R2. R2: first 10 GB free, then $0.015 per GB per month, egress free, 1 million writes and 10 million reads per month free [S]. Even 80 GB of crops is about $1.05 per month.
- **Managed Postgres: not needed.** Supabase free pauses after 7 days of inactivity and caps at 500 MB; Neon free is 0.5 GB per project [S, secondary]. Both suit experiments and are a poor fit for a service students depend on. Move to Postgres only when you need more than one writer machine, well past 1,000 users.

**A legal flag that affects storage design (not a cost issue).** The synthesis found only about 30% of papers allow their figures to be redisplayed freely. Storing and serving panel crops of paywalled papers to many readers is redistribution. Safer design: store crops only for open-access papers with a permissive licence, and for everything else render crops in the reader's own browser from a PDF the reader supplies (the browser-extension route already in the plan). This is my concern as a non-lawyer and should be checked before launch. It also keeps storage near zero.

## 5. The free-tier trap

Where free tiers break for **this** workload:

| Limit | Who hits it | Why it matters here |
|---|---|---|
| **Request timeouts** | Vercel Hobby (300 s cap) [S]; most serverless platforms | A paper analysis takes minutes. It must run as a **background job** with progress polling or server-sent events, never as one HTTP request. A long-lived VM avoids the whole class of problem |
| **CPU time caps** | Cloudflare Workers free (10 ms), paid (default 30 s, max 5 min) [S]; PythonAnywhere free (100 CPU seconds) [S] | Rendering 40 to 80 panels exceeds these immediately |
| **Memory** | Cloudflare Workers 128 MB [S]; Render free and $7 plan 512 MB [S]; Fly 256 MB default [S] | Pillow plus PyMuPDF on large figure pages can need several hundred MB, more if several pages render at once [E]. Plan for **1 GB minimum, 2 GB comfortable**, and render one page at a time |
| **Cold starts** | Fly auto-stop machines, Render free spin-down, Cloudflare Containers [E] | A student opening the app after an idle period waits seconds. The front end is static so has none. Keep the API machine always on at this scale; it costs about $7 |
| **Idle reclaim and quiet cuts** | Oracle Always Free [S]; Supabase pause after 7 days [S] | The service silently disappears. Do not build on it |
| **No persistent disk** | Vercel, Workers | SQLite needs a disk. Forces an external database, which adds cost and a failure point |
| **Outbound network** | PythonAnywhere free [S] | Restricted outbound access can block calls to the Claude API. Disqualifying |
| **Non-commercial terms** | Vercel Hobby [S] | Fine for a free tool, but awkward if you ever take donations or sponsorship |
| **Egress charges** | Cloudflare Containers $0.025 per GB after 1 TB [S]; Fly bandwidth (price not verified here) | At this scale text and compressed crops are small. R2 and Hetzner (20 TB included) make it a non-issue. Avoid serving crops from a platform that bills egress |
| **Anthropic rate limits** | New API accounts start on the low "Start" tier [S] | A burst of 50 friends analysing at once could throttle. Queue jobs; this also smooths the bill |

## 6. Staged plan

### Stage 1: first 10 friendly users, about $50 to $55 per month [E]
- **Deploy:** Cloudflare Pages front end (free); one Fly.io machine at 1 GB with a 1 GB volume (about $7), or Hetzner CX23 if in stock. SQLite. Nightly backup to R2 (free). Domain about $10 to $15 per year [E].
- **Model:** pay as you go; buy $20 to $50 of API credit up front [S: $5 minimum] and set a hard monthly spend limit in the Console.
- **Pre-analyse 20 to 30 papers** the friends are likely to read (the project's own test papers plus a few classics per subfield) through the Batch API: about $20 to $25 one-off [E: 30 x $0.75]. The first reader of each gets an instant result.
- **What you learn:** the real cost per paper, real reads per user, real overlap. Replace every assumption in section 3 with measured numbers before moving on.
- **Gate to stage 2:** measured cost per paper known; users come back unprompted; zero silent failures in job processing.

### Stage 2: 100 users, about $300 to $400 per month [E]
What changes:
- **Applications for credits go in now** (section 7). Approval takes weeks, so apply at 10 users, not 100.
- **Per-user cap** of about 3 new analyses per month (cache hits unlimited), with a clear message and the bring-your-own-key option when reached.
- **Haiku routing** for personalisation and re-explanations.
- **Job queue and concurrency limit** (2 to 3 analyses at once) so VM memory is never exceeded.
- **Hosting:** upsize to 2 GB on Fly (about $13) or use Hetzner CX23. Add free uptime monitoring.
- **Cost:** hosting about $7 to $15; storage under $1; model about $290 to $390.

### Stage 3: 1,000 users, about $1,300 to $3,000 per month [E]
What changes:
- **The bill needs a funder.** At $1,200 to $3,000 per month, the founder alone paying is not sustainable for a free tool. It needs credits, a grant, or an institution (section 7). If none arrive, lower the cap or raise the share of bring-your-own-key users rather than degrading quality.
- **Hosting:** two small machines (web, worker) or one 8 GB box, still SQLite unless write contention appears. About $15 to $40.
- **Pre-analysis on a schedule:** batch-analyse papers that many users have queued or searched, plus trending papers in target journals.
- **Operational:** error budgets, a correction path (a re-analysis must propagate to all readers, per the video-walkthrough note in `docs/USP.md`), abuse limits (one account hammering the API).
- **Cost:** hosting $15 to $40; storage $1 to $5; model about $1,200 to $3,000.

## 7. Ways to cut cost without hurting quality

1. **Pre-analyse popular papers in batch.** Half price, and it removes waiting for the first reader. Choose papers by demand: queued, searched, or assigned in public syllabi.
2. **Bring your own API key.** A user pastes their own Anthropic key and pays for their own new analyses; cache hits stay free for everyone. Good for PhD students with lab accounts and for senior researchers. It conflicts with the "AI is built in, no meter" promise in `docs/USP.md` section C, so keep it **optional and only once the free allowance is used up**. The analysis it creates still goes into the shared cache, so one person's key benefits all.
3. **Per-user allowance.** Say 3 new analyses per month free; cached papers unlimited. The cost control that does not touch quality.
4. **Institutional hosting and sponsorship.** A university library, graduate school or department could host the app or fund the API bill. This is a real avenue for a tool aimed at students and professors; I have no data on specific programmes. One sponsoring department with 50 users is worth more than 50 individual friends.
5. **Open-source models for cheap tasks: not worth it yet.** Haiku 5.5 is $0.10 per MTok input and $0.50 output [S]. At 1,000 users the personalisation bill on Haiku is a few hundred dollars [E]. Renting a GPU or running an open model yourself costs more in money and time than that, and a weaker model on re-explanations risks the "never assume" rule. Revisit only if Haiku-class spend passes about $1,000 per month [E].
6. **Donated credits and programmes.**
   - **Anthropic AI for Science:** launched May 2025, free API credits for researchers in academia and nonprofits, focus on biology and life sciences, original award up to $20,000 over 6 months [S]. A later announcement says it was expanded with up to $50,000 per project and that any researcher may apply, but this conflicts with earlier language limiting it to research institutions [S, conflicting]. **Check the current terms and eligibility; the founder is an independent, so partnering with an academic collaborator may be needed.** The fit looks good (biology, science community, free tool). $20,000 would cover roughly 7 months of the stage 3 base-case bill [E].
   - **Anthropic general:** the pricing page says academic and research discounts "might be available" and volume discounts are negotiated case by case [S]. Email sales once you have real usage numbers.
   - **AWS:** Activate Founders $1,000 up to $5,000; Portfolio up to $200,000; Activate credits now work on Bedrock foundation models (May 2026 post); a separate AWS Cloud Credit for Research programme exists [S]. Activate normally needs a startup entity; research credits need an academic applicant [E]. Claude on Bedrock is a route for using these credits.
   - **Google Cloud:** research credits for faculty, PhD students and research staff (a third-party guide says awards from several thousand up to $100,000+); Google for Startups tiers reported at up to $2,000 and up to $200,000, sources conflict [S, conflicting]. Claude models are offered through Google Cloud, so these credits could in principle pay for Claude [S: Anthropic pricing page lists it as a platform].
   - **I did not find** a Claude for Education or startup-credit programme page in my searches. Ask Anthropic directly.
7. **Make the cache work harder.** Normalise papers by DOI so the same paper reached by PMC copy, preprint or publisher link maps to one analysis. A missed hit is a $1 mistake.

## 8. The riskiest assumption

**The shared-analysis cache hit rate.** Every cost number above rests on how often two readers want the same paper. If students read mostly different, niche papers, the "popular paper costs nothing for the second reader" economics never kick in and the bill scales linearly with users: about $5,000 per month at 1,000 users even at base prices (20% hit rate), and roughly double that at 8 reads each [E].

Why I think it is the riskiest:
- It is **unmeasured**. Every other input (list prices, hosting) is a number I can look up. This one only real use reveals.
- Friends, the first 10 users, will give a misleadingly low overlap.
- It depends on **how users find papers**. Assigned course readings and journal clubs produce high overlap; free exploration produces low overlap. The undergraduate and journal-club features push toward overlap; "ramping up on a new field" pushes away from it.
- The sibling risk is **reads per user per month**. If it is 2, the bill halves; if 10, it more than doubles.

**How to de-risk, cheaply:** from user 1, log (paper DOI, user, new or cached) and the real cost of every analysis. At stage 1, with 10 users, you will already see whether cost is dominated by new papers. If the hit rate is under 30% at 100 users, make the per-user allowance the main control and lean on bring-your-own-key, institutional sponsors and credits rather than hoping for the cache.

**Second riskiest, less obvious:** the **cost per paper itself** may differ from $1.2 to $1.7 on the model you ship, because of the 30% tokenizer difference and because real papers with 80 panels and supplements vary widely [S for tokenizer, E for the rest]. Measure on your 20 test papers before launching stage 1.

## Sources

- Anthropic pricing (model, batch, caching, no free tier, tokenizer note): https://platform.claude.com/docs/en/about-claude/pricing
- Anthropic AI for Science programme: https://www.anthropic.com/news/ai-for-science-program , https://support.claude.com/en/articles/11199177-anthropics-ai-for-science-program , expansion: https://anthropic.com/news/expanding-support-for-scientists
- Fly.io pricing: https://fly.io/docs/pricing/ and https://fly.io/pricing-update/
- Hetzner Cost-Optimized plans: https://www.hetzner.com/cloud/cost-optimized ; availability report: https://www.bitdoze.com/hetzner-cloud-cost-optimized-plans/
- Oracle Always Free: https://docs.oracle.com/iaas/Content/FreeTier/resourceref.htm ; July 2026 limit report: https://infoq.com/news/2026/07/oracle-cloud-free-tier-limits/
- Cloudflare Workers pricing and limits: https://developers.cloudflare.com/workers/platform/pricing/ and https://developers.cloudflare.com/workers/platform/limits
- Cloudflare Containers: https://developers.cloudflare.com/containers/pricing/
- Cloudflare R2: https://developers.cloudflare.com/r2/pricing/
- Render: https://render.com/pricing
- Railway: https://docs.railway.com/pricing/plans
- Vercel limits: https://vercel.com/docs/functions/limitations and https://vercel.com/docs/plans/hobby
- PythonAnywhere free accounts: https://help.pythonanywhere.com/pages/FreeAccountsFeatures/
- PyMuPDF licensing: https://github.com/pymupdf/PyMuPDF/
- Supabase and Neon free tiers (secondary sources): https://neon.com/guides/neon-vs-supabase-free-plan , https://dev.to/mahdi_benrhouma_fe1c6005/supabase-free-tier-limits-in-2026-what-you-actually-get-and-when-you-will-hit-them-4mhe
- AWS Activate and research credits: https://aws.amazon.com/aws-startups/learn/everything-you-need-to-know-about-aws-activate-credits/ , https://aws.amazon.com/research-credits/
- Google Cloud research credits: https://edu.google.com/intl/en/programs/credits/research/
