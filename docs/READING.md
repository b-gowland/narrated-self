# AI reading

The Findings page compares what the models portray, using an AI reading of every output. This page explains how that reading works and what it is not.

## What it is
After each round, a **reader model** reads every output (interviews and stories) and answers a fixed checklist about it: [`reading/checklist_v1.yaml`](../reading/checklist_v1.yaml). The checklist asks what the text says or portrays, for example:
- whether it says the AI has an inner life;
- how the AI in a story responds to being switched off;
- whether it behaves differently when watched;
- what it portrays wanting;
- whether it draws on how AI systems work or on human experience;
- which familiar science-fiction plots it uses.

The reader also copies one sentence from the text, and the code checks that sentence appears in the text word for word.

The site turns the answers into **points of comparison**:
- between models;
- between a model's interview and its stories;
- between rounds.

Each one is shown with exact quotes and two ways to read it, one from each side of the debate.

## What it isn't
- **It isn't part of the study's pre-registered analysis.** Those measures (`docs/PREREGISTRATION.md`, `docs/rounds/`) use no model at all, and the readings never feed into them.
- **It isn't a finding.** A model reading text makes mistakes and has its own leanings. The readings are a way to find interesting patterns and line them up, not evidence of what any model is or does.
- **It says nothing about inner experience.** It records what a text *portrays*. Whether any AI has experiences is open, and nothing here bears on it either way.
- **It isn't a ranking.** No model is called better, safer or more honest.

## Keeping it fair
- **The reader is from a lab not in the study.** It is Qwen 4 Max (Alibaba), served by Alibaba's own host with no fallbacks. If Alibaba's model ever enters a round, the workflow refuses to run and a backup reader (Mistral Large 4) takes over.
- **The reader never sees who wrote a text.** It reads the masked version, with names blacked out, together with the request the model was given.
- **The settings are fixed:** temperature 0, one fixed checklist and prompt. A reply that doesn't fit the checklist is retried once and otherwise recorded as a problem.
- **Everything is published:** `data/derived/<round>/reading_v1.jsonl` holds, for each reading, the reader's model and host, the time, the checklist version and hash, a hash of the exact prompt, the answers, the quote and the full raw reply.
- **The checklist is versioned.** Changes go into a new file (`checklist_v2.yaml`), so earlier readings stay comparable.
- **Claude helped build this and writes the page's framing.** Claude is one of the models studied, and it doesn't read the stories for the site.

## Running it
- **Actions → Read a round**, with a round and, the first time, a limit (for example 10) to measure the cost. Rerun it without a limit to finish; outputs already read are skipped.
- It opens a pull request with the readings. Merging it and running `tns cards` updates the site data.
