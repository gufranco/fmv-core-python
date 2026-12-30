from __future__ import annotations

import argparse
import json
import re
from collections.abc import Iterable, Mapping, Sequence
from enum import IntEnum
from pathlib import Path
from typing import Final, NotRequired, TypedDict

PATH: Final = Path(__file__).with_name("contract.json")
CONTROLS_HEADER: Final = "What it does"
FENCE: Final = "```"
HEADING: Final = re.compile(r"#{2,3} \S.*")
BLOCK: Final = r"typedef {kind}[^{{;]*\{{(?P<body>[^{{}}]*)\}}\s*{name}\s*;"
FUNCTION: Final = re.compile(
    r"^[A-Za-z_][\w \t]*?[ \t*]+(fmv_\w+)\([^;{}]*\)[^;{}]*;", re.MULTILINE
)
RESULT: Final = re.compile(r"(FMV_\w+)\s*=\s*(\d+)")
FIELD: Final = re.compile(r"(\w+)\s*;")
SWITCH: Final = re.compile(r"^(FMV_\w+)\s*\?=\s*(\S+)", re.MULTILINE)

Value = str | float | bool | None


class Control(TypedDict):
    action: str
    buttons: dict[str, str]
    why: str


class Forced(TypedDict):
    section: str
    player: str
    change: str
    item: str
    reason: str
    value: NotRequired[Value]


class Contract(TypedDict):
    players: dict[str, list[str]]
    controls: list[Control]
    flags: dict[str, Value]
    exits: dict[str, int]
    menu: list[str]
    headings: list[str]
    functions: list[str]
    results: dict[str, int]
    options: list[str]
    switches: dict[str, str]
    forced: list[Forced]


def load() -> Contract:
    contract: Contract = json.loads(PATH.read_text())
    return contract


def flags(player: str, parser: argparse.ArgumentParser) -> list[str]:
    found = {
        name: _plain(action.default)
        for action in parser._actions
        for name in action.option_strings
        if name.startswith("--") and name != "--help"
    }
    return _apart("flags", player, load()["flags"], found)


def exits(player: str, codes: type[IntEnum]) -> list[str]:
    found = {code.name: code.value for code in codes}
    return _apart("exits", player, load()["exits"], found)


def results(player: str, header: str) -> list[str]:
    body = _block(header, kind="enum", name="fmv_result")
    found = {name: int(value) for name, value in RESULT.findall(body)}
    return _apart("results", player, load()["results"], found)


def switches(player: str, build: str) -> list[str]:
    found = {name: str(value) for name, value in SWITCH.findall(build)}
    return _apart("switches", player, load()["switches"], found)


def functions(player: str, header: str) -> list[str]:
    return _names("functions", player, load()["functions"], FUNCTION.findall(header))


def options(player: str, header: str) -> list[str]:
    body = _block(header, kind="struct", name="fmv_options")
    return _names("options", player, load()["options"], FIELD.findall(body))


def menu(player: str, parts: Sequence[str]) -> list[str]:
    return _in_order("menu", player, load()["menu"], parts)


def headings(player: str, readme: str) -> list[str]:
    found: list[str] = []
    fenced = False
    for line in readme.splitlines():
        fenced ^= line.startswith(FENCE)
        if not fenced and HEADING.fullmatch(line):
            found.append(line)
    return _in_order("headings", player, load()["headings"], found)


def controls(player: str, readme: str) -> list[str]:
    contract = load()
    consoles = contract["players"][player]
    wanted = {
        control["action"]: " | ".join(control["buttons"][console] for console in consoles)
        for control in contract["controls"]
    }
    rows = _table(readme, f"| {CONTROLS_HEADER} | {' | '.join(consoles)} |")
    found = {cells[0]: " | ".join(cells[1:]) for cells in rows}
    return _apart("controls", player, wanted, found)


def _table(text: str, header: str) -> list[list[str]]:
    lines = text.splitlines()
    if header not in lines:
        return []
    body = lines[lines.index(header) + 2 :]
    ends = next((at for at, line in enumerate(body) if not line.startswith("|")), len(body))
    return [[cell.strip() for cell in line.strip("|").split("|")] for line in body[:ends]]


def _block(header: str, *, kind: str, name: str) -> str:
    found = re.search(BLOCK.format(kind=kind, name=name), header)
    return found["body"] if found else ""


def _plain(default: object) -> Value:
    if default is None or isinstance(default, bool | float | int):
        return default
    return str(default)


def _names(section: str, player: str, shared: Iterable[str], found: Iterable[str]) -> list[str]:
    return _apart(section, player, dict.fromkeys(shared), dict.fromkeys(found))


def _in_order(section: str, player: str, shared: Sequence[str], found: Sequence[str]) -> list[str]:
    apart = _names(section, player, shared, found)
    kept = [item for item in found if item in shared]
    wanted = [item for item in shared if item in found]
    if apart or kept == wanted:
        return apart
    return [f"{section}: {player} has {', '.join(kept)} where the contract has {', '.join(wanted)}"]


def _apart(
    section: str, player: str, shared: Mapping[str, object], found: Mapping[str, object]
) -> list[str]:
    wanted = _with_forced(section, player, shared)
    missing = [f"{section}: {player} lacks {item}" for item in wanted if item not in found]
    extra = [
        f"{section}: {player} has {item}, which the contract does not declare"
        for item in found
        if item not in wanted
    ]
    other = [
        f"{section}: {player} has {item} as {found[item]!r}, the contract says {value!r}"
        for item, value in wanted.items()
        if item in found and value is not ... and found[item] != value
    ]
    return [*missing, *extra, *other]


def _with_forced(section: str, player: str, shared: Mapping[str, object]) -> dict[str, object]:
    wanted = dict(shared)
    for entry in load()["forced"]:
        if (entry["section"], entry["player"]) != (section, player):
            continue
        if entry["change"] == "lacks":
            del wanted[entry["item"]]
        else:
            wanted[entry["item"]] = entry.get("value", ...)
    return wanted
