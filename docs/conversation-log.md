# PaperLens: founding conversation (full log)

The full text of the first PaperLens session (2026-12-01, session 43ec7d22), copied word for word. The founder's messages were dictated, so the wording is unedited. Tool calls are listed by what they did. The distilled product concept lives in [PRODUCT.md](PRODUCT.md). Where this log and PRODUCT.md disagree, the founder's later message wins.

---

## 1. Founder

> hello, please make another folder for a new project. Please save this folder somewhere. It's not synced on the Derichico drive as usual. It's another project that we are working on I will be using my personal GitHub. So the idea is basically about reading scientific papers. I have been in the science field before, and a lot of my friends are in the science field, and it is a very tedious task to read research papers because they are very lengthy, they have so many details, so many complex words, and especially the diagrams. Some diagrams are just very hard to interpret because they're so complex, and then there are these small words under it, and then the description of the diagram is very confusing. So it's a very tedious task to read research papers when you're in the field of science, when you're trying to research something, when you're trying to write your own research paper or review paper, and then you have to read several other papers to be able to frame thoughts around it, or quote them in your paper. You basically get what I'm trying to pinpoint. So this is a very major pain point, and I want to build a solution that is helpful in the field of science. So end to end, let's say someone comes and uploads a paper, and the tool should be able to explain the paper to the user in such a way that they actually save time, they understand the paper, they understand what's going on in the diagram seamlessly. Just make things and their life simpler for them. So this is roughly the idea that I'm going on with. Let's make a folder for this project, and we'll be pushing everything to my GitHub. And I want to discuss with you and understand what kind of a solution we can build for this. And it has to be very real, not like a generic Claude tool or solution. It has to be, since it's a real problem, we need a real solution, and we need to think honestly in that direction. And brainstorm and come up with something which is actually helpful buildable and end-to-end working very, very, very well. So that's how I want this to go.

*Action (Bash): Check memory, home folders, and git setup*

*Action (Bash): Look for existing local project folders*

*Action (Bash): Create project folder and init git repo*

*Action (Write): C:\Users\ShambhaviJha\PaperLens\README.md*

*Action (Write): C:\Users\ShambhaviJha\.claude\projects\C--Users-ShambhaviJha\memory\paperlens-project.md*

*Action (Bash): Add memory index entry*

---

## 2. Claude

I've set up the folder. Below is my honest take on what's worth building.

#### Setup
- **Folder:** `C:\Users\ShambhaviJha\PaperLens`. It sits in your home folder next to Jharokha and outside OneDrive, so it doesn't sync to the Derici drive.
- **State:** git is set up on a `main` branch, and there's a short [README.md](../README.md) with the problem statement. "PaperLens" is only a working name, and renaming it later is easy.
- **GitHub:** nothing is connected yet. Create an empty repo under **shambhavi-git** and send me the name. I'll connect it and push, the same way as your other personal repos.

#### First, the honest part: "chat with your PDF" is already taken
If we build "upload a paper, get a summary, ask questions," we'll lose. SciSpace, Elicit, Consensus, NotebookLM, ChatPDF and Semantic Reader already do this. Your friends can also drop a PDF into Claude or ChatGPT for free. A summary doesn't fix the real pain anyway: researchers can't **trust** it, and they still have to go back to the paper to check it.

Here are the gaps I see, and they line up with what you described:

1. **Figures are badly handled everywhere.** Most tools extract the text and treat each figure as one flat image. Nobody does a good job of: "This is panel 3C. Here's the part of the caption that describes it. Here's how to read this kind of plot. 'KO' means knockout, defined on page 4. In the text, the authors say this panel shows X. That's what it shows, but n=3."
2. **Trust.** Scientists can't cite what they can't check. Each explanation needs to link to the exact sentence, page or figure region it came from.
3. **Explanations aren't adjusted to the reader.** A chemist reading an immunology paper needs different help from an immunologist reading the same paper.

#### What I'd propose: a reading companion built around figures
It would show the paper on one side and the explanations on the other, with everything linked:

- **2-minute triage:** what question the paper asks, how they tested it, what they found, how strong the evidence is, and whether it's relevant to *your* topic. This helps you decide whether to read the paper at all, and with a 40-paper reading list, that's where most of the time gets saved.
- **Figure explainer (the main feature):**
  - Automatically split multi-panel figures into their panels.
  - Match each sentence of the caption to its panel.
  - Expand every abbreviation using where the paper defines it.
  - Explain how to read the plot type (volcano plots, Western blots, Kaplan–Meier curves, flow cytometry gates and so on).
  - Show which paragraphs talk about each panel.
  - Point out where the authors' claim goes further than the panel actually shows.
- **Jargon on hover**, adjusted to the reader's background, which they set once.
- **Evidence cards for writing:** each claim comes with the exact quote, page number and a ready-to-use citation, exported to Zotero or BibTeX. This is what turns the tool into something you use for writing papers and reviews.
- **Later:** a matrix comparing several papers side by side (methods, sample sizes, results) for review writing.

#### Technical reality
- **The hard part is getting clean structure out of the PDF**, not the AI explanations. That means reliable sections, figures, panels, captions and references. Tools exist for this (GROBID, Docling, MinerU, PDFFigures), but panel splitting and tiny labels are still error-prone. We'd crop each panel at high resolution before the vision model reads it.
- **Grounding can be checked in code.** Every quote the model gives has to match the PDF text exactly, or we don't show it. That's what sets it apart from a plain Claude chat.
- **It's buildable by a small team.** A first version works on one paper at a time, as a web app with the PDF viewer and side panel described above. It takes a few weeks to get working on real papers and a lot longer to make reliable, and that reliability is the product.

#### How I'd make sure it's real
Before writing much code, ask 6 to 8 of your friends for **one paper whose figures annoyed them**. Run those papers through a rough version of the pipeline, sit with each friend while they use it, and score whether the figure explanations were correct and actually saved them time. Those 20-odd papers become the test set we measure every improvement against.

#### Questions for you
1. **Which field were you in, and which fields are most of your friends in?** I'd start with one domain, probably biomed or life sciences, because figure types and vocabulary vary a lot between fields.
2. **Who is it for first:** PhD students and postdocs reading a lot, or people in industry (pharma R&D, which ties in with Codon Labs)?
3. **What's the goal:** a side project, a free tool for the community, or something you want to turn into a business? That decides how much we invest in accounts, payments and hosting early on.
4. **Where should it live:** a standalone web app, or a Zotero plugin? Researchers already keep their papers in Zotero, which makes a plugin a strong option, though it's harder to demo.

Once you answer these, I'll turn the direction into a one-page product spec in the repo and set up the figure-extraction prototype on a few real papers.

---

## 3. Founder

> No, so it's not anything like size space, elicit, consensus, notebook, LM, chat PDF, or a semantic reader. I don't want the user to upload a paper and get a summary. Any AI can generate a summary. That's not the pain point here. And then the user will have to ask questions to know more. No. The pain point is actually going through the whole paper and be able to understand it, including the diagrams, and not get a stupid summary and then how is someone supposed to answer questions to understand a paper he has not read? So that is just very dumb. Let's I mean, you're not even thinking in the right direction. How come you're suggesting chat with your PDF is already taken? I never ever incline towards something like that. Please stop assuming. This is going to be a very real solution. And we cannot be acting like dumbasses here. I like the part where the user gets a summary about different questions, what, why, when, is it relevant to your paper. That is amazing. But what are we doing beyond that? If they find the paper to be relevant, yes, they will have to go on and read the 40-page paper. And that is the exact solution that we are trying to solve here. We don't want the user to go and read that paper completely, but still understand the paper completely. So we need to think in that direction. Regarding the figure explainer, I am not sure exactly how it's going to work, because there are so many types of figures, so many complex things, and we need a tool that actually first reads the whole paper, understands every figure to X, Y, Z, like literally completely understands the paper, every figure, what the diagram is doing, what it's trying to show. It's not going to be like a generic tool that just, okay, I've gone through the paper, I know what it is doing, here is your summary. No, we need something that actually goes through the figure properly and is able to help the user. It's not going to be the user asking questions. I am trying to understand how we can build something that a user can use to read the whole paper and not just a summary. I also love your evidence card point. The ready to use citation is very interesting. So yes, we can keep it. Because it is helpful. And then, okay, matrix comparing several papers side by side is also interesting because they can, find similar papers. Which is helpful to them. But again, they have to be able to understand that paper instead of actually going and reading it because it's very Perhaps it's not even about uploading a PDF. Maybe a link from Sci-Hub to the paper can also work, and the tool has to, go through the entire paper very, very, very properly. Think like a researcher an experienced 20+ years of experience research scientist, and go through the paper like that, and then they have to teach it to the user, And again, you suggested a web app with the PDF viewer and side panel. Every solution does not have to be a web app. So don't act like AI. We are building this together. Sure, web app is amazing, but it should also work seamlessly if you are suggesting it. Okay. And we can actually explore the best solution for this problem. So please use your brains.

---

## 4. Claude

You're right. I fell back on the category of existing tools, and none of them solve this. Here is the direction worked through properly.

#### What we're actually replacing
We're not replacing *reading*. We're replacing **having a senior scientist walk you through the paper at journal club.** A 20-year PI doesn't read a paper from start to finish. They treat it as an **argument**:

> Here's the question → here's why it matters → experiment 1 tests this part → this panel is the evidence → look *here*, compare *this* to *that* → that works, so they asked the next question → experiment 2 → … → here's what's proven, what's suggested, and what's overclaimed.

Papers are written in a compressed format meant for peer review, not for understanding. Methods are separated from results, figures are separated from the text that explains them, and abbreviations are defined three pages back. **The tool reads the whole paper and rebuilds it as that argument, then teaches it to you step by step.** That's not a summary, because nothing is dropped. It's the same content, reordered and translated into the order your brain needs.

#### What the user gets: a guided walkthrough with full coverage
**1. Triage (the part you liked).** Question, approach, key finding, strength of evidence, and relevance to *your* topic. If it's relevant, you go on to:

**2. "What you need to know first."** These are only the 3 to 5 concepts this paper assumes, such as "what a CRISPR screen is" or "what a knockout mouse tells you," skipping anything your background already covers.

**3. The walkthrough: one step per experiment or claim.** Each step contains:
- **The question at this point:** "Does protein X actually go to the mitochondria?"
- **Why they asked it:** how it follows from the previous step.
- **What they did:** the method in plain language, with only the detail needed to judge the result.
- **The figure, taught:** the original panel with an annotation layer on top of it:
  - Labels expanded to full names.
  - Numbered callouts showing where to look: "① this lane is the control, ② this is the knockout, and the band disappears."
  - The matching piece of the caption placed right next to the panel.
- **What it shows, and what it doesn't:** controls, n, statistics, and caveats a reviewer would raise.
- **The takeaway:** one sentence, which leads into the next step.

**4. Coverage guarantee.** This is what makes it different from any summary. Every main figure panel and every key claim gets accounted for, and the tool shows that: "18/18 panels covered; Supp. Fig. 4 included because Fig. 3's conclusion depends on it." If you finish the walkthrough, you've seen all the evidence in the paper.

**5. Expert assessment.** What's solid, what's suggestive, what's overclaimed, and what's missing. This is what lets you cite the paper responsibly.

**6. Evidence cards, citations, and a multi-paper matrix.** These come out of the walkthrough as a by-product. Every step is already a claim plus its evidence plus a page reference.

Target: **understand a 40-page paper properly in 15 to 20 minutes**, with every statement one tap away from its source in the original paper. The original paper becomes the reference you check, not the thing you read.

#### How the system actually understands figures
This is the hardest part and the real moat. One vision call looking at a figure will misread things. Real understanding comes from **combining several sources for each panel**:
1. **The image:** each panel cropped at high resolution, with its text read and its layout detected.
2. **The caption:** split into sentences, each matched to its panel.
3. **The results text that cites the panel**, wherever "Fig. 3c" appears.
4. **The methods** behind that panel, plus supplementary source data where journals publish the numbers.
5. **A reading guide for each figure type.** This is a curated library: how to read a Western blot, volcano plot, Kaplan–Meier curve, flow-cytometry gating, dose–response curve, UMAP, microscopy with scale bars, or a pathway schematic. For each type it says what to compare, which controls must be present, and the typical pitfalls.

The reading guides are where *your* domain expertise goes into the product. That's what makes it read like a researcher rather than a generic model, and it's hard to copy.

Rules that keep it honest:
- No number is stated unless it's in the text or the source data. Values read off a plot are marked "≈".
- Low-confidence readings are flagged, not hidden.
- A separate checking pass compares every explanation against the source and removes anything it can't trace.

#### Reading the paper the way a PI would (the processing pipeline)
The system reads the paper in several passes:
1. **Parse:** sections, figures, panels, captions, references, and supplementary material.
2. **Argument map:** the central claim, the sub-claims, and which panel supports which claim.
3. **Deep read of each panel**, using the combined sources above.
4. **Reviewer pass:** critiques the science and checks the explanation against the source.
5. **Teaching pass:** writes the walkthrough adapted to the reader's background.

Each paper is processed once and cached, so a popular paper costs almost nothing for the next user.

#### Getting the paper in
I'd avoid building on Sci-Hub. It's illegal in many countries, and a product that depends on it can be taken down, which kills it. The same result can be had legally:
- **DOI or link:** we fetch the open-access version where one exists (PubMed Central, bioRxiv, Unpaywall). A large and growing share of biomedical papers is available this way.
- **Browser extension:** an "Explain this paper" button on the publisher's page. It uses the reader's own institutional access, so paywalled papers work without us hosting them.
- **PDF upload** as a fallback.

#### Form factor, chosen for the problem
The walkthrough is a sequence of **steps (cards), not a PDF**, so it isn't tied to a desk:
- **Works on phone and tablet.** Today it's practically impossible to read a paper on a phone. Going through papers step by step on the commute is a real new behaviour, and only this format allows it.
- **Browser extension** for getting papers in, from the place researchers already find them.
- **Web app** as the home for your library, walkthroughs, evidence cards and the comparison matrix.
- **Exports** the walkthrough as notes and pushes citations to Zotero.

#### The right first step
We should design the **output** before building any pipeline. Send me **one paper from your field that you know very well**, ideally one with nasty figures. I'll produce a full walkthrough for it as a gold standard. You judge it as the expert: is it complete, is it correct, did it teach you? That fixes the format. Then we build the pipeline to reproduce that quality automatically and test it on papers from your friends.

Which field were you in? I'll build the first reading guides for its figure types.

---

## 5. Founder

> I think every paper also cites a lot of other papers. So perhaps that if the tool can actually go to which citing it is and find that paper online, and then read that paper to come back to this paper and understand why the argument was made, that would also be very, very interesting. And there could be a whole section to ask questions for sure if the user has a question or does not understand something. Maybe he can point that out, and then the tool takes them through it again. And in more layman terms. So the another issue is that some words are way too complex for someone to understand. So perhaps it can be explained to them in very simple language, in layman terms. I'm not saying if someone asks what a flower is and you start to go into a lot of details about the whole flower anatomy and all of that in layman terms, but layman terms, I'm just saying simplify the language is the is what we want, instead of actually taking something taking one sentence and then just to explain it, making 5 sentences out of it just to, make the user understand. That would only lead to the user reading way more than how long the paper already is. So we just want to make this a simple. The part about finding other papers by DOI link or whatever, um, I feel like yes, this tool should be able to scrape the entire web to be able to find the paper. I know a lot of sites have them logged, but there are a lot of other workarounds people use to actually be able to find that paper. So perhaps that would be helpful. A user can also, just like we customize our Claude and add skills, a user can also go to their profile and custom how something specific that will help them in understanding. Like, let's say they do not understand they are dyslexic, okay, so they can point it out. Or maybe they understand better in very, very, very layman language, or they understand better if we take a situation and compare it with a different situation. Let's say there is a problem that, like in the paper that we're trying to explain to the user, but maybe the user will understand better if we give a real life comparative or something. So if there's an option for the user to customize how they understand things better, that can be one thing. Another very interesting thing is if now the paper is read by the tool, now it's the tool's turn to make the user understand it. So instead of having the user to read the understanding that the explanation the tool is giving them, maybe there can also be an option where the tool can read it out. Like basically talk to the user. Talk not in the sense of an AI, which is back and forth, just a one-sided talking, like narration. Exactly, like narration. So I think that could also be a very cool option for someone who is not, who just wants to like listen and understand Also, there can be per user. The papers that they upload or anything can be saved somewhere. Even if it's not the document saved, the PDF, maybe it can be just a link so it consumes less space, or even the name of the paper is fine. So they can, go back and see which papers they have read and understood, and if they click on it, the explanation from the tool comes back, so they are able to revise. There can be a revise option by itself. So, they can be reminded of the important parts about the paper and,

*Action (Write): C:\Users\ShambhaviJha\PaperLens\docs\PRODUCT.md*

---

## 6. Claude

All of these fit, and they make the product stronger. I've written the whole concept so far into [docs/PRODUCT.md](../docs/PRODUCT.md) in the project folder so nothing gets lost. Here is what I added on each idea.

**Following citations.** This is a strong idea. It also gives the tool real context that no one else has. Two refinements make it work in practice:
- **Only follow the citations the argument depends on.** A paper cites 50 to 150 others, and most are background. The tool sorts each citation by its role: background, method borrowed, result being built on, or result being contradicted. It only reads the ones that matter, and only one level deep. Otherwise one paper turns into 100 papers.
- **Bonus: a citation check.** Papers often describe a cited result slightly wrong, or more strongly than the original says. Once we're reading the cited paper anyway, the tool can flag that. This is exactly what an experienced reviewer would catch.

**"I didn't get this."** The user points at a word, sentence or figure, and the tool explains it again more simply. I've made your rule a core principle: **simpler, not longer.** We rewrite the sentence, we don't add five more. Asking questions is still there, but as a fallback, not the main way to use it.

**Reading profile.** Your dyslexia and analogy examples fit in naturally. I added one more option: **explanations in the user's first language.** A huge share of researchers aren't native English speakers. The design point that makes this affordable: the heavy reading of a paper happens **once** and is stored. The personal teaching style is a cheap layer on top. So 1,000 users with 1,000 profiles don't mean 1,000 full reads.

**Narration.** Yes, one-way, like a lecturer. Figures make audio tricky, so I split it into two modes:
- **Watch mode:** the narration plays and the callouts on the figure light up in sync ("look at lane ③…").
- **Listen-only mode:** the script is written for the ear and describes figures in words, for the commute.

**Library and revision.** We store the DOI, title, the walkthrough and the user's notes, not the PDF. That's lighter, and it also keeps us clear on copyright. Revise gives a 2-minute recap of the key points plus the user's own highlights, with optional reminders spaced over time.

**Finding papers online.** I want to be straight with you here. I'll make the search very thorough:
- open-access versions
- PubMed Central and Europe PMC
- preprint servers
- university repositories
- copies the authors uploaded themselves
- the user's own university access through a browser extension
- a one-click email asking the author for a copy

That legally covers a large share of papers. But I won't build Sci-Hub or similar workarounds into the product. If this ever has users, that's the fastest way to get it shut down or sued. Individuals can do what they like. The product can't.

**One honest warning about scope.** This is now a big product. Everything above is only worth something if the core walkthrough is excellent. That's why the build order in the doc starts with one hand-made walkthrough of a real paper to set the quality bar.

Your message cut off at "remind them of the important parts about the paper and…". What was the rest? Also, two things I still need from you:
1. **Your field.** I'll write the first figure reading guides for it.
2. **One paper you know very well.** I'll make the gold-standard walkthrough from it.

---

## 7. Founder

> Also, please don't ask me to get a paper from my field. Just start working. Go on the web, look at we are mainly right now focusing on biology papers because that's what I was in and my friends are. They're in neurobiology, and then a lot of bio what is it called, the biotech thing. Bioinfo, I'm not sure. And yeah, so just go out there, find papers, look at how hard they are across, find as many papers as you can. Okay, go through hundreds, thousands of them, and try to create an understanding of how the tool can understand the paper, the diagrams, the difficulty, the complexness, so please deploy multiple agents to go out there and do this. And do it efficiently. It's not like a one-time run. You understand and come back with context and start building. This context should be saved somewhere. The tool should know what it's doing. So I understand that you made a project folder, but the project folder is not open here. I need you to open it right here in this chat. I don't want to lose this chat. That's why the first thing I told you to do was to create a project and open it here. So after that, the discussion can continue and we don't lose context.

---

## 8. Claude

I'll attach the project folder to this window so the chat stays open, save the project context into it, and then start the research agents.

*Action (Bash): Check VS Code CLI and Python, create research folder*

*Action (Bash): Add PaperLens folder to the current VS Code window*

---

## Note added in session 2 (2026-12-01)
The founder confirmed message 7 above was their last message in that session. A message before it was cut off at "So, they can be reminded of the important parts about the paper and,". Session 2 picked up from message 7: saving this context and starting the research agents.

## Later decisions (session 2, 2026-12-01)
- **Name:** the product is **ReTeach Paper**. The repo was renamed from Research-pal to `shambhavi-git/ReTeach-Paper`. We rejected Research Pal (ResearchPal exists), Pocket PI (domains and products taken) and plain ReTeach (three edtech companies use it).
- **Git identity:** commits are authored as `shambhavi-git <mail.shambhavijha@gmail.com>`, never with the work email.
