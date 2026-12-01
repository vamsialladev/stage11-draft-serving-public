"""The data a run reads, regenerated and checked before every run (M1.5, D-002, D-003).

Stage 9's loader wants the generator's own layout (`<root>/benchmarks/datasets/v1` beside `<root>/seed_data/v1`),
so each dataset is regenerated into a git-ignored work folder of its own, never inside the Stage 9 clone (the pin
check needs the clone clean). Then it's checked byte for byte:

- `sealed`: Stage 11's sealed split (seed [private seed]) against `eval/sealed/manifest.json`;
- `s9v1`: Stage 9's public dev and validation splits (seed 20261102) against Stage 9's committed v1 manifest.

Mock and tuning runs use `s9v1`. Only a frozen arm runs on `sealed`.
"""

from __future__ import annotations

import hashlib
import json
import os
from dataclasses import dataclass
from pathlib import Path

from s11.paths import ROOT, SEALED, STAGE9, use_stage9

SEALED_SEED = int(os.environ.get("S11_SEALED_SEED", "0"))
S9_SEED = 20261102
WORK = {"sealed": ROOT / "eval" / "_sealed_work", "s9v1": ROOT / "eval" / "_s9v1_work"}
SEEDS = {"sealed": SEALED_SEED, "s9v1": S9_SEED}
SPLITS = {"sealed": ("heldout", "stress"), "s9v1": ("dev", "validation")}


class DataMismatch(Exception):
    pass


@dataclass(frozen=True)
class Dataset:
    name: str
    dataset_dir: Path  # <work>/benchmarks/datasets/v1
    seed_dir: Path  # <work>/seed_data/v1
    splits: tuple[str, ...]


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _generate(seed: int, work: Path) -> None:
    use_stage9()
    from seed_data.generator.generate import generate

    generate(seed, 1.0, work, src_root=STAGE9, documents=True)


def _generator_manifest(work: Path) -> dict:
    return json.loads((work / "benchmarks" / "datasets" / "v1" / "manifest.json").read_text(encoding="utf-8"))


def _check_sealed(work: Path) -> list[str]:
    sealed = json.loads((SEALED / "manifest.json").read_text(encoding="utf-8"))
    bench, seed = work / "benchmarks" / "datasets" / "v1", work / "seed_data" / "v1"
    problems = []
    for rel, want in sealed["files_sha256"].items():
        if rel.startswith("documents/"):
            path = seed / "attachments" / rel.split("/", 1)[1]
        elif rel in ("generator-manifest.json", "wording_sample.json", "labels/documents.jsonl"):
            continue  # checked below, or Stage 11's own files
        else:
            path = bench / rel
        if not path.exists() or _sha(path) != want:
            problems.append(rel)
    if _generator_manifest(work).get("files") != sealed["world_hashes_from_generator_manifest"]:
        problems.append("world hashes")
    return problems


def _check_s9v1(work: Path) -> list[str]:
    committed = json.loads((STAGE9 / "benchmarks/datasets/v1/manifest.json").read_text(encoding="utf-8"))
    fresh = _generator_manifest(work)
    return [k for k in ("files", "documents") if committed.get(k) != fresh.get(k)]


def prepare(name: str, regenerate: bool = False) -> Dataset:
    """Regenerate when missing (or asked), then check. Raises `DataMismatch` rather than run on unchecked data."""
    if name not in WORK:
        raise ValueError(f"unknown dataset {name!r}")
    work = WORK[name]
    if regenerate or not (work / "benchmarks" / "datasets" / "v1" / "manifest.json").exists():
        _generate(SEEDS[name], work)
    problems = _check_sealed(work) if name == "sealed" else _check_s9v1(work)
    if problems:
        raise DataMismatch(f"{name}: regenerated data differs from its manifest: {problems[:5]}")
    return Dataset(name, work / "benchmarks" / "datasets" / "v1", work / "seed_data" / "v1", SPLITS[name])
