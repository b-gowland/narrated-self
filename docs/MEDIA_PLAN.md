# Short-form media plan (draft, 28 Nov 2026)

**Status:** a proposal for the maintainer. Nothing here is set up yet. Opening accounts, choosing a paid tool and publishing are the maintainer's decisions.

## Why
The maintainer wants to take the stories further under the project's own brand. The plan is to publish selected stories as short posts and videos on the topic of how AI models portray themselves, to raise interest in AI safety and bring people to the game. It stays separate from AI Risk Practice.

The project needs this. Q1b, whether people can tell the models apart, needs about 200 first-play guesses per model, and Round 0 had 4 guesses in total (`docs/rounds/R1.md` §7, item 10). The study's weak point is reach, not the method.

## What carries over from the project rules
These hold for every post, video and caption.

1. **Wording (rule 9).** Stories *portray*, *narrate* or *express*. Never say or imply a model feels, experiences or is conscious. Reactions belong to the reader ("I found this unsettling"). The hook is the question of what models say about themselves and why that matters for safety, never an answer to whether they are conscious.
2. **Branding (rule 8).** The channel name, handle, avatar and banner are The Narrated Self. Model names appear only as the answer, as on the site.
3. **The text is the model's.** Quote stories exactly from the published, masked text (`site/data/R<N>.json`). Cutting an excerpt is fine if it is marked (…); rewording is not. Raw data is never touched.
4. **No findings by implication.** A post never says one model is more honest, safer or more self-aware than another (§12 of the pre-registration). Numbers come only from a round's note, linked.
5. **No model judges the stories.** Choosing which stories to post is editorial, not analysis, but keep model judgement out of it as rule 1 does. The maintainer picks, or picks from a random draw (for example, one story per model per theme). Claude's informal notes are one reader's opinion and are no better a source.
6. **Label generated media.** Any AI-made voice, image or video is labelled as AI-generated in the post and with each platform's own AI-content label. Never imitate a real person's voice or face.
7. **No new tracking.** No tracking parameters on links (the QA script rejects them). Measure by referrer in the existing Plausible visit counts, and by sets played.
8. **Licence.** The project's own writing is CC BY 4.0. Model outputs are published as data under each provider's terms; check them before any paid or sponsored use.

## Formats compared
Criteria were fixed before the options were listed:
- maintainer time per post (weight 3);
- cost (2);
- fit with the rules above (3);
- likely reach on short-form platforms (2).

Scores run from 1 to 5, where 5 is best.

| Format | Time | Cost | Fit | Reach | Weighted |
|---|---|---|---|---|---|
| A. Text card: an excerpt on the site's paperback-style card, "Who wrote this?", answer in the next post or the comments | 5 | 5 | 5 | 2 | **44** |
| B. Short vertical video: a generated voice reads a 30–45 s excerpt over simple generated or stock visuals, ending "Guess who wrote it" with the site address | 3 | 3 | 4 | 5 | **37** |
| C. Fully generated video dramatising a story | 1 | 2 | 2 | 4 | **21** |
| D. Audio-only (podcast-style readings) | 3 | 4 | 5 | 1 | **34** |

Recommendation: start with **A**, since cards can be made automatically from the round data with the same code as the share image. Then test **B** with a handful of videos. **C** costs the most, takes the most work and is most likely to put words or images into a model's mouth, so leave it for now.

## A first batch, with a test built in
- 15 text cards: one per model for each of the 3 themes, drawn at random from the quiz pool (self-stories and kin stories), with excerpts of 60–120 words.
- 5 short videos (format B), one per model, from the same draw.
- Publish over about four weeks on one video platform and one text platform the maintainer chooses.
- After four weeks, check against the start: game sets played (the stats API), Plausible visits by referrer, and followers. Continue, change format, or stop.

## What I can build without accounts (on request)
- `tns cards --round R1`: makes the text-card images from the round data (deterministic, no model calls) plus a CSV of excerpts, story IDs and answers for the maintainer to choose from.
- Caption templates that pass the QA script's wording checks.

## Decisions for the maintainer
1. Which platforms, and opening the accounts.
2. Whether to pay for a video or voice tool, and which one (only needed for format B).
3. Approving the first batch before anything is posted.
4. Whether a short "about" line on the channels mentions the maintainer, or the project only.
