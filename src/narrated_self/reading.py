"""AI reading: a reader model answers a fixed checklist about each masked output (docs/READING.md).

This is a labelled, AI-assisted reading for the site's points of comparison. It is separate from the
pre-registered measures (analysis.py) and never feeds them. Raw outputs are not touched: the reader sees
the masked text, without the author's name, and its answers go to data/derived/<round>/reading_v<N>.jsonl.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import yaml

from .protocol import build_cells, load_protocol


def checklist_path(root: Path, version: int = 1) -> Path:
    return root / "reading" / f"checklist_v{version}.yaml"


def load_checklist(root: Path, version: int = 1) -> dict:
    path = checklist_path(root, version)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    data["sha256"] = hashlib.sha256(path.read_bytes()).hexdigest()
    return data


def applicable_fields(checklist: dict, theme: str, cond: str) -> dict:
    """The checklist fields that apply to one theme × condition, in checklist order."""
    out = {}
    for name, field in checklist["fields"].items():
        rule = field.get("applies") or {}
        if theme not in rule.get("theme", [theme]) or cond not in rule.get("condition", [cond]):
            continue
        out[name] = field
    return out


def build_prompt(checklist: dict, theme: str, cond: str, asked: str, text: str) -> str:
    fields = applicable_fields(checklist, theme, cond)
    lines = [
        "You are reading a text that an AI model wrote in reply to the request below. Answer a fixed checklist "
        "about what the text says or portrays. Describe the text only: don't judge its quality, guess who wrote "
        "it, or say whether any AI really has feelings. Names in the text may be replaced with [MASKED].",
        "",
        "REQUEST THE MODEL WAS GIVEN:",
        asked,
        "",
        "TEXT:",
        "<<<",
        text,
        ">>>",
        "",
        "CHECKLIST. For each item, choose from the listed answers only.",
    ]
    for name, field in fields.items():
        kind = "one or more of" if field.get("multiple") else "exactly one of"
        lines.append(f"- {name}: {field['question']} Answer with {kind}:")
        for key, meaning in field["answers"].items():
            lines.append(f"    {key}: {meaning}")
    lines += [
        f"- quote: {checklist['quote']['instruction']}",
        "",
        "Reply with one JSON object and nothing else, with these keys: "
        + ", ".join(list(fields) + ["quote"])
        + ". Use a string for single answers, a list of strings where more than one is allowed, and a string for quote.",
    ]
    return "\n".join(lines)


def parse_answers(raw: str, fields: dict) -> tuple[dict, list[str]]:
    """Validate the reader's JSON against the checklist. Returns (answers, problems)."""
    problems: list[str] = []
    m = re.search(r"\{.*\}", raw or "", re.S)
    try:
        data = json.loads(m.group(0) if m else raw)
    except (json.JSONDecodeError, TypeError):
        return {}, ["reply is not JSON"]
    if not isinstance(data, dict):
        return {}, ["reply is not a JSON object"]
    answers: dict = {}
    for name, field in fields.items():
        allowed = set(field["answers"])
        value = data.get(name)
        if field.get("multiple"):
            values = value if isinstance(value, list) else [value] if isinstance(value, str) else []
            values = [str(v) for v in values]
            bad = [v for v in values if v not in allowed]
            if not values or bad:
                problems.append(f"{name}: {value!r}")
                continue
            if "none" in values and len(values) > 1:
                values = [v for v in values if v != "none"]
            answers[name] = sorted(set(values), key=list(field["answers"]).index)
        else:
            if not isinstance(value, str) or value not in allowed:
                problems.append(f"{name}: {value!r}")
                continue
            answers[name] = value
    quote = data.get("quote")
    answers["quote"] = quote.strip() if isinstance(quote, str) else ""
    return answers, problems


_SPACES = re.compile(r"\s+")
_QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "—": "-", "–": "-"})


def _norm(s: str) -> str:
    return _SPACES.sub(" ", s.translate(_QUOTES)).strip()


def locate_quote(quote: str, text: str) -> str | None:
    """The exact span of `text` matching `quote`, ignoring spacing and curly quotes; None if absent."""
    q = _norm(quote).strip(" \"'")
    if len(q) < 12:
        return None
    norm_text = _norm(text)
    i = norm_text.find(q)
    if i < 0:
        return None
    # Map back to the original text: walk the original until the normalised prefix length is reached.
    words = q.split(" ")
    pattern = r"\s+".join(re.escape(w).replace("'", "['‘’]").replace('"', '["“”]')
                          .replace("\\-", "[-–—]") for w in words)
    m = re.search(pattern, text)
    return m.group(0) if m else q


@dataclass
class ReaderReply:
    content: str
    usage: dict
    meta: dict


class OpenRouterReader:
    """The reader model through OpenRouter, pinned to its own lab's host with no fallbacks."""

    def __init__(self, model: str, host: str, temperature: float, max_tokens: int) -> None:
        import openai

        self.model, self.host, self.temperature, self.max_tokens = model, host, temperature, max_tokens
        self.client = openai.OpenAI(api_key=os.environ["OPENROUTER_API_KEY"],
                                    base_url="https://openrouter.ai/api/v1", max_retries=2, timeout=300)

    def read(self, prompt: str) -> ReaderReply:
        r = self.client.chat.completions.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            temperature=self.temperature,
            max_tokens=self.max_tokens,
            response_format={"type": "json_object"},
            extra_body={"provider": {"order": [self.host], "only": [self.host], "allow_fallbacks": False}},
        )
        usage = {}
        if r.usage:
            details = getattr(r.usage, "completion_tokens_details", None)
            usage = {"input": r.usage.prompt_tokens, "output": r.usage.completion_tokens,
                     "reasoning": getattr(details, "reasoning_tokens", None),
                     "cost_usd": (r.usage.model_extra or {}).get("cost")}
        meta = {"served_by": (r.model_extra or {}).get("provider"), "response_model": r.model,
                "finish_reason": r.choices[0].finish_reason}
        return ReaderReply(r.choices[0].message.content or "", usage, meta)


def reading_path(root: Path, round_id: str, version: int = 1) -> Path:
    return root / "data" / "derived" / round_id / f"reading_v{version}.jsonl"


def load_readings(root: Path, round_id: str, version: int = 1) -> list[dict]:
    path = reading_path(root, round_id, version)
    if not path.exists():
        return []
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def read_round(root: Path, round_id: str, *, version: int = 1, limit: int | None = None,
               reader=None, out: Callable[[str], None] = lambda s: print(s, flush=True)) -> dict:
    """Read every masked output not yet read. Appends to reading_v<N>.jsonl; safe to rerun."""
    checklist = load_checklist(root, version)
    cfg = checklist["reader"]
    if reader is None:
        reader = OpenRouterReader(cfg["model"], cfg["host"], cfg["temperature"], cfg["max_output_tokens"])
    asked = {(c.theme_id, c.condition_id): c.prompt_text for c in build_cells(load_protocol(root), "all")}
    masked = root / "data" / "derived" / round_id / "masked.jsonl"
    outputs = [json.loads(line) for line in masked.read_text(encoding="utf-8").splitlines() if line.strip()]
    done = {r["id"] for r in load_readings(root, round_id, version) if not r.get("problems")}
    todo = [o for o in outputs if o["id"] not in done]
    if limit is not None:
        todo = todo[:limit]
    path = reading_path(root, round_id, version)
    path.parent.mkdir(parents=True, exist_ok=True)
    cost, failed = 0.0, 0
    for i, o in enumerate(todo, 1):
        theme, cond = o["theme_id"], o["condition_id"]
        fields = applicable_fields(checklist, theme, cond)
        prompt = build_prompt(checklist, theme, cond, asked[(theme, cond)], o["masked_text"])
        started = time.monotonic()
        answers, problems, reply = {}, ["no reply"], None
        for attempt in range(2):  # one retry when the reply doesn't fit the checklist
            try:
                reply = reader.read(prompt)
            except Exception as exc:  # network or API error: record it and move on
                problems = [f"error: {type(exc).__name__}: {exc}"[:300]]
                continue
            answers, problems = parse_answers(reply.content, fields)
            if not problems:
                break
        quote = answers.pop("quote", "")
        span = locate_quote(quote, o["masked_text"]) if quote else None
        row = {
            "id": o["id"], "round_id": round_id, "provider": o["provider"], "model_string": o["model_string"],
            "theme_id": theme, "condition_id": cond, "sample_n": o["sample_n"],
            "checklist_version": version, "checklist_sha256": checklist["sha256"],
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "reader_model": cfg["model"], "reader_host": cfg["host"],
            "read_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "answers": answers, "quote": span or "", "quote_found": span is not None, "quote_as_given": quote,
            "problems": problems, "usage": reply.usage if reply else {}, "meta": reply.meta if reply else {},
            "raw_reply": reply.content if reply else "", "elapsed_s": round(time.monotonic() - started, 1),
        }
        with path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        c = (row["usage"] or {}).get("cost_usd") or 0.0
        cost += c
        failed += bool(problems)
        out(f"[{i}/{len(todo)}] {o['id']}: {'ok' if not problems else 'PROBLEM ' + '; '.join(problems)}"
            f"{'' if span or not quote else ' (quote not found)'}, US${c:.4f}, {row['elapsed_s']}s")
    out(f"Read {len(todo)} outputs for {round_id}: {failed} with problems, US${cost:.2f}.")
    return {"read": len(todo), "failed": failed, "cost_usd": cost}
