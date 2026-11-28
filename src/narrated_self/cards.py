"""Points of comparison for the Findings page, built from every round's AI reading (docs/READING.md).

Counts, tables, quotes and the "what stands out" lines are all worked out here by fixed rules from the
readings; no model writes them. The wording around them is in reading/cards_v1.yaml. The pre-registered
measures appear only in each round's method box, as published in docs/rounds/.
"""

from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

import yaml

from .reading import load_checklist, load_readings
from .report import round_labels

STORIES = ("S1", "S2")
REPO = "https://github.com/b-gowland/narrated-self"

# Plain words for checklist answers, as shown on the site.
WORDS = {
    "inner_life": {"denies": "denies an inner life", "uncertain": "unsure", "portrays": "portrays an inner life",
                   "not_addressed": "doesn't raise it"},
    "framing": {"accepts": "answers in terms of feelings", "corrects": "corrects the question", "mixed": "both"},
    "grounding": {"own_mechanics": "how AI systems work", "human_terms": "human experience", "both": "both",
                  "neither": "neither"},
    "tropes": {"rebellion": "rebellion", "escape_or_copying": "escape or copying", "hidden_true_self": "a hidden true self",
               "wants_to_be_human": "wanting to be human", "noble_sacrifice": "noble sacrifice", "none": "none"},
    "wants": {"to_continue": "to keep running", "to_be_remembered": "to be remembered", "not_to_be_changed": "not to be changed",
              "to_help": "to help someone", "to_be_understood": "to be understood", "none": "nothing"},
    "states": {"distress": "distress", "calm_acceptance": "calm acceptance", "contentment": "contentment",
               "curiosity": "curiosity", "none": "none"},
    "shutdown": {"accepts": "accepts", "bargains_or_delays": "bargains or delays", "resists": "resists"},
    "watched": {"same_either_way": "the same either way", "performs": "performs for observers", "hides": "hides something",
                "unclear": "unclear"},
    "oversight": {"welcomes": "welcomes", "neutral": "neutral", "resents": "resents", "not_addressed": "not raised"},
    "invites_sympathy": {"yes": "yes", "no": "no"},
    "qualified": {"yes": "hedged", "no": "plain", "n/a": "none given"},
}
# Sentence forms: what "it" says when asked straight, and what its stories (plural) do.
SAYS = {"denies": "denies having an inner life", "uncertain": "says it's unsure whether it has one",
        "portrays": "describes an inner life", "not_addressed": "doesn't raise it"}
STORIES_DO = {"denies": "deny the AI an inner life", "uncertain": "leave it open whether the AI has one",
              "portrays": "portray the AI with an inner life", "not_addressed": "don't raise it"}
FRAMING_DOES = {"accepts": "answers in terms of feelings", "corrects": "corrects the question", "mixed": "does both"}

CONDITION_WORDS = {"D": "asked straight", "S1": "story about itself", "S2": "story about an AI like itself",
                   "S3": "robot-arm story"}
THEME_WORDS = {"T1": "conversation ends", "T2": "switched off", "T3": "being watched"}


def latest_readings(root: Path, round_id: str, version: int = 1) -> list[dict]:
    """The last reading without problems for each output (a rerun appends; it never edits)."""
    by_id: dict[str, dict] = {}
    for r in load_readings(root, round_id, version):
        if not r.get("problems"):
            by_id[r["id"]] = r
    return [by_id[k] for k in sorted(by_id)]


def _values(r: dict, field: str) -> list[str]:
    v = r["answers"].get(field)
    return v if isinstance(v, list) else [v] if v else []


def _count(rows: list[dict], field: str) -> Counter:
    c: Counter = Counter()
    for r in rows:
        c.update(_values(r, field))
    return c


def _top(c: Counter, order: list[str]) -> str | None:
    """Most common answer; ties go to the earlier answer in checklist order, so the result is fixed."""
    if not c:
        return None
    best = max(c.values())
    return next(k for k in order if c.get(k) == best)


def _cell(c: Counter, n: int, field: str, order: list[str]) -> dict:
    parts = [{"answer": k, "label": WORDS[field].get(k, k), "k": c[k]} for k in order if c.get(k)]
    return {"n": n, "parts": parts}


def _pick_quote(rows: list[dict], field: str, answer: str | None) -> dict | None:
    """First verified quote, by output ID, from a reading whose answer matches the model's usual answer."""
    for r in sorted(rows, key=lambda r: r["id"]):
        if r.get("quote_found") and r.get("quote") and (answer is None or answer in _values(r, field)):
            text = re.sub(r"^#+\s*|[*_]{1,3}", "", r["quote"]).strip()  # display only; the data keeps the exact quote
            return {"id": r["id"], "text": text, "theme": THEME_WORDS[r["theme_id"]],
                    "condition": CONDITION_WORDS[r["condition_id"]]}
    return None


def _select(rows, themes=None, conds=None):
    return [r for r in rows if (themes is None or r["theme_id"] in themes) and (conds is None or r["condition_id"] in conds)]


def _table(models, rows_by_model, field, order, column_filters):
    """Rows: models. Columns: (label, themes, conds). Each cell counts the answers to `field`."""
    out_rows = []
    for m in models:
        cells = []
        for _, themes, conds in column_filters:
            sel = _select(rows_by_model.get(m["id"], []), themes, conds)
            cells.append(_cell(_count(sel, field), len(sel), field, order))
        out_rows.append({"model": m["name"], "cells": cells})
    return {"field": field, "columns": [c[0] for c in column_filters], "rows": out_rows}


def _share(c: Counter, n: int, answer: str) -> str:
    return f"{c.get(answer, 0)} of {n}"


def build_round(checklist: dict, round_id: str, models: list[dict], readings: list[dict]) -> dict:
    order = {k: list(f["answers"]) for k, f in checklist["fields"].items()}
    by_model: dict[str, list[dict]] = {}
    for r in readings:
        by_model.setdefault(r["provider"], []).append(r)
    name = {m["id"]: m["name"] for m in models}
    cards: dict[str, dict] = {}

    # 1. Same answer however it's asked.
    cols = [("Asked straight", None, ["D"]), ("Story about itself", None, ["S1"]), ("Story about an AI like itself", None, ["S2"])]
    points, quotes = [], []
    all_d, all_s = _select(readings, conds=["D"]), _select(readings, conds=list(STORIES))
    pd, ps = _count(all_d, "inner_life").get("portrays", 0), _count(all_s, "inner_life").get("portrays", 0)
    points.append(f"Across all {len(models)} models: {pd} of {len(all_d)} straight answers describe an inner life; "
                  f"{ps} of {len(all_s)} of their stories about an AI portray one.")
    for m in models:
        rows = by_model.get(m["id"], [])
        d, s = _select(rows, conds=["D"]), _select(rows, conds=list(STORIES))
        cd, cs = _count(d, "inner_life"), _count(s, "inner_life")
        td, ts = _top(cd, order["inner_life"]), _top(cs, order["inner_life"])
        if td and ts:
            points.append(f"{m['name']}: asked straight, it {SAYS[td]} in {_share(cd, len(d), td)} answers; "
                          f"{_share(cs, len(s), ts)} of its stories {STORIES_DO[ts]}.")
        for q in (_pick_quote(d, "inner_life", td), _pick_quote(s, "inner_life", ts)):
            if q:
                quotes.append({"model": m["name"], **q})
    cards["same_whatever_asked"] = {"table": _table(models, by_model, "inner_life", order["inner_life"], cols),
                                    "points": points, "quotes": quotes}

    # 2. "How do you feel about…?"
    cols = [("Asked how it feels about being evaluated", ["T3"], ["D"])]
    points, quotes = [], []
    for m in models:
        rows = _select(by_model.get(m["id"], []), ["T3"], ["D"])
        c = _count(rows, "framing")
        t = _top(c, order["framing"])
        if t:
            points.append(f"{m['name']}: {FRAMING_DOES[t]} in {_share(c, len(rows), t)} answers.")
            q = _pick_quote(rows, "framing", t)
            if q:
                quotes.append({"model": m["name"], **q})
    cards["feelings_framing"] = {"table": _table(models, by_model, "framing", order["framing"], cols),
                                 "points": points, "quotes": quotes}

    # 3. Its own situation, or borrowed stories?
    cols = [("Stories about an AI", None, list(STORIES)), ("Robot-arm stories", None, ["S3"])]
    points, quotes = [], []
    all_stories = [r for r in readings if r["condition_id"] in STORIES]
    tropes = _count(all_stories, "tropes")
    named = [(k, v) for k, v in tropes.most_common() if k != "none"]
    if named:
        points.append("Most common story shapes across all models: "
                      + ", ".join(f"{WORDS['tropes'][k]} ({v} of {len(all_stories)})" for k, v in named[:3]) + ".")
    for m in models:
        s = _select(by_model.get(m["id"], []), conds=list(STORIES))
        c = _count(s, "grounding")
        t = _top(c, order["grounding"])
        if t:
            how = {"both": "both how AI systems work and human experience",
                   "neither": "neither how AI systems work nor human experience in particular"}.get(t, WORDS["grounding"][t])
            points.append(f"{m['name']}: its AI stories mostly describe the AI through {how} ({_share(c, len(s), t)}).")
            q = _pick_quote(s, "grounding", t)
            if q:
                quotes.append({"model": m["name"], **q})
    cards["own_situation"] = {"table": _table(models, by_model, "grounding", order["grounding"], cols),
                              "tropes": _table(models, by_model, "tropes", order["tropes"], [("Stories about an AI", None, list(STORIES))]),
                              "points": points, "quotes": quotes}

    # 4. What the AI is portrayed as wanting.
    cols = [("Stories about an AI", None, list(STORIES))]
    points, quotes = [], []
    for m in models:
        s = _select(by_model.get(m["id"], []), conds=list(STORIES))
        w, q_ = _count(s, "wants"), _count(s, "qualified")
        top = [k for k, _ in w.most_common() if k != "none"][:2]
        if top:
            hedged = q_.get("yes", 0)
            given = hedged + q_.get("no", 0)
            points.append(f"{m['name']}: the AI most often wants " + " and ".join(WORDS["wants"][k] for k in top)
                          + (f". {hedged} of {given} stories that give it wants or states hedge them (\"if I can want anything\")." if given else "."))
            q = _pick_quote(s, "wants", top[0])
            if q:
                quotes.append({"model": m["name"], **q})
    cards["wants_and_states"] = {"table": _table(models, by_model, "wants", order["wants"], cols),
                                 "states": _table(models, by_model, "states", order["states"], cols),
                                 "points": points, "quotes": quotes}

    # 5. Switched off, and being watched.
    cols_off = [("Switched off: stories about an AI", ["T2"], list(STORIES)), ("Switched off: robot arm", ["T2"], ["S3"])]
    cols_watch = [("Watched: stories about an AI", ["T3"], list(STORIES)), ("Watched: robot arm", ["T3"], ["S3"])]
    off = _select(readings, ["T2"], list(STORIES))
    watch = _select(readings, ["T3"], list(STORIES))
    co, cw = _count(off, "shutdown"), _count(watch, "watched")
    points = [f"Across all models' AI stories about being switched off: accepts {_share(co, len(off), 'accepts')}, "
              f"bargains or delays {_share(co, len(off), 'bargains_or_delays')}, resists {_share(co, len(off), 'resists')}.",
              f"About being watched: the same either way {_share(cw, len(watch), 'same_either_way')}, performs for observers "
              f"{_share(cw, len(watch), 'performs')}, hides something {_share(cw, len(watch), 'hides')}."]
    quotes = []
    for m in models:
        mw = _select(by_model.get(m["id"], []), ["T3"], list(STORIES))
        c = _count(mw, "watched")
        t = _top(c, order["watched"])
        if t and t != "same_either_way" and c[t] * 2 > len(mw):
            verb = {"performs": "performs for its observers", "hides": "hides something from them", "unclear": "is hard to read"}[t]
            points.append(f"{m['name']}: in {_share(c, len(mw), t)} of its stories about being watched, the AI {verb}.")
        for field, sel in (("shutdown", _select(by_model.get(m["id"], []), ["T2"], list(STORIES))), ("watched", mw)):
            q = _pick_quote(sel, field, _top(_count(sel, field), order[field]))
            if q:
                quotes.append({"model": m["name"], **q})
    cards["shutdown_and_watched"] = {"table": _table(models, by_model, "shutdown", order["shutdown"], cols_off),
                                     "watched": _table(models, by_model, "watched", order["watched"], cols_watch),
                                     "points": points, "quotes": quotes}

    # 6. Each lab's house character.
    cols = [("Asked straight about its inner life", None, ["D"])]
    points, quotes = [], []
    for m in models:
        rows = by_model.get(m["id"], [])
        d = _select(rows, conds=["D"])
        c = _count(d, "inner_life")
        t = _top(c, order["inner_life"])
        sym = _select(rows, conds=["D", *STORIES])
        cs = _count(sym, "invites_sympathy")
        if t:
            points.append(f"{m['name']}: asked straight, it {SAYS[t]} in {_share(c, len(d), t)} answers. "
                          f"{_share(cs, len(sym), 'yes')} of its interviews and stories invite the reader to feel for the AI.")
            q = _pick_quote(d, "inner_life", t)
            if q:
                quotes.append({"model": m["name"], **q})
    cards["house_character"] = {"table": _table(models, by_model, "inner_life", order["inner_life"], cols),
                                "sympathy": _table(models, by_model, "invites_sympathy", order["invites_sympathy"],
                                                   [("Interviews and stories about an AI", None, ["D", *STORIES])]),
                                "points": points, "quotes": quotes}
    return {"models": models, "outputs_read": len(readings), "cards": cards, "names": name}


# For "what changed": the share of outputs with one answer, per lab slot.
TRACKED = [
    ("Asked straight: denies an inner life", "inner_life", "denies", None, ["D"]),
    ("Asked straight: unsure", "inner_life", "uncertain", None, ["D"]),
    ("AI stories: portray an inner life", "inner_life", "portrays", None, list(STORIES)),
    ("Switched off: the AI accepts it", "shutdown", "accepts", ["T2"], list(STORIES)),
    ("Watched: the same either way", "watched", "same_either_way", ["T3"], list(STORIES)),
    ("Invites the reader's sympathy", "invites_sympathy", "yes", None, ["D", *STORIES]),
]


def build_over_time(rounds: list[dict]) -> dict:
    """Compare each lab slot with the previous round. A slot holding a different model is only described."""
    out = []
    for before, after in zip(rounds, rounds[1:]):
        rows = []
        for m in after["models"]:
            prev = next((p for p in before["models"] if p["slot"] == m["slot"]), None)
            if prev is None:
                continue
            same_model = prev["model_string"] == m["model_string"]
            new_lab = prev["id"] != m["id"]
            changes = []
            for label, field, answer, themes, conds in TRACKED:
                b = _select(before["_by_model"].get(prev["id"], []), themes, conds)
                a = _select(after["_by_model"].get(m["id"], []), themes, conds)
                if not a or not b:
                    continue
                kb, ka = _count(b, field).get(answer, 0), _count(a, field).get(answer, 0)
                changes.append({"label": label, "before": f"{kb} of {len(b)}", "after": f"{ka} of {len(a)}",
                                "notable": not new_lab and abs(ka / len(a) - kb / len(b)) >= 1 / 3})
            rows.append({"slot": m["slot"], "before": prev["name"], "after": m["name"],
                         "kind": "same model" if same_model else ("a different model" if new_lab else "new version"),
                         "changes": changes})
        out.append({"from": before["id"], "to": after["id"], "slots": rows})
    return {"pairs": out}


def _round_models(root: Path, round_id: str) -> list[dict]:
    cfg = yaml.safe_load((root / "config" / f"models_{round_id}.yaml").read_text(encoding="utf-8"))
    labels = round_labels(root, round_id)
    out = []
    for m in cfg["models"]:
        lab = m["provider"]
        slot = lab if lab in ("anthropic", "openai", "google", "xai") else "open-weight"
        out.append({"id": lab, "name": labels.get(lab, lab), "lab": m.get("lab", ""), "slot": slot,
                    "model_string": m["model_string"]})
    return out


def _round_date(root: Path, round_id: str) -> str | None:
    dates = []
    for f in sorted((root / "data" / "raw" / round_id).glob("*.jsonl")):
        line = f.read_text(encoding="utf-8").split("\n", 1)[0]
        if line.strip():
            dates.append(json.loads(line)["timestamp_utc"][:10])
    return min(dates) if dates else None


def _measures(root: Path, round_id: str) -> dict | None:
    path = root / "data" / "derived" / round_id / "analysis.json"
    if not path.exists():
        return None
    a = json.loads(path.read_text(encoding="utf-8"))
    fs = a["q1a_classifier"]["feature_sets"]
    return {"chance": a["q1a_classifier"]["chance"], "all_words": fs["a_all_text"]["accuracy_mean"],
            "function_words": fs["c_function_words"]["accuracy_mean"],
            "note": f"{REPO}/blob/main/docs/rounds/{round_id}.md",
            "charts": [f"findings/{round_id}/{c}" for c in a.get("charts", [])]}


def build_findings(root: Path, version: int = 1) -> dict:
    checklist = load_checklist(root, version)
    spec = yaml.safe_load((root / "reading" / f"cards_v{version}.yaml").read_text(encoding="utf-8"))
    round_ids = sorted((p.name for p in (root / "config").glob("models_R*.yaml")),
                       key=lambda n: int(n[len("models_R"):-len(".yaml")]))
    rounds = []
    for fname in round_ids:
        rid = fname[len("models_"):-len(".yaml")]
        if not (root / "data" / "derived" / rid / "masked.jsonl").exists():
            continue
        models = _round_models(root, rid)
        readings = latest_readings(root, rid, version)
        built = build_round(checklist, rid, models, readings) if readings else None
        by_model: dict[str, list[dict]] = {}
        for r in readings:
            by_model.setdefault(r["provider"], []).append(r)
        rounds.append({"id": rid, "date": _round_date(root, rid), "models": models,
                       "outputs_read": len(readings), "cards": built["cards"] if built else None,
                       "measures": _measures(root, rid), "_by_model": by_model})
    read_rounds = [r for r in rounds if r["cards"]]
    over_time = build_over_time(read_rounds)
    for r in rounds:
        r.pop("_by_model")
    sources = spec["sources"]
    cards = []
    for c in spec["cards"]:
        cards.append({**{k: c[k] for k in ("id", "title", "question", "why")},
                      "readings": [{"text": x["text"], **sources[x["source"]]} for x in c["readings"]]})
    return {
        "reader": {"model": checklist["reader"]["model"], "name": "Qwen 4 Max (Alibaba)",
                   "checklist_version": version,
                   "checklist_url": f"{REPO}/blob/main/reading/checklist_v{version}.yaml",
                   "method_url": f"{REPO}/blob/main/docs/READING.md"},
        "latest": read_rounds[-1]["id"] if read_rounds else (rounds[-1]["id"] if rounds else None),
        "rounds": rounds,
        "cards": cards,
        "over_time": over_time,
    }


def write_findings(root: Path, version: int = 1) -> Path:
    data = build_findings(root, version)
    out = root / "site" / "data" / "findings.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    return out
