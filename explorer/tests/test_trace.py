"""Every number the explorer shows traces to a file in this repo.

1. Each measured figure is read again here, with this file's own code, and must equal the value the app uses.
2. Each assumption must be stated word for word in the file it cites.
3. For every input combination, every number in every line (label, value and note) must be one of that line's
   figures, so nothing reaches the page without a source.
"""

from __future__ import annotations

import itertools
import json
import re

import pytest

from explorer import model
from explorer.figures import ROOT, Figure
from explorer.model import CAPACITIES, OPTIONS, PATTERNS, SCHEDULES, SELF_HOSTED, Inputs, build

NUMBER = re.compile(r"(?<![\w.\-/])\d[\d,]*(?:\.\d+)?(?![\w\-])")
NOT_A_FIGURE = re.compile(r"D-\d{3}|\d{4}-\d{2}-\d{2}|Stage \d+")  # decision ids, dates, stage names: not results


def combinations() -> list[Inputs]:
    out = []
    for properties, option, pattern in itertools.product((1, 2, 20, 37, 100, 500), OPTIONS, PATTERNS):
        if option in SELF_HOSTED:
            out += [Inputs(properties, option, pattern, s, c) for s in SCHEDULES for c in CAPACITIES]
        else:
            out.append(Inputs(properties, option, pattern))
    return out


ALL = combinations()


def walk(obj: object, dotted: str) -> object:
    for part in dotted.split("."):
        obj = obj[int(part)] if isinstance(obj, list) else obj[part]  # type: ignore[index]
    return obj


def jsonl(rel: str) -> list[dict]:
    return [json.loads(x) for x in (ROOT / rel).read_text(encoding="utf-8").splitlines() if x.strip()]


def check_capacity(fig: Figure) -> None:
    """Cases per GPU-hour, recomputed here from the dev run's attempts and the raw load, not by the cost model."""
    attempts_rel, load_rel = (s.strip() for s in fig.source.split("+"))
    attempts = jsonl(attempts_rel)
    live = [a for a in attempts if not a.get("is_mock")]
    cases = {a["dataset_case"] for a in attempts}
    if fig.where.startswith("3600 /"):
        mean_s = sum((a["ended_ms"] - a["started_ms"]) / 1000 for a in live) / len(cases)
        assert 3600 / mean_s == pytest.approx(fig.value)
    else:
        load = json.loads((ROOT / load_rel).read_text(encoding="utf-8"))
        peak = max(level["output_tokens_per_s"] for level in load["levels"])
        assert peak * 3600 / (sum(a["output_tokens"] for a in live) / len(cases)) == pytest.approx(fig.value)


def check_ledger(fig: Figure) -> None:
    runs = ("live-a-heldout-r1", "live-a-heldout-r2", "live-a-heldout-r3c-rerun")  # docs/m6x-faster-gpu-report.md
    spent = sum(float(r["cost_usd"]) for r in jsonl(fig.source) if r.get("run_id") in runs)
    requests = sum(json.loads((ROOT / f"results/live/{r}/summary.json").read_text())["requests"] for r in runs)
    assert spent / requests == pytest.approx(fig.value)
    assert f"{fig.value:.5f}" == "0.00177"  # the report's "arm A's cost per case, $0.00177"


def check_measured(fig: Figure) -> None:
    path = ROOT / fig.source
    if " + " in fig.source:
        check_capacity(fig)
    elif fig.source.endswith("spend-ledger.jsonl"):
        check_ledger(fig)
    elif fig.source.endswith(".json") and not fig.where.startswith("sum of") and not fig.where.endswith("(count)"):
        assert float(walk(json.loads(path.read_text(encoding="utf-8")), fig.where)) == fig.value, fig
    elif fig.where.endswith("(count)"):
        assert len(walk(json.loads(path.read_text(encoding="utf-8")), fig.where.removesuffix(" (count)"))) == fig.value
    elif fig.where.startswith("sum of pairs.*."):
        key = fig.where.removeprefix("sum of pairs.*.")
        pairs = json.loads(path.read_text(encoding="utf-8"))["pairs"]
        assert sum(p[key] for p in pairs) == fig.value
    elif fig.where.startswith("sum of"):  # a draft rate: the summed drafts over the arm's requests
        arm = fig.where.split()[2].split("_")[0]
        data = json.loads(path.read_text(encoding="utf-8"))
        assert sum(p[f"{arm}_drafts"] for p in data["pairs"]) / data[arm]["requests"] == pytest.approx(fig.value)
    else:
        raise AssertionError(f"no check for {fig}")


def check_assumption(fig: Figure) -> None:
    if fig.source == "input":
        return
    text = (ROOT / fig.source).read_text(encoding="utf-8")
    if fig.source == "targets.yaml":
        assert re.search(rf"^target:\n(?:  .*\n)*?  value: {fig.value}\n", text, re.M)
    else:
        assert fig.where in text, fig


@pytest.mark.parametrize(
    "inputs", ALL, ids=lambda i: f"{i.properties}-{i.option}-{i.pattern}-{i.schedule}-{i.capacity}"
)
def test_every_number_on_every_line_is_one_of_its_figures(inputs: Inputs) -> None:
    for line in build(inputs).lines():
        allowed: set[str] = set()
        for fig in line.figures:
            allowed |= model.renderings(fig)
        for part in (line.label, line.text, line.note):
            for token in NUMBER.findall(NOT_A_FIGURE.sub("", part)):
                assert token in allowed, f"{line.label}: {token!r} in {part!r} has no figure"


def test_every_figure_traces_to_its_file() -> None:
    seen: dict[tuple[str, str, float], Figure] = {}
    for inputs in ALL:
        for line in build(inputs).lines():
            for fig in line.figures:
                seen[(fig.source, fig.where, fig.value)] = fig
    kinds = {f.kind for f in seen.values()}
    assert kinds == {"measured", "assumption", "projection"}
    for fig in seen.values():
        if fig.kind == "measured":
            check_measured(fig)
        elif fig.kind == "assumption":
            check_assumption(fig)
        else:  # projections are arithmetic in model.py on the cost model; checked in test_model.py
            assert fig.source in {"scripts/serving_cost_model.py", "results/compare/a-vs-b-heldout.json"}, fig


def test_the_measured_files_are_published_aggregates_not_sealed_cases() -> None:
    for inputs in ALL[:40]:
        for line in build(inputs).lines():
            for fig in line.figures:
                assert "eval/sealed" not in fig.source and "_sealed_work" not in fig.source
                assert not fig.source.endswith(("results.jsonl", "labels.jsonl")), fig
