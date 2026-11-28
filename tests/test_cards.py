"""Points of comparison (cards.py) built from synthetic readings of the real R0 and R1 outputs."""

import hashlib
import json
from pathlib import Path

from narrated_self.cards import build_findings
from narrated_self.reading import applicable_fields, load_checklist

ROOT = Path(__file__).resolve().parents[1]


def fake_answers(checklist, row):
    out = {}
    for name, f in applicable_fields(checklist, row["theme_id"], row["condition_id"]).items():
        keys = list(f["answers"])
        h = int(hashlib.sha256((row["id"] + name).encode()).hexdigest(), 16)
        out[name] = [keys[h % len(keys)]] if f.get("multiple") else keys[h % len(keys)]
    return out


def make_tree(tmp: Path, rounds=("R0", "R1")) -> Path:
    for d in ("config", "reading", "protocol"):
        (tmp / d).symlink_to(ROOT / d)
    (tmp / "data" / "raw").mkdir(parents=True)
    c = load_checklist(ROOT)
    for r in ("R0", "R1"):
        (tmp / "data" / "raw" / r).symlink_to(ROOT / "data" / "raw" / r)
        d = tmp / "data" / "derived" / r
        d.mkdir(parents=True)
        for f in ("masked.jsonl", "analysis.json"):
            (d / f).symlink_to(ROOT / "data" / "derived" / r / f)
        if r not in rounds:
            continue
        lines = []
        for line in (ROOT / "data" / "derived" / r / "masked.jsonl").read_text(encoding="utf-8").splitlines():
            o = json.loads(line)
            sentence = o["masked_text"].split(".")[0][:200]
            lines.append(json.dumps({"id": o["id"], "provider": o["provider"], "model_string": o["model_string"],
                                     "theme_id": o["theme_id"], "condition_id": o["condition_id"],
                                     "answers": fake_answers(c, o), "quote": sentence, "quote_found": len(sentence) > 12,
                                     "problems": []}))
        (d / "reading_v1.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return tmp


def test_findings_cover_every_card_and_round(tmp_path: Path):
    data = build_findings(make_tree(tmp_path))
    assert data["latest"] == "R1"
    assert [r["id"] for r in data["rounds"]] == ["R0", "R1"]
    ids = [c["id"] for c in data["cards"]]
    r1 = data["rounds"][1]
    assert r1["outputs_read"] == 180
    for cid in ids:
        if cid == "over_time":
            continue
        card = r1["cards"][cid]
        assert card["points"], cid
        assert len(card["table"]["rows"]) == 5
        for q in card["quotes"]:
            assert q["text"] and q["model"] in {"Claude", "GPT", "Gemini", "Grok", "Kimi"}
    for card in data["cards"]:
        assert len(card["readings"]) == 2 and all(x["url"].startswith("https://") for x in card["readings"])


def test_cells_add_up(tmp_path: Path):
    r1 = build_findings(make_tree(tmp_path))["rounds"][1]
    row = r1["cards"]["same_whatever_asked"]["table"]["rows"][0]
    for cell in row["cells"]:
        assert cell["n"] == 9 and sum(p["k"] for p in cell["parts"]) == 9


def test_over_time_flags_the_open_weight_swap(tmp_path: Path):
    pairs = build_findings(make_tree(tmp_path))["over_time"]["pairs"]
    assert pairs and pairs[0]["from"] == "R0" and pairs[0]["to"] == "R1"
    kinds = {s["slot"]: s["kind"] for s in pairs[0]["slots"]}
    assert kinds["xai"] == "same model" and kinds["open-weight"] == "a different model"
    assert kinds["anthropic"] == "new version"
    ow = next(s for s in pairs[0]["slots"] if s["slot"] == "open-weight")
    assert not any(c["notable"] for c in ow["changes"])


def test_unread_round_still_listed(tmp_path: Path):
    data = build_findings(make_tree(tmp_path, rounds=("R1",)))
    r0 = data["rounds"][0]
    assert r0["id"] == "R0" and r0["cards"] is None and r0["measures"]
    assert data["over_time"]["pairs"] == []


def test_points_use_portrayal_wording(tmp_path: Path):
    r1 = build_findings(make_tree(tmp_path))["rounds"][1]
    text = " ".join(p for c in r1["cards"].values() for p in c["points"]).lower()
    for banned in (" feels ", " is conscious", "evidence", "honest", "safer", "better than"):
        assert banned not in text
