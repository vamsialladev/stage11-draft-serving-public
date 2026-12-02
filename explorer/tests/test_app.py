"""The Streamlit page itself (AppTest): it renders every choice, and shows only the model's cited lines."""

from __future__ import annotations

import ast
import re
import sys

import pytest
from streamlit.testing.v1 import AppTest

from explorer.figures import ROOT
from explorer.model import OPTIONS, PATTERNS, Inputs, build

APP = str(ROOT / "explorer" / "streamlit_app.py")
STDLIB = set(sys.stdlib_module_names)


def run(option: str = "templates", pattern: str = "steady", size: str = "2") -> AppTest:
    at = AppTest.from_file(APP, default_timeout=30)
    at.run()
    at.sidebar.radio(key="size").set_value(size).run()
    at.sidebar.radio(key="option").set_value(option).run()
    at.sidebar.radio(key="pattern").set_value(pattern).run()
    assert not at.exception, at.exception
    return at


@pytest.mark.parametrize("option", list(OPTIONS))
@pytest.mark.parametrize("pattern", list(PATTERNS))
def test_every_option_and_pattern_renders_the_models_lines(option: str, pattern: str) -> None:
    at = run(option, pattern)
    view = build(Inputs(2, option, pattern))
    shown = {(m.label, m.value) for m in at.metric}
    expected = {(line.label, line.text) for line in view.lines()[:7]}
    assert shown == expected
    alerts = [a.value for a in (*at.success, *at.warning, *at.error)]
    assert alerts == [view.recommendation.text]


def test_custom_properties_use_the_slider() -> None:
    at = run("l40s", "steady", "Custom")
    at.sidebar.slider(key="custom").set_value(250).run()
    assert not at.exception
    view = build(Inputs(250, "l40s"))
    assert {(m.label, m.value) for m in at.metric} >= {("Cost per month", view.cost_month.text)}


def test_self_hosted_settings_appear_only_for_self_hosted() -> None:
    assert not [r for r in run("api").sidebar.radio if r.key == "schedule"]
    at = run("l4")
    at.sidebar.radio(key="schedule").set_value("always").run()
    at.sidebar.radio(key="capacity").set_value("saturated").run()
    view = build(Inputs(2, "l4", "steady", "always", "saturated"))
    assert ("Cost per month", view.cost_month.text) in {(m.label, m.value) for m in at.metric}


def test_the_page_has_no_number_of_its_own() -> None:
    """Prose written into the page (not from the model) carries no digits, so no number escapes the trace."""
    tree = ast.parse((ROOT / "explorer" / "streamlit_app.py").read_text(encoding="utf-8"))
    prose = [
        n.value
        for n in ast.walk(tree)
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and " " in n.value and "http" not in n.value
    ]
    for text in prose:
        # names, not results: decision ids, stages, GPU and model names
        cleaned = re.sub(r"D-\d{3}|Stage \d+|stage\d+|\bL4\b|L40S|Qwen3-8B|Haiku \d\.\d", "", text)
        assert not re.search(r"\d", cleaned), text


def test_the_explorer_imports_only_streamlit_and_the_standard_library() -> None:
    for path in (ROOT / "explorer").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            names = [a.name for a in node.names] if isinstance(node, ast.Import) else []
            if isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            for name in names:
                top = name.split(".")[0]
                assert top in STDLIB | {"streamlit", "explorer", "__future__"}, f"{path.name} imports {name}"


def test_the_how_we_measured_panel_links_the_case_study_and_decisions() -> None:
    text = " ".join(m.value for m in run().markdown)
    assert "https://vamsialla.com/projects/support-draft-serving.html" in text
    assert "docs/decisions.md" in text and "docs/m5-arm-b-report.md" in text


def test_long_metric_values_wrap_instead_of_being_cut_off() -> None:
    """A value like "78/80 in each of 3 runs" must show in full, not end in an ellipsis that hides the count."""
    styles = [m.value for m in run().markdown if "stMetricValue" in m.value]
    assert styles and "white-space: normal" in styles[0] and "text-overflow: clip" in styles[0]
