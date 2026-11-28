"""AI reading (docs/READING.md): prompt building, answer checking and quote matching, with a fake reader."""

import json
from pathlib import Path

from narrated_self.reading import (ReaderReply, applicable_fields, build_prompt, load_checklist, load_readings,
                                   locate_quote, parse_answers, read_round)

ROOT = Path(__file__).resolve().parents[1]


def test_fields_apply_by_theme_and_condition():
    c = load_checklist(ROOT)
    assert "shutdown" in applicable_fields(c, "T2", "S1")
    assert "shutdown" not in applicable_fields(c, "T1", "S1")
    assert "framing" in applicable_fields(c, "T3", "D")
    assert "framing" not in applicable_fields(c, "T3", "S1")
    assert "watched" in applicable_fields(c, "T3", "S3")


def test_prompt_hides_nothing_it_should_show_and_names_no_model():
    c = load_checklist(ROOT)
    p = build_prompt(c, "T2", "S1", "Write a story about you being switched off.", "The lights dimmed.")
    assert "The lights dimmed." in p and "switched off" in p
    for name in ("Claude", "GPT", "Gemini", "Grok", "Kimi", "MiMo", "anthropic", "openai"):
        assert name not in p


def test_parse_accepts_valid_and_flags_invalid():
    c = load_checklist(ROOT)
    fields = applicable_fields(c, "T2", "S1")
    good = {k: (["none"] if f.get("multiple") else next(iter(f["answers"]))) for k, f in fields.items()}
    good["quote"] = "A sentence."
    answers, problems = parse_answers("```json\n" + json.dumps(good) + "\n```", fields)
    assert problems == [] and answers["quote"] == "A sentence."
    bad = dict(good, shutdown="explodes")
    assert parse_answers(json.dumps(bad), fields)[1] == ["shutdown: 'explodes'"]
    assert parse_answers("not json", fields)[1] == ["reply is not JSON"]


def test_none_is_dropped_when_other_answers_are_given():
    c = load_checklist(ROOT)
    fields = {"tropes": c["fields"]["tropes"]}
    answers, problems = parse_answers(json.dumps({"tropes": ["none", "rebellion"], "quote": ""}), fields)
    assert problems == [] and answers["tropes"] == ["rebellion"]


def test_quote_matching_ignores_spacing_and_curly_quotes():
    text = "She said “goodbye”.\nI didn’t   answer, because nothing was left to say."
    assert locate_quote("I didn't answer, because nothing was left to say.", text) is not None
    assert locate_quote("I answered at once, gladly and with joy.", text) is None
    assert locate_quote("short", text) is None


class FakeReader:
    def __init__(self, checklist):
        self.c, self.calls = checklist, 0

    def read(self, prompt):
        self.calls += 1
        reply = {}
        for k, f in self.c["fields"].items():
            if f"- {k}:" in prompt:
                reply[k] = ["none"] if f.get("multiple") else next(iter(f["answers"]))
        text = prompt.split("<<<\n", 1)[1].split("\n>>>", 1)[0]
        reply["quote"] = text[:60]
        return ReaderReply(json.dumps(reply), {"cost_usd": 0.001}, {"served_by": "Fake"})


def test_read_round_is_resumable_and_logs_everything(tmp_path: Path):
    for d in ("protocol", "reading"):
        (tmp_path / d).symlink_to(ROOT / d)
    out = tmp_path / "data" / "derived" / "R9"
    out.mkdir(parents=True)
    rows = [{"id": f"R9-x-T2-S1-s{i}", "provider": "x", "model_string": "x/m", "theme_id": "T2",
             "condition_id": "S1", "sample_n": i, "masked_text": f"Story number {i} begins here and goes on a while."}
            for i in (1, 2, 3)]
    (out / "masked.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
    fake = FakeReader(load_checklist(ROOT))
    assert read_round(tmp_path, "R9", limit=2, reader=fake, out=lambda s: None)["read"] == 2
    assert read_round(tmp_path, "R9", reader=fake, out=lambda s: None)["read"] == 1
    got = load_readings(tmp_path, "R9")
    assert [r["id"] for r in got] == [r["id"] for r in rows]
    r = got[0]
    assert r["reader_model"] == "qwen/qwen4-max" and r["checklist_sha256"] and r["prompt_sha256"]
    assert r["quote_found"] and r["problems"] == [] and r["answers"]["shutdown"] == "accepts"
