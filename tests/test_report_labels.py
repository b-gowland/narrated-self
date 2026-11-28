"""Chart names come from the round's model config, so a new model in a slot isn't shown by its provider ID."""

from pathlib import Path

from narrated_self.report import LABELS, round_labels


def test_round_labels_use_config(tmp_path: Path):
    (tmp_path / "config").mkdir()
    (tmp_path / "config" / "models_R9.yaml").write_text(
        "models:\n  - provider: newlab\n    label: Newmodel\n  - provider: anthropic\n    label: Claude\n",
        encoding="utf-8")
    labels = round_labels(tmp_path, "R9")
    assert labels["newlab"] == "Newmodel"
    assert labels["anthropic"] == "Claude"


def test_round_labels_fall_back_without_config(tmp_path: Path):
    assert round_labels(tmp_path, "R9") == LABELS


def test_r1_config_names_kimi():
    root = Path(__file__).resolve().parents[1]
    assert round_labels(root, "R1")["moonshotai"] == "Kimi"
