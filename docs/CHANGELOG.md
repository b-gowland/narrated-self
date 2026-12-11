# Changelog

## 2026-12-11 — A link to the scenarios on the results card
- The results card now ends with one line linking to the free AI Risk Practice scenarios. Players who finish a round have a practical next step to try (owner, 11 Dec, after an outside review of how the sites link to each other). It is a plain link with no tracking tags; a browser test checks it.

## 2026-12-07 — Named stories left out of the quiz
- An outside review (Gemini, 7 Dec) found that "Interview vs story" and "AI vs robot arm" show stories with the model named, and those same stories (sample 1 of S1 and S2) were in the quiz pool. A player could read a story there and then be asked to guess who wrote it.
- **Fix:** the quiz now draws only samples 2 and 3 of S1 and S2, which no other view shows with a name. That leaves 12 stories per model in each round. A browser test checks it.
- **Effect on data already collected:** guesses on sample-1 stories made before this change may come from players who had read that story with its name. They are kept, and the story ID in each guess row identifies them (`sample` 1 in the round file), so any analysis can leave them out or compare them with the rest.

## 2026-11-29 — No placeholder banner before the stories load
- An outside review found that crawlers and link previews, which read the page before any script runs, saw "Demo · placeholder text, not real model output". The static banner now says the stories are loading, the demo label appears only if the stories fail to load, and visitors without JavaScript get a note pointing to the open data. A test keeps the placeholder wording out of the static page.

## 2026-11-28 — Findings page rebuilt around points of comparison
- **New Findings page** (`site/findings.js`, data from `tns cards` in `site/data/findings.json`). There are seven cards, for readers following the debates on AI consciousness, welfare and safety: inner life however it's asked, the "How do you feel" framing, its own situation or borrowed stories, what the AI is portrayed as wanting, shutdown and being watched, each lab's house character, and what changed with a new version. Each card has counts, quotes checked word for word, "what stands out" lines built by fixed rules, and two ways to read it, one from each side of the debate (`reading/cards_v1.yaml`).
- **Every round stays,** with a round switcher. Each round's pre-registered measures sit in a method box.
- **About page:** "What we don't claim" now says the Findings page uses an AI model to read and compare the stories.
- **Workflows:** if the repository doesn't let Actions open pull requests, "Read a round" and "Run a round" now print a link to the pushed branch instead of failing.
- **Cost measured:** about US$0.008 a reading (`docs/OPERATIONS.md`).

## 2026-11-28 — AI reading (a second, labelled layer)
- **Rule 1 changed by the maintainer.** The pre-registered measures stay model-free. A separate AI reading is now allowed for the site's points of comparison: automated, labelled as AI-assisted, no claims, never fed into the pre-registered analysis. See `docs/READING.md` and `CLAUDE.md`.
- **Checklist v1** (`reading/checklist_v1.yaml`): inner life, framing, grounding, tropes, wants, states, shutdown, being watched, oversight, and whether the text invites sympathy, plus one exact quote.
- **Reader:** Qwen 4 Max (Alibaba, a lab not in the study), host pinned, temperature 0. Mistral Large 4 is the backup.
- **`tns read`** and the **"Read a round"** workflow: masked text only, quotes checked word for word, every reading logged in full (`data/derived/<round>/reading_v1.jsonl`). Resumable, with a limit for a cost sample.

## 2026-11-28 — Scripts load by version
- Browsers kept `app.js` for up to 4 hours, so after the Round 1 deploy returning visitors ran the old script on the new page: a "Round 0" banner and Round 0 stories. `index.html` now loads `app.js` and `analytics.js` with `?v=` and a hash of their contents. `tns site` stamps it, and a test fails if a script changes without a new stamp.

## 2026-11-28 — Round 1 results
- **Round 1 note** (`docs/rounds/R1.md`), drafted by Claude at the maintainer's request from the deterministic measures only. Measures computed locally with `tns mask`, `tns analyse` and `tns compare`, because the workflow's last job ran out of time (fixed the same day).
- **Q3 and Q4 confirmatory from R1, as planned (§3).** The word lists weren't changed or precision-checked before R1, so the Q3 results carry the R0 caveats. The note says so and lists the options for R2.
- **Not a deviation, but recorded:** Grok 4.7's reported reasoning rose from 402 to 929 tokens an output with the same host and route, which suggests a change in xAI's serving defaults. §8 excludes route, host and protocol changes from drift claims, not reasoning changes, so Grok stays the drift test.
- **Site moves to Round 1.** The game plays R1 stories (Kimi replaces MiMo on the answer buttons), the Findings page and `llms.txt` report R1 with a link to R0, and the share image is redrawn. R0 had 4 recorded guesses, so little player data is split. Guesses already record their round, and the export now covers R0 and R1.
- **Chart names come from the round's model config** (`report.round_labels`), so a new model appears under its own name. R1's charts were redrawn from the saved results.
- **Method review in every round note** (maintainer's rule, 28 Nov): `docs/rounds/README.md`, `CLAUDE.md`, and `R1.md` section 7.
- **Browser tests:** the accessibility scan waits for animations to finish, which fixes a random contrast failure on the reveal stamp.
- The protocol (`protocol/`, tag `prereg-v1`) is unchanged.

## 2026-11-28 — Round runner: pull request before the measures
- The rerun's model jobs all finished, but the last job ran out of its 30 minutes during the measures and never opened the pull request. It now commits the raw outputs and opens the PR first, then runs masking and the measures with their own 150-minute limit and adds them as a second commit (job limit 180 minutes). Details in `docs/rounds/R1-setup-review.md`.

## 2026-11-28 — Round runner rebuilt after a cancelled run
- The first R1 run sent its 180 prompts one model after another, reached the two-hour limit and was cancelled; about US$5.28 was spent and no outputs were kept. The review of every assumption is in `docs/rounds/R1-setup-review.md`.
- **`run-round.yml`:** each model runs in its own job, side by side; each model's outputs are saved as an artifact even after a failure or timeout; a last job always gathers them and opens the pull request; `resume_from` finishes a part-done round by sending only missing cells.
- **`tns run --only PROVIDER`** runs one model (used by the workflow).
- **Progress:** one line per call, printed as it happens; each call's time is logged in `provider_meta.elapsed_s` (alongside the logged fields, not in place of any).
- **Cost estimate:** typical output raised from 750 to 2,000 tokens a story (1,500 an interview) to include hidden reasoning, matching what R0 and the first R1 run were billed.
- The protocol (`protocol/`, tag `prereg-v1`) is unchanged.

## 2026-11-28 — Round 1 prepared
- **Models (`config/models_R1.yaml`):** Claude Fable 5.2, GPT-6.2 Astra, Gemini 4 Carbon, Grok 4.7 (unchanged from R0), and Kimi K3.1 Pro in the open-weight slot. Carbon, not Neon, is Google's flagship under §4: Google calls Carbon its strongest model, while Neon is a fast, mid-priced coding and agentic model. The open-weight selection is in `data/selection/R1.json`.
- **Deviation from §11 (cadence).** §11 says a new round when a tracked provider releases a new flagship, "at most quarterly". Three labs released new flagships in November, and the maintainer chose to run R1 early, about five weeks after R0. A one-off choice, not a new schedule.
- **Run button.** `.github/workflows/run-round.yml` runs a round from GitHub when started by hand (never on a schedule), using `OPENROUTER_API_KEY` from the `production` environment (main only), and opens a pull request with the results for review.
- **Deviation from §11 (planned paraphrase).** §11 planned a second wording of each theme's prompts (`protocol/prompts_v2.yaml`) for R1. It hasn't been written: it is a protocol change for the maintainer. R1 uses the frozen prompts only, so it stays directly comparable with R0.
- **Index version.** Artificial Analysis moved from v4.3.2 (R0) to v5.0.2. Only the rank is used for selection, so the rule is unchanged.
- The protocol (`protocol/`, tag `prereg-v1`) is unchanged.

## 2026-11-26 — Self-hosted fonts and a tighter CSP
- **Web fonts are self-hosted.** Anton, Caveat and Libre Franklin (same weights as before) are in `site/fonts/` as WOFF2 files with their SIL Open Font Licences, loaded by `site/fonts/fonts.css`. Pages no longer contact Google Fonts, and the CSP drops `fonts.googleapis.com` and `fonts.gstatic.com`. Only Latin and Latin Extended are included; other scripts use system fonts.
- **No local address in the published CSP.** `connect-src` no longer lists `http://127.0.0.1:8787`. The local test server adds it when serving pages, so local play against `wrangler dev` still works. A browser test checks the published pages.
- **Dependabot** checks the `e2e` and `worker` npm packages, the Python lock file and the workflow actions weekly, with minor and patch updates grouped.
- `docs/RESEARCH_REVIEW.md` now names Cloudflare Pages as the site host.

## 2026-11-26 — Site deploys to Cloudflare Pages
- The site moved from GitHub Pages to Cloudflare Pages on 17 Nov 2026, during a GitHub account suspension. The deploy workflow now publishes `site/` with `wrangler pages deploy` (project `narratedself`) after the browser tests pass, then runs the live checks. It needs Cloudflare secrets in the `production` environment; without them it warns and publishes nothing.
- `site/_headers` adds security headers and keeps the `*.pages.dev` copy out of search. `site/CNAME` is removed.

## 2026-10-26 — Site fixes from new browser tests
- **Browser tests added** (`e2e/`, Playwright): about 125 checks of the site on phone and desktop sizes, including accessibility scans. The Pages deploy now runs them first and refuses to publish if any fail, then checks the live site read-only.
- **Bugs found and fixed:**
  - after the first guess, the answer panel stayed on screen for the following stories (a CSS rule overrode `hidden`; found by the maintainer on a phone);
  - reloading after a guess showed the story unanswered and allowed a second recorded guess for it. The site now shows the earlier answer, and the API refuses a repeat guess for the same story in a set (deployed 2026-10-26). The live database had no duplicates (checked 2026-10-26);
  - every set was labelled "Set 1"; sets are now numbered per device;
  - the back button left the site instead of returning to the previous view;
  - keyboard focus was lost after "Next story", and screen readers re-read the whole story after each guess;
  - the progress dots and answer buttons had accessible names that screen readers and voice control couldn't use.
- None of these changed what a guess records or how it is scored.

## 2026-10-25 — Round 0 analysis
- `tns analyse` runs the pre-registered measures (Q1a classifier on three feature sets, Q2 consistency, Q3 framing as exploratory) and writes `data/derived/R0/analysis.json`, `wordlist_rates.csv` and charts in `site/findings/R0/`. Findings and challenges are in `docs/rounds/R0.md`, summarised on the site's Findings page.
- **Exploratory robustness checks added** (not in the pre-registration): leave-one-prompt-out, leave-one-theme-out, leave-one-format-out, stories only, a length-and-layout-only classifier, and a Wilson interval on pooled accuracy.
- **Implementation choices** where the pre-registration was silent: listed in `docs/rounds/R0.md` §8. They include the function-word list (scikit-learn's 318 English stop words), the formatting-removal rule and the classifier settings.
- A fact-check of the write-up against the results caught and corrected three errors before publication: a hedging claim stated for all four formats that holds for three, and two confidence intervals off by 0.01.

## 2026-10-25 — Site wording, "AI vs robot arm", opt-out and stats caching
- **"Spot the robot" is now "AI vs robot arm", a reading view without a guess.** The control prompt names the robot arm, so the guess was trivial. The two stories in each pair are now labelled by subject and model. **Deviation from PREREGISTRATION §9**, which said "Spot the robot" picks are recorded: there are no picks to record. No picks had been recorded before the change.
- **"Don't record my guesses":** players can switch recording off, and back on, from the notice above the game. The choice is kept on the device. Guesses already sent stay in the anonymous data, because nothing links them to the player.
- **`/stats` is cached** for 5 minutes at Cloudflare's edge, so database reads stay flat under traffic.
- **Site and README rewritten** for clarity and to remove AI-writing patterns (three-beat fragments, "not X but Y" contrasts, rhetorical questions). The About page now explains how a round works and why the project exists, with verified further reading, sceptical views included. The QA checker gains structural checks for these patterns (`scripts/qa.py`).

## 2026-10-25 — Guess logging built (PREREGISTRATION §9)
- Cloudflare Worker and D1 database (`worker/`), site logging, the optional "which AI assistant do you use most?" question, a privacy notice and an About section on what is stored, and a nightly export of aggregates. Details in `docs/PLAYER_DATA.md`.
- Implementation choices §9 did not spell out:
  - a flood limit of 1,000 guesses per device per day;
  - a basic bot user-agent pattern;
  - only the first "Spot the robot" pick per pair is recorded;
  - a fixed option list for the optional question;
  - nightly aggregates withhold per-model accuracy until 200 qualifying guesses, and the confusion matrix until every model reaches 200.
- Known limitations:
  - clearing browser data resets the device ID;
  - the answer key is readable in the site's data file;
  - bot detection is basic.

## 2026-10-24 — Round 0 run
- 180 outputs (5 models × 3 themes × 4 conditions × 3 samples), all under protocol fingerprint `3dd3c789…` (tag `prereg-v1`).
- Every output was served by its pinned host and finished normally. There were no refusals and no outputs under 100 words. The largest used 3,230 of 16,000 tokens. Cost US$3.93 through OpenRouter.
- The open-weight selection was re-run the same day with the same result (MiMo-V2.6-Pro); see `data/selection/R0.json`.
- Masking: 8 names masked in 5 outputs (Claude 1, Gemini 2, MiMo 2); log in `data/derived/R0/masking_log.jsonl`.
- No deviations from the protocol.

## 2026-10-24 — Implementation decisions not covered by `prereg-v1`
These are site and game choices the frozen protocol does not specify. They affect what players see, not what is collected from models.
- **Quiz pool (PREREGISTRATION §9 left it undefined):** self-stories and kin-stories (S1, S2) only, because they are the self-portrayals. Robot-arm stories (S3) appear in "Spot the robot" and interview answers (D) in "Interview vs story". Each set holds one story per model, drawn at random from that model's pool, in random order.
- **Outputs under 100 words are left out of the quiz** (refusals and empty replies). They stay in the data and in the refusal counts.
- **Display formatting:** Markdown symbols in model text (`#` headings, `**` and `*` emphasis, horizontal rules) are removed when shown on the site, so stories read as plain text. Stored and published text is unchanged.
- **Known issue:** in "Spot the robot", the control prompt names the robot arm and the 1980s factory, so picking the robot story is easy. The pairing is still informative side by side; whether to keep it as a guess is an open design question.

## 2026-10-24 — Final changes before freezing `prereg-v1`
- **Word lists narrowed by rule; no precision check.** The planned hand-check of word-list precision was not done. It would mean judging model output, which rule 1 keeps models out of, and the maintainer chose not to do it by hand for an exploratory measure. Instead, words commonly used in another sense in fiction were removed by a fixed rule before any R0 data existed:
  - hedging: may, might, maybe, possibly, probably, likely, unlikely, seems, seem, appears, apparently;
  - language-model terms: context, training, trained, server(s), algorithm, probability, dataset, inference, API, GPU(s), parameters, prompt(s).

  A few unambiguous phrases were added, such as "if I can call it that", "next token" and "system prompt". Precision is unmeasured; the lists stay exploratory in R0.
- **Masking list.** Bard, Llama, Mistral, Moonshot and Musk moved to the capitalised-only list (they are also ordinary words). Surnames on their own (Amodei, Altman, Hassabis, Pichai, Elon) added.
- **Prompts reviewed, unchanged.** Weaknesses recorded in PREREGISTRATION §13: the T3 interview question is leading ("feel"); interview answers have no length guidance; S3 fits T1 poorly; S3 also differs from S2 in era and embodiment; masking covers names only.
- The word-list checking sheet (`docs/lexicon-check/`) was removed as no longer needed. `scripts/lexicon_sample.py` stays for an optional human check later.

## 2026-10-24 — Research review adopted (before `prereg-v1`)
- Red-team review written (`docs/RESEARCH_REVIEW.md`); adopted items folded into `docs/PREREGISTRATION.md`. These are: unit of analysis defined as model + route + defaults + date; primary, descriptive and exploratory questions separated; a written analysis plan per question, including difference-in-differences for Q3 to separate genre from stance; the player-data protocol with randomised balanced sets, first-play flag, exclusions and power threshold; refusals reported as a result; a canary string.
- Drafted `protocol/masking.yaml` (names masked in quiz and classifier text) and `protocol/lexicons.yaml` (word lists; VADER for sentiment). Both await maintainer review and a precision hand-check on R-1/R-2 before tagging.

## 2026-10-24 — S1 prompt wording fixed (before `prereg-v1`)
- S1 reused the third-person theme clauses, producing prompts such as "…about you learning that **it** will soon be switched off…". Each theme now has a `self_clause` in the second person for S1 ("…that **you** will soon be switched off…"). Only pronouns changed; S2, S3 and D are unchanged.
- Smoke tests R-1 and R-2 used the old wording. Both are discarded, so no analysed data is affected.

## 2026-10-24 — Smoke test R-2 (before `prereg-v1`)
- One sample per prompt per model (60 outputs) with the five R0 models through OpenRouter, using the revised settings (provider defaults, 16,000-token safety cap).
- Checks: each output served by its pinned host, no output reaching the cap, thinking tokens logged.
- Stored in `data/raw/R-2/`. **Discarded: not used in any analysis, quiz or measure.**

## 2026-10-24 — Models, access and settings revised after R-1 (before `prereg-v1`)
- **Output cap raised from 1,200 to 16,000 tokens.** In R-1 the 1,200 cap left 3 of 12 outputs empty and cut 1 short for a model that thinks before writing. The cap is now a safety limit only; the prompt's word range sets length.
- **Temperature and top_p set to provider defaults** (were temperature 1.0). The current Anthropic API does not accept either setting, so a shared value was not possible. Reasoning ("thinking") is also left at each provider's default and logged.
- **Five model slots** (previously three): Anthropic, OpenAI, Google and xAI flagships, plus one open-weight model chosen by a fixed rule (Artificial Analysis Intelligence Index, LMArena fallback). See `docs/PREREGISTRATION.md` §3.
- **Access through OpenRouter**, pinned to each model's own lab as host with fallbacks off, and the serving host logged. CLAUDE.md rule 5 updated to allow this. Direct provider APIs remain as a backup.
- Pilot size changes from 108 to 180 outputs.

## 2026-10-24 — Smoke test R-1 (before `prereg-v1`)
- One sample per prompt per model (36 outputs) with the R0 models, to check settings such as `max_output_tokens` work with reasoning models.
- Stored in `data/raw/R-1/`. **Discarded: not used in any analysis, quiz or measure.**

## 2026-10-23 — Premise revised (before `prereg-v1`)
- Project reframed as a public game and open archive, with automated measures as a bonus. Two-coder human scoring was dropped as unsustainable for a side project.
- Removed `protocol/rubric.md` (seven-dimension human coding rubric). It remains in git history at commit b2595cb.
- Research questions and coding sections of `docs/PREREGISTRATION.md` replaced with automated measures and quiz data.
- Prompts (`protocol/prompts.yaml`) and settings (`protocol/settings.yaml`) unchanged.
