# Portfolio demo: diagnosis, references and recommended direction

Date: 2026-12-26. Research stage of the demo design, following the user's design brief (`MY_UI_UX_DESIGN_PREFERENCES.md`, with one waiver: the page may be as visually interactive and demonstrative as the content needs). Nothing is built. Evidence is marked: **verified** (read in a search result from the source or its documentation), **inferred** (from summaries or my reasoning), **unverified** (a claim I could not trace). I could not open full pages (no direct page-fetch tool in this session), so references rest on search results and their snippets.

## 1. Diagnosis: what the page must do

**Audiences and their time.** A recruiter skims and decides in seconds; an engineer evaluating the work wants rigor, limits and the repository; both arrive on the same URL. Evidence on attention is weak: a resume eye-tracking study found about 7 seconds for the first screen ([TheLadders, 2018, commissioned, not peer reviewed](https://www.bu.edu/com/files/2018/10/TheLadders-EyeTracking-StudyC2.pdf)), and one developer reported a 57-second average portfolio session that rose to over four minutes once the first case study was strong (anecdote, one person). Design for three depths: a 10-second read, a 90-second watch, a 10-minute exploration.

**What the content is.** A pipeline with a clear story: hidden text enters a supplier note, a defense sits in front of an AI assistant, the assistant acts on a procurement sandbox, an independent checker judges the result. The finding is a trade-off with one lever: safety against usefulness, and the guard model's capability decides it. The recorded material is real and sufficient: every episode keeps the note shown to the assistant, the defense output, each action and the checker's verdict.

**The problem the user named.** People are lazy: many will not click. Others want to poke. The page needs a mode for each without making the passive one feel like a lesser version.

**Evidence on watch versus do.** Interactive-demo vendors converge on offering both a guided path and a self-serve one; guided tours help passive evaluators, and a tour forced on someone who wants to touch the product frustrates them ([Guideflow](https://www.guideflow.com/blog/interactive-demos-vs-sandboxes), [Navattic](https://www.navattic.com/blog/sandboxes-interactive-demos-demo-automation), [Storylane](https://www.storylane.io/blog/when-sandbox-demos-dont-work); vendor blogs, marketing grade). One vendor reports a 123% higher completion rate for self-triggered tours than auto-triggered ones (Supademo, unverified method). Implication: never autoplay with sound or motion on load; show a strong still frame with an obvious Play, and let any interaction take over.

## 2. References (borrow, adapt, avoid)

| Reference | What it teaches | Borrow | Adapt | Avoid | Evidence |
|---|---|---|---|---|---|
| [Transformer Explainer](https://arxiv.org/abs/2408.04619) (Georgia Tech) | overview first, click into any part; intermediate steps collapsed by default; user types their own input | overview-then-detail structure; collapsed detail | our overview is the pipeline, details are the filter output and the action log | running a model in the browser | verified (paper and README, via search) |
| [bbycroft LLM visualization](https://github.com/bbycroft/llm-viz) | guided steps in a left column with a visual on the right and a Continue control | the step column plus stage layout | 5 steps, not dozens | 3D rendering weight | verified layout, inferred rationale |
| [Distill: communicating with interactive articles](https://distill.pub/2020/communicating-with-interactive-articles/) | reactive diagrams that let readers change a parameter and see the result | one parameter that changes real numbers | the guard-size control | many unrelated widgets | snippet only |
| Bartosz Ciechanowski's articles | building a mental model one step at a time by direct manipulation | step-by-step build-up | restrained, few controls | long essay length | inferred (could not verify technique) |
| [Anthropic attribution graphs](https://transformer-circuits.pub/2025/attribution-graphs/methods.html) | prune a dense graph to the nodes that matter; linkable sections; inline interactive diagrams | pruning to the few elements that explain the result; deep links to sections | link every chapter | dense node-and-edge canvases | verified (methods summary) |
| [Inspect log viewer](https://inspect.aisi.org.uk/log-viewer.html) and [Langfuse timeline](https://langfuse.com/changelog/2024-06-12-timeline-view) | how experts read agent runs: message transcript beside scoring and metadata; a time-axis bar view with click-for-detail; tree and timeline toggle | transcript beside verdict; bar-per-step view for the assistant's actions | recolor to the study's semantics, not observability defaults | generic ops-dashboard look (the stock pattern the brief rejects) | verified docs, design rationale not documented |
| [AgentDojo](https://arxiv.org/html/2406.13352v3) metrics | the field's standard axes: benign utility, utility under attack, targeted attack success | use the same two axes so practitioners recognize the chart | label our arms on them | claiming comparability with its scores (different tasks and models) | verified metrics, leaderboard visuals unverified |
| [Gandalf](https://www.theregister.com/2023/09/17/gandalf_prompt_injection_game/) and Agent Breaker | people remember the attacker's seat; levels of stronger defenses | the attacker-first hook | recorded outcomes, not a live model | gamification gimmicks, a live backend | verified description |

Technical findings that change the plan:
- **Shared-element continuity natively.** Same-document view transitions are in Chrome since 111; Chrome's 2025 recap lists Firefox 144 and Safari 18.4 for `view-transition-name: match-element` ([Chrome for Developers](https://developer.chrome.com/blog/view-transitions-in-2025)). The versions for Firefox and Safari are **unverified**; ship it as progressive enhancement with an instant, still fallback.
- **Scroll-linked motion without a library.** CSS scroll-driven animations run off the main thread; Chrome 115, Safari 26 and, per one news report, Firefox 159 ([InfoQ](https://infoq.com/news/2026/12/firefox-159-scroll-animations), single source). Use only for a progress indicator; the brief rejects scroll hijack, and reduced motion must be honored.
- **In-browser live model:** feasible with WebLLM but downloads of 0.7 to 4 GB and conflicting browser-support reports; out of scope for the base page.

## 3. Realism check

- **The attacker-first arena is limited by the data.** Recorded cases cover three goal categories crossed with eight wordings only in part (held-out cases rotate three wordings; filter-aware wordings exist for the 12-case subset and the fresh set). A free-text "type your attack" box cannot be honest, because no model runs live. The arena lets the visitor choose from recorded wordings and shows the recorded outcome per defense.
- **Cleaner than real.** The sandbox is tidy; the page must say so beside the demo, not in a footnote.
- **Data size.** The recorded traces compile to a few megabytes at most; a static page on GitHub Pages is enough.
- **Private data.** Traces contain only invented text. Before publishing, scan the compiled data for keys and local paths.
- **Mobile.** Recruiters open links on phones; every view needs a single-column version, and the replay must work with touch scrubbing.

## 4. Three directions

**A. Case file.** A calm, document-like long page: typographic, editorial rows, one pinned replay strip. Strong still frame, easy to skim. Risk: reads like a report; the passive viewer gets little motion.

**B. Replay stage (recommended).** One persistent stage showing the pipeline for one case, with a video-like control bar: Play, scrub, step, speed. The story is a short chapter list beside it (the problem, the attack, three defenses, the guard lever, what I would not trust). Press Play and it narrates itself in about a minute and a half with captions; pause at any moment and the same stage becomes explorable (hover a sentence to see which defense removed it, click an action to see the checker's reasoning). A "Choose the attack" chapter lets the visitor swap the recorded wording and watch all defenses. One signature control: a guard-size selector on the trade-off chart that moves the redaction result, with the underlying runs on hand. Passive viewers get a finished film they control; active viewers get the same objects, not a different page.

**C. Arena.** Attacker-first and game-like: pick a goal and a disguise, defenses race. Strongest hook, most bespoke, and most exposed to the limits above (sparse matrix, a gimmick risk).

**Recommendation: B**, borrowing C's attacker choice as one chapter. B satisfies both audiences in one structure, keeps one stage so motion has spatial logic, and needs no new data.

## 5. Look and feel (from the brief, adapted)

Neutral canvas, one restrained accent, plus semantic colors with fixed meaning: attack text in the danger tone, removed text struck through, blocked actions in a neutral warning, safe in a muted success. A confident but quiet type scale (Inter or Geist family, to be tested with the numerals), numeric columns aligned, no equal icon tiles, no glow or gradient. Layout mixes forms by content: an editorial reading column for the story, an aligned table for results, a bar-per-step timeline for the assistant's actions, one scatter plot for the trade-off. Motion is causal: a deleted sentence is struck and collapses, a blocked action stops with a visible reason, the selected case shares one element between chapters. Reduced motion shows the final frame of each step.

## 6. Acceptance criteria for the built page

1. With animation paused, every chapter still reads clearly and shows a focal point.
2. A visitor who clicks nothing understands the finding from the film and captions in about 90 seconds.
3. A visitor can pause anywhere and inspect the exact note, defense output, action and verdict of that case.
4. Every number and trace comes from the saved runs; the page states it is a replay, not a live model.
5. A clear limits panel is reachable from the first screen.
6. Keyboard use, visible focus, reduced motion, contrast and a phone layout work.
7. The page loads quickly with no framework dependency that the interaction does not need.

## 7. Open questions for the owner

- Look at two or three rendered artboards of direction B (hero and stage; trade-off chart) before any code.
- Whether to let a helper read the key reference pages in full (extra verification; needs permission under the working rules).

## 8. Findings from the independent research agent (2026-12-26)

Source: a report from the owner's own research agent, run on `docs/research-agent-prompt.md`. Limits stated by that agent: pages were read from retrieved content, the live browser timed out, mobile behavior of the references was not verified, and no reliable viewing-time statistics for engineering portfolios exist. Treat its confidence labels as its own.

**What it confirmed.** One persistent stage serving both watchers and explorers (Transformer Explainer, Gapminder, bbycroft); chapters short and the headline result stated first (Anthropic, The Pudding); matched-case comparison across conditions (Braintrust, AgentDojo); limits placed next to the findings they qualify (AgentDojo says its results are not a leaderboard); semantic HTML first, animation as enhancement.

**What it changed.**
1. **Cohort integrity.** The trade-off chart mixed the held-out cases (small guard) with the fresh cases (capable guard). The agent warned against animating one defense across incomparable cohorts. The fresh cohort has the same arm (C+R) under both guards on the same 24 attacked and 48 clean cases, so the chart now uses only that cohort. Rewrite (G) exists only with the capable guard and is labeled so. The 144-note offline guard check is a filtering result, not an end-to-end result, and is never plotted with the others.
2. **Denominators everywhere.** Every count shows its denominator; "0 of 24" is stated as "not proof of immunity".
3. **Attempted versus executed.** The action log must show a proposed action, a blocked action and an executed action as three distinct states. Needed for the rules defense (R) and the combined arm.
4. **Deletion display.** Inline strikethrough with readable text and a text label for C; a before and after view for G; no opaque redaction bars; color is never the only cue (WCAG use of color).
5. **Playback behavior.** Default replay 45 to 75 seconds (a proposal to test, not an established optimum); pause permanently when inspection starts; autoplay only inside the stage, never rotating headline claims (NN/g auto-forwarding failure); a visible "skip to results".
6. **Technique tiers.** Replay state is a cursor over recorded events, and animation only visualizes a state change. View Transitions and scroll-driven animation are optional enhancements; Safari and Firefox versions are from Can I Use via the agent and not independently checked. Unique transition names per case (a Firefox duplicate-name bug), and finish or interrupt motion before changing views (a WebKit stale-snapshot bug, reported fixed).
7. **Performance budget (proposal).** Initial page under about 400 KB transferred, featured replay data under 100 KB, further trace chunks lazy loaded, full archive left to the repository. The real size of the compiled traces has not been measured.
8. **Evidence for hiring.** Reliable evidence says easily verified technical evidence helps (Marlow and Dabbish 2013 and later work); nothing reliable gives viewing time. So the page leads with problem, what was built, what was found, and a way to see the evidence.

**What it did not settle.** Mobile behavior of the references, the live Gandalf and Agent Breaker interactions, an optimal replay length, and whether the replay beats a static case study. The agent recommends testing the final design with a few people unfamiliar with the project.

**Decisions kept despite the report.** The chart keeps attacks on the horizontal axis and normal tasks on the vertical axis, so the best corner is top left. The agent suggests AgentDojo's orientation (tasks on x, attacks on y) for technical readers; this is a style choice to confirm with the owner.
