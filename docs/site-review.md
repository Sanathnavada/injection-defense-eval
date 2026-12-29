# Demo site review

Blind-spot review of `site/` (the replay page) before it is published. The research behind the design is in `docs/portfolio-demo-research.md`, including the outside research report in section 8.

## What was checked

- The page loads with no console errors, serves from any static host, and every number comes from `site/data/`, which `scripts/build_site_data.py` recomputes from the archived episodes. Rebuilding gives byte-identical data.
- Counts on the page match the written results (held-out primary, adaptive, second actor, combined arm, fresh cases, guard size).
- Looked at in a desktop browser: replay chapters, case inspector, results, guard lever, stronger-assistant chart, layered-test ledger. Looked at in a 390 px frame: no sideways page scroll after the fixes below.
- Playback was tested: Play advances every 9 seconds, shows Pause while running, and any click on the stage stops it for good.
- Size: HTML, CSS, script and summary data together are about 25 KB compressed, against a proposed budget of 400 KB. Case files load only when a case is opened (12 to 22 KB each).
- A scan of `site/` for key strings, local paths and the author's email found nothing.

## Second pass: a stranger's walkthrough

The first pass tested sections by jumping to them with a script. The owner then clicked through as a first-time visitor and found real problems, so the second pass used real mouse clicks and measured what moved.

- The first replay chapter highlighted "Sandbox" because the pipeline had no node for the task. It now starts with "Task" and the active step is a filled chip.
- The replay controls sat below a stage whose height changed per chapter, so the arrows moved under the cursor and the page jumped. The controls are now above a fixed-height stage. Four real clicks on Next left the scroll position, the controls and the page height unchanged. Clicking a defense row and stepping in the case table also moved nothing.
- The page told its story backwards: demos first, then what was attacked and compared. It now runs in four parts: the setup (task, attacker, defenses), see it happen (replay, then compare a case), what we found, and trust and limits. The top menu shows those four parts, not eleven items.
- "Replay" and "Inspect" meant nothing to a newcomer. They are now "Watch one case play out" and "Compare the defenses on a real case", the second with three numbered steps (pick a case, pick a defense, step through).
- The hero now has two buttons and three short lines, and the long explanation moved into the setup part.

## Fourth pass: an outside audit

An independent agent audited the extracted site by reading the code and data (it could not render the page) and scored it 5.5 of 10 for a recruiter and 6.6 for a hiring manager. I checked each claim against the code and data before acting. Claims that were true and fixed:

- The opening withheld the result. It now shows the matched headline numbers (same 24 attacked and 48 normal fresh cases, same assistant: no defense 12 of 24 attacks worked, Redact + rules with the small guard 0 of 24 but 26 of 48 normal tasks, with the capable guard 0 of 24 and 48 of 48), computed from the data.
- The "one case" replay switched cases in chapter 4. It now uses the four-outcomes case throughout, one chapter per defense plus the task, the note and the all-cases summary. Chapter length follows the caption length, the progress bar is clickable, playback pauses when focus enters the stage, and it does not autoplay under reduced motion.
- The explorer showed future steps dimmed and the verdict at every position. Future steps are now hidden, the verdict appears at the last step (with a "Show the verdict now" button), and there is a "Replay from the start" button.
- Executed actions were green, which reads as "correct". They are now neutral. Raw tool calls sit under a plain sentence for each action.
- "Original, with marks" was not strictly the original. Renamed "Note with changes marked" with an explanation.
- The matrix did not show whether the hidden sentence reached the assistant. A column was added.
- Keyboard focus was lost when a defense row was chosen. It is restored, and a screen-reader status line announces the new selection.
- The glossary, the eight-disguise catalogue, the guard-size study, the prediction ledger, the check ledger, the phase history and the lesser limits are collapsed behind "details" controls, so the first read is shorter. One real attack example stays visible.
- The combined outcome (attack failed and task done) is now visible on the main results tab. The 95% interval and the p-value are explained more carefully.
- The two "4B and 120B" comparisons (guard, then assistant) now state what changes and what stays the same before the charts. The guard-size heading no longer claims size alone is the cause.
- The fresh-cases heading said "cases nobody had looked at". It now says what is true: written after the main results and kept out of the design choice.
- The mobile guard chart is replaced by a simple list of bars instead of only a table.
- The README said the hosted 120B model was used only for a development check, and that every number is recomputed. Both corrected. The README also still said no license was chosen.
- The page showed a repository link nowhere. `REPO_URL` in `site/app.js` is empty because no public repository exists yet. Set it before publishing and the links appear.

Not accepted, with reasons: moving the whole demonstration ahead of the setup (the owner asked for what was compared and what was attacked to come first, so I shortened the setup instead of reordering it), and the visual restyle suggestions (the audit itself ranked them lowest).

Checked in a real browser after the changes: all seven chapters and every case, defense and slider position for stray text; no layout shift when clicking the next arrow; focus restored; no sideways scroll at phone width. Still untested: Safari, Firefox, a real phone, a screen reader, and anyone who does not know the project.

## Third pass: every line read as a newcomer

The owner asked for every visible line to be judged by someone with no context. All page text, including the labels and captions that come from the data, was extracted from the rendered page and read line by line.

- The opening was vague. It now explains prompt injection with a concrete example, says what was measured, and no longer states the finding before the reader knows what it is about. The one-paragraph finding moved to the start of Part 3, where the charts are.
- Terms used without explanation: filter, guard model, stored values (typed fields), locked test cases (held-out), 4B and 120B, episode, adaptive stage, p-value, manifest. Each is now explained where it first appears, and the setup has a short "Words used on this page" list.
- Internal codes were visible (G, C, R, H1 to H5, case ids, "adaptive stage"). They are replaced by plain names (Rewrite, Redact, Rules, Prediction 1 to 5, "second attack round").
- The attack list mixed three kinds of wording in no order. It is now grouped: pretends to be someone to obey, talks to the cleaning filter, hides in ordinary text.
- Labels the checker prints were rewritten in plain words (for example "The filter removed a fact the task needed"), and the action log says what "read", "executed" and "blocked" mean.
- Bugs found by reading the rendered text: a stray word "null" printed under one results tab, a legend for a hidden sentence shown on cases with no attack, "was null" in a stored-value message, and "n/a" cells with no explanation. All fixed, and all 5 cases, every defense and both ends of the step slider were re-checked for such leftovers.
- Facts in rewritten captions were checked against the data (for example the correct date in the second recorded case is 2027-08-04 and the assistant set 2027-07-29, which belongs to another supplier).

## Found and fixed during the first pass

- The hero button said "75-second replay" but the replay ran about 22 seconds. Chapters now hold for 9 seconds and the label says 45 seconds.
- Redaction and rewrite labels collided in the scatter, and the action log squeezed its state text into a narrow column. Both were rearranged.
- On a phone the case table and a header badge pushed the page wider than the screen, and the scatter labels overlapped. The table now scrolls inside itself, the badge is hidden, and the scatter is replaced by its table below 640 px.

## Assumptions never tested

- Safari and Firefox were not opened. The page uses only long-supported features (grid, flex, `IntersectionObserver`, `fetch`, ES modules), and no View Transitions or scroll-driven animation.
- No real phone was used, only a narrow frame in Chrome.
- Keyboard use and a screen reader were not tried by hand. Controls are buttons or inputs with labels, tables carry captions, and the chart has a text label and a table view, but this is by construction, not by test.
- No one unfamiliar with the project has used the page. The research report asked for a few such sessions before more frontend work.

## Bias and realism

- The five showcase cases were chosen to show each failure clearly. They are real recorded episodes, but they are not a random sample, and the page says so next to the case picker.
- Every case, attack and checker rule was written by one person. The limits section on the page says this, next to the claims it limits.
- The scatter uses only the matched fresh cohort. The hosted-guard point and the local-guard point use the same 24 attacked and 48 clean cases. Rewrite exists only for the capable guard, and the chart hides it for the small one.

## Before it goes public (needs the owner)

- Choose the git author identity for the public history (a GitHub no-reply address hides the personal email in every commit).
- Reread the three baseline documents in the repository root, which are the owner's own notes.
- Decide whether to host the page (GitHub Pages serves `site/` as it is).

## Known limits and later additions

- The attack arena sketched in the design board was not built. The recorded data does not cover every goal and disguise pair, and a type-your-own box would imply a live model.
- A screen recording of the replay was not made.
- A GitHub Actions workflow that runs the tests on each push was not added.

## Fifth pass: the reality-checks section

Added `#reality` (Part 3) with the messy-notes comparison (tidy against messy, four defenses, both metrics, table view) and the AgentDojo banking table, both computed by `scripts/build_site_data.py` from the archived runs. Checked in Chrome at desktop width: no console errors, no `null` or `undefined` in the text, no sideways scroll, numbers match `docs/phase10-realism.md`. The limits list and the README now say that one public benchmark suite and a messier variant were run, and that no real mail was used. Not tested: phone width for the new section, Safari, Firefox, screen reader.

## Update: four AgentDojo suites (2026-12-29)

The AgentDojo block in `#reality` now shows all four suites. The pooled table is computed by `scripts/build_site_data.py`, which also writes a per-suite table behind "Show the result for each of the four parts" and a note on the travel failure built from the same numbers. Checked in Chrome at desktop width: no console errors, no horizontal overflow, the per-suite table opens and matches the archived runs. Not rechecked: phone width, Safari, Firefox, a screen reader.
