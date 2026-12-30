import argparse
from enum import IntEnum
from pathlib import Path

import pytest

from fmvcore import contract
from fmvcore.exits import Exit

PLAYERS = ("neogeo", "smsgg")


def wanted(section, player):
    shared = contract.load()[section]
    items = dict(shared) if isinstance(shared, dict) else dict.fromkeys(shared)
    for entry in contract.load()["forced"]:
        if entry["section"] == section and entry["player"] == player:
            items[entry["item"]] = entry.get("value")
    return items


def parser_for(player, without=(), extra=(), changed=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    for name, default in {**wanted("flags", player), **(changed or {})}.items():
        if name not in without:
            parser.add_argument(name, default=Path("build") if default == "build" else default)
    for name in extra:
        parser.add_argument(name)
    return parser


def header_for(player, without=(), extra=(), results=None):
    functions = [name for name in wanted("functions", player) if name not in without]
    fields = [name for name in wanted("options", player) if name not in without]
    codes = wanted("results", player) if results is None else results
    return "\n".join(
        [
            "typedef enum {",
            ",\n".join(f"    {name} = {value}" for name, value in codes.items()),
            "} fmv_result;",
            "typedef int (*fmv_skip_fn)(void *user);",
            "typedef struct {",
            *(f"    uint8_t {name};" for name in [*fields, *extra]),
            "} fmv_options;",
            *(f"void {name}(fmv_player *player,\n    int on);" for name in [*functions, *extra]),
        ]
    )


def controls_for(player, without=(), changed=None):
    loaded = contract.load()
    consoles = loaded["players"][player]
    rows = [
        f"| {item['action']} | {' | '.join(item['buttons'][name] for name in consoles)} |"
        for item in loaded["controls"]
        if item["action"] not in without
    ]
    rows += [f"| {action} | {button} |" for action, button in (changed or {}).items()]
    head = f"| What it does | {' | '.join(consoles)} |"
    return "\n".join(["Words before.", "", head, "|:---|:---|", *rows, "", "Words after."])


class TestTheContractItself:
    @pytest.mark.parametrize("player", PLAYERS)
    def test_each_forced_difference_names_a_section_and_gives_a_reason(self, player):
        # Arrange
        loaded = contract.load()

        # Act
        wrong = [
            entry["item"]
            for entry in loaded["forced"]
            if entry["player"] == player
            and (entry["section"] not in loaded or not entry["reason"].endswith("."))
        ]

        # Assert
        assert wrong == []

    def test_each_control_that_differs_between_consoles_says_why(self):
        # Arrange
        controls = contract.load()["controls"]

        # Act
        silent = [
            control["action"]
            for control in controls
            if len(set(control["buttons"].values())) > 1 and not control["why"]
        ]

        # Assert
        assert silent == []

    def test_the_exit_codes_are_the_cores_own(self):
        # Arrange
        codes = Exit

        # Act
        apart = contract.exits("neogeo", codes)

        # Assert
        assert apart == []


@pytest.mark.parametrize("player", PLAYERS)
class TestTheFlags:
    def test_a_parser_that_keeps_the_contract_has_nothing_to_report(self, player):
        # Arrange
        parser = parser_for(player)

        # Act
        apart = contract.flags(player, parser)

        # Assert
        assert apart == []

    def test_a_missing_flag_is_named(self, player):
        # Arrange
        parser = parser_for(player, without=("--fps",))

        # Act
        apart = contract.flags(player, parser)

        # Assert
        assert apart == [f"flags: {player} lacks --fps"]

    def test_a_flag_nobody_declared_is_named(self, player):
        # Arrange
        parser = parser_for(player, extra=("--sparkle",))

        # Act
        apart = contract.flags(player, parser)

        # Assert
        assert apart == [f"flags: {player} has --sparkle, which the contract does not declare"]

    def test_another_default_is_named_with_both_values(self, player):
        # Arrange
        parser = parser_for(player, changed={"--dither": 0.5})

        # Act
        apart = contract.flags(player, parser)

        # Assert
        assert apart == [f"flags: {player} has --dither as 0.5, the contract says 1.0"]


class TestAnExitCodeThatMoved:
    def test_it_is_named_with_both_values(self):
        # Arrange
        moved = IntEnum(
            "moved",
            {
                "DONE": 0,
                "BAD_REQUEST": 1,
                "DOES_NOT_FIT": 3,
                "LIMIT_BROKEN": 4,
                "TOOL_FAILED": 5,
            },
        )

        # Act
        apart = contract.exits("smsgg", moved)

        # Assert
        assert apart == ["exits: smsgg has BAD_REQUEST as 1, the contract says 2"]


@pytest.mark.parametrize("player", PLAYERS)
class TestTheLibrary:
    def test_a_header_that_keeps_the_contract_has_nothing_to_report(self, player):
        # Arrange
        header = header_for(player)

        # Act
        apart = [
            *contract.functions(player, header),
            *contract.options(player, header),
            *contract.results(player, header),
        ]

        # Assert
        assert apart == []

    def test_a_missing_function_is_named(self, player):
        # Arrange
        header = header_for(player, without=("fmv_seek",))

        # Act
        apart = contract.functions(player, header)

        # Assert
        assert apart == [f"functions: {player} lacks fmv_seek"]

    def test_a_function_nobody_declared_is_named(self, player):
        # Arrange
        header = header_for(player, extra=("fmv_sparkle",))

        # Act
        apart = contract.functions(player, header)

        # Assert
        assert apart == [
            f"functions: {player} has fmv_sparkle, which the contract does not declare"
        ]

    def test_a_missing_option_is_named(self, player):
        # Arrange
        header = header_for(player, without=("menu",))

        # Act
        apart = contract.options(player, header)

        # Assert
        assert apart == [f"options: {player} lacks menu"]

    def test_a_result_with_another_value_is_named(self, player):
        # Arrange
        header = header_for(player, results={**wanted("results", player), "FMV_CORRUPT": 9})

        # Act
        apart = contract.results(player, header)

        # Assert
        assert apart == [f"results: {player} has FMV_CORRUPT as 9, the contract says 2"]

    def test_a_header_with_no_results_lacks_every_one(self, player):
        # Arrange
        header = "void fmv_play(void);"

        # Act
        apart = contract.results(player, header)

        # Assert
        assert apart == [f"results: {player} lacks {name}" for name in wanted("results", player)]


class TestTheBuildSwitches:
    def test_a_fragment_that_sets_both_has_nothing_to_report(self):
        # Arrange
        fragment = "FMV_AUDIO ?= yes\nFMV_MENU ?= no\nFMV_FIRST_BANK ?= 0\nFMV_DIR := fmv\n"

        # Act
        apart = contract.switches("neogeo", fragment)

        # Assert
        assert apart == []

    def test_another_default_is_named(self):
        # Arrange
        fragment = "FMV_AUDIO ?= no\nFMV_MENU ?= no\nFMV_FIRST_BANK ?= 0\n"

        # Act
        apart = contract.switches("neogeo", fragment)

        # Assert
        assert apart == ["switches: neogeo has FMV_AUDIO as 'no', the contract says 'yes'"]


class TestTheMenu:
    def test_the_parts_in_order_have_nothing_to_report(self):
        # Arrange
        parts = ("edge", "bar", "panel", "text", "panel")

        # Act
        apart = contract.menu("smsgg", parts)

        # Assert
        assert apart == []

    def test_parts_in_another_order_are_named(self):
        # Arrange
        parts = ("edge", "text", "panel", "bar", "panel")

        # Act
        apart = contract.menu("smsgg", parts)

        # Assert
        assert apart == [
            "menu: smsgg has edge, text, panel, bar, panel"
            " where the contract has edge, bar, panel, text, panel"
        ]

    def test_a_missing_part_is_named(self):
        # Arrange
        parts = ("edge", "panel", "text", "panel")

        # Act
        apart = contract.menu("neogeo", parts)

        # Assert
        assert apart == ["menu: neogeo lacks bar"]


class TestTheReadmeHeadings:
    def test_the_same_headings_have_nothing_to_report(self):
        # Arrange
        readme = "\n".join(
            ["# A player", *contract.load()["headings"], "```bash", "## no heading", "```"]
        )

        # Act
        apart = contract.headings("neogeo", readme)

        # Assert
        assert apart == []

    def test_a_missing_and_an_extra_heading_are_both_named(self):
        # Arrange
        kept = [line for line in contract.load()["headings"] if line != "### Running it"]
        readme = "\n".join([*kept, "## Sparkle"])

        # Act
        apart = contract.headings("neogeo", readme)

        # Assert
        assert apart == [
            "headings: neogeo lacks ### Running it",
            "headings: neogeo has ## Sparkle, which the contract does not declare",
        ]


@pytest.mark.parametrize("player", PLAYERS)
class TestTheControlsTable:
    def test_the_same_table_has_nothing_to_report(self, player):
        # Arrange
        readme = controls_for(player)

        # Act
        apart = contract.controls(player, readme)

        # Assert
        assert apart == []

    def test_a_missing_row_is_named(self, player):
        # Arrange
        readme = controls_for(player, without=("Sound on and off",))

        # Act
        apart = contract.controls(player, readme)

        # Assert
        assert apart == [f"controls: {player} lacks Sound on and off"]

    def test_a_row_nobody_declared_is_named(self, player):
        # Arrange
        readme = controls_for(player, changed={"Sparkle": "Up"})

        # Act
        apart = contract.controls(player, readme)

        # Assert
        assert apart == [f"controls: {player} has Sparkle, which the contract does not declare"]

    def test_a_readme_with_no_table_lacks_every_control(self, player):
        # Arrange
        readme = "Words."

        # Act
        apart = contract.controls(player, readme)

        # Assert
        assert apart == [
            f"controls: {player} lacks {item['action']}" for item in contract.load()["controls"]
        ]


class TestADifferenceThatRemovesAnItem:
    def test_a_player_declared_without_an_item_may_leave_it_out(self, tmp_path, monkeypatch):
        # Arrange
        fragment = "FMV_AUDIO ?= yes\n"
        loaded = contract.load()
        lacking = {
            "section": "switches",
            "player": "neogeo",
            "change": "lacks",
            "item": "FMV_MENU",
            "reason": "A test.",
        }
        changed = tmp_path / "contract.json"
        changed.write_text(contract.json.dumps({**loaded, "forced": [lacking]}))
        monkeypatch.setattr(contract, "PATH", changed)

        # Act
        apart = contract.switches("neogeo", fragment)

        # Assert
        assert apart == []
