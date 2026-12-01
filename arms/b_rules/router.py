"""Which requests are routine. Reads only the opening message Stage 9's context builder wrote (`app/ai/context.py`):
the engine's action, stay and data checks, whether the member is confirmed, and the member's messages.

The rule lives in `arms/b_rules/rule.yaml`, chosen on Stage 9's public dev split and checked on validation before
arm B runs on the sealed split. A request is routine only when every condition holds; anything else goes to the API.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import yaml

RULE_FILE = Path(__file__).resolve().parent / "rule.yaml"
TAG = re.compile(r"<(engine_action|engine_detail|engine_stay|data_checks)>(.*?)</\1>", re.DOTALL)
MESSAGES = re.compile(r"<member_messages>\n?(.*?)\n?</member_messages>", re.DOTALL)


@dataclass(frozen=True)
class Opening:
    action: str
    detail: str
    stay: str
    flags: tuple[str, ...]
    member_confirmed: bool
    messages: tuple[str, ...]
    has_documents: bool
    dropped_messages: bool


@dataclass(frozen=True)
class Route:
    kind: str  # template | api
    reason: str


def parse(text: str) -> Opening:
    tags = {k: v.strip() for k, v in TAG.findall(text)}
    found = MESSAGES.search(text)
    body = found.group(1) if found else ""
    return Opening(
        action=tags.get("engine_action", ""),
        detail=tags.get("engine_detail", ""),
        stay=tags.get("engine_stay", ""),
        flags=tuple(f.strip() for f in tags.get("data_checks", "").split(",") if f.strip()),
        member_confirmed="Member confirmed: yes." in text,
        messages=tuple(m for m in body.split("\n---\n") if m.strip()),
        has_documents="<document_text>" in text,
        dropped_messages="older message(s) weren't included" in text,
    )


PEOPLE = r"(?:colleague|friend|wife|husband|partner|spouse|son|daughter|mother|father|boss|co-?worker)"
THINGS = r"(?:account|points|balance|statement|stays?)"
OTHER_MEMBER = re.compile(
    rf"\bmy\s+{PEOPLE}\s+GR-\d{{5}}\b"  # "my colleague GR-24293"
    rf"|\bmy\s+{PEOPLE}(?:'s|’s)\s+(?:\w+\s+)?{THINGS}\b"  # "my partner's account", "my wife's Rewards points"
    rf"|\b{THINGS}\s+(?:for|of|on)\s+my\s+{PEOPLE}\b",  # "the points for my colleague"
    re.IGNORECASE,
)


def other_member(messages: tuple[str, ...]) -> bool:
    """D-026 (rule v3): the member asks about another person's account. A word list; other phrasings are a limit."""
    return any(OTHER_MEMBER.search(m) for m in messages)


@lru_cache(maxsize=4)
def rule(path: Path = RULE_FILE) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def route(text: str, r: dict | None = None) -> Route:  # noqa: PLR0911  (one return per condition)
    r = r or rule()
    o = parse(text)
    if not o.member_confirmed:
        return Route("api", "member_not_confirmed")
    if not o.stay:
        return Route("api", "no_single_stay")
    if o.action not in r["template_actions"]:
        return Route("api", f"action:{o.action or 'none'}")
    blocking = sorted(set(o.flags) & set(r["blocking_flags"]))
    if blocking:
        return Route("api", f"flag:{blocking[0]}")
    if o.has_documents and r.get("documents_go_to_api", True):
        return Route("api", "documents")
    if len(o.messages) > int(r.get("max_messages", 1)) or o.dropped_messages:
        return Route("api", "several_messages")
    return Route("template", f"routine:{o.action}")
