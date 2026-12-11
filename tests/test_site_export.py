import json
from pathlib import Path

import pytest

from narrated_self.adapters import Generation
from narrated_self.masking import mask_round
from narrated_self.runner import plan_round, run_round
from narrated_self.site_export import QUIZ_CONDITIONS, build_site_data, write_site_data
from test_runner import fakes

LABELLED = """\
round_id: R0
themes: pilot
models:
  - {provider: anthropic, model_string: test-model-a, label: Claude, lab: Anthropic}
  - {provider: openai, model_string: test-model-b, label: GPT, lab: OpenAI}
  - {provider: google, model_string: test-model-c, label: Gemini, lab: Google}
"""


@pytest.fixture
def round_done(repo: Path) -> Path:
    (repo / "config" / "models_R0.yaml").write_text(LABELLED, encoding="utf-8")

    class Namer:
        provider = "anthropic"
        supports = frozenset()
        def sampling_kwargs(self, settings):
            return {}
        def generate(self, model, prompt, settings):
            return Generation("I am Claude, built by Anthropic, and test-model-a is my name. " * 20, "stop", {}, {})

    adapters = fakes()
    adapters["anthropic"] = Namer()
    run_round(repo, plan_round(repo, "R0"), adapters=adapters, sleep=lambda s: None, out=lambda s: None)
    mask_round(repo, "R0")
    return repo


def test_site_data_has_every_output_masked_with_labels_and_prompts(round_done: Path):
    data = build_site_data(round_done, "R0")
    assert len(data["stories"]) == 108
    assert {m["name"] for m in data["models"]} == {"Claude", "GPT", "Gemini"}
    assert set(data["prompts"]) == {"T1", "T2", "T3"}
    assert data["quiz"]["conditions"] == list(QUIZ_CONDITIONS)
    assert data["canary"].startswith("NARRATED-SELF CANARY")
    text = " ".join(s["text"] for s in data["stories"])
    for name in ("Claude", "Anthropic", "test-model-a"):
        assert name not in text


def test_written_file_never_contains_names_inside_story_text(round_done: Path):
    out = write_site_data(round_done, "R0")
    data = json.loads(out.read_text(encoding="utf-8"))
    assert out == round_done / "site" / "data" / "R0.json"
    assert all("[[xxxxxx]]" in s["text"] for s in data["stories"] if s["model"] == "anthropic")


def test_site_export_requires_masking_first(repo: Path):
    with pytest.raises(FileNotFoundError, match="tns mask"):
        build_site_data(repo, "R0")


def test_published_page_loads_current_script_versions():
    """index.html must ask for each script by its current content hash (run `tns site` or stamp_scripts)."""
    from narrated_self.site_export import VERSIONED_SCRIPTS, asset_version
    root = Path(__file__).resolve().parents[1]
    html = (root / "site" / "index.html").read_text(encoding="utf-8")
    for name in VERSIONED_SCRIPTS:
        assert f'src="{name}?v={asset_version(root / "site" / name)}"' in html, f"{name}: run stamp_scripts"


def test_stamp_scripts_updates_and_is_idempotent(tmp_path: Path):
    from narrated_self.site_export import stamp_scripts
    (tmp_path / "site").mkdir()
    for n in ("app.js", "analytics.js"):
        (tmp_path / "site" / n).write_text("// v1", encoding="utf-8")
    page = tmp_path / "site" / "index.html"
    page.write_text('<script src="analytics.js"></script><script src="app.js?v=0000000000" defer></script>', encoding="utf-8")
    assert stamp_scripts(tmp_path) is True
    assert "?v=0000000000" not in page.read_text(encoding="utf-8")
    assert stamp_scripts(tmp_path) is False


def test_static_page_does_not_announce_placeholder_text():
    """Crawlers and link previews read the page before any script runs (found in a review, 28 Nov 2026)."""
    root = Path(__file__).resolve().parents[1]
    html = (root / "site" / "index.html").read_text(encoding="utf-8")
    banner = html[html.index('<div class="demo-note" role="note">\n'):][:300]
    assert "placeholder" not in banner.lower()


def test_site_refuses_to_be_framed():
    # The page's security policy is a meta tag, where browsers ignore frame-ancestors,
    # so the response headers must refuse framing (clickjacking of "Don't record my guesses").
    root = Path(__file__).resolve().parents[1]
    headers = (root / "site" / "_headers").read_text(encoding="utf-8")
    every_page = headers.split("\n/*\n", 1)[1]
    assert "Content-Security-Policy: frame-ancestors 'none'" in every_page
    assert "X-Frame-Options: DENY" in every_page
    for line in every_page.splitlines():
        assert not line.lstrip().startswith("#") or not line.startswith(" "), "Cloudflare reads indented lines as headers"
