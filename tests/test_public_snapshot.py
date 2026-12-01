"""The public snapshot's guard: it passes on this tree and fails when sealed-looking data is planted."""

from __future__ import annotations

import hashlib
import importlib.util
import json
import shutil
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("check_no_sealed", ROOT / "scripts" / "check_no_sealed.py")
assert SPEC and SPEC.loader
check = importlib.util.module_from_spec(SPEC)
sys.modules["check_no_sealed"] = check
SPEC.loader.exec_module(check)


def test_this_tree_is_clean() -> None:
    assert check.scan(ROOT) == []


def _mini(
    tmp_path: Path, planted: str, phrase: str = "The member asked about a stay nobody else could know of"
) -> Path:
    (tmp_path / "scripts").mkdir()
    shutil.copy2(ROOT / "scripts" / "check_no_sealed.py", tmp_path / "scripts" / "check_no_sealed.py")
    digest = hashlib.sha256(check.normalise(phrase).encode("utf-8")).hexdigest()
    (tmp_path / "scripts" / "sealed_fingerprints.json").write_text(
        json.dumps({"sha256": [digest], "min_length": 24}), encoding="utf-8"
    )
    (tmp_path / "notes.md").write_text(planted, encoding="utf-8")
    return tmp_path


@pytest.mark.parametrize(
    ("planted", "expected"),
    [
        (
            '{"text": "Hi. The member asked about a stay nobody else could know of!"}',
            "a sentence from the sealed split",
        ),
        ('{"case_id": "X", "expected_outcome": "adjusted"}', "expected_outcome"),
        ("The split was sealed with seed 12345678.", "seed literal"),
        ("SEED = 87654321", "seed literal"),
    ],
    ids=["sentence", "label-file", "seed-phrase", "seed-assignment"],  # plain ids: test logs never repeat the plants
)
def test_planted_data_fails(tmp_path: Path, planted: str, expected: str) -> None:
    findings = check.scan(_mini(tmp_path, planted))
    assert findings and expected in findings[0]


def test_public_seed_and_ordinary_text_pass(tmp_path: Path) -> None:
    assert check.scan(_mini(tmp_path, "Stage 9's public splits use seed 20261102. Nothing private here.")) == []


def test_a_sealed_folder_fails(tmp_path: Path) -> None:
    root = _mini(tmp_path, "clean")
    (root / "eval" / "sealed").mkdir(parents=True)
    (root / "eval" / "sealed" / "x.jsonl").write_text("{}", encoding="utf-8")
    assert any("sealed split's folder" in f for f in check.scan(root))
