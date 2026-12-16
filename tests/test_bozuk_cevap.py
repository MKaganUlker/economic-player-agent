"""The model's reply is untrusted input: a bad one must not stop the run or touch the money."""

import json

import pytest

from models.economy import create_economy
from models.player import create_player
from simulation.simulator import Simulator

START = 50_000
MONTHLY = (40_000 - 25_000) / 12  # salary minus expenses, added at the end of every month


class FakeAgent:
    """Stands in for the LLM and always gives the same reply."""

    def __init__(self, reply):
        self.reply = reply

    def decide(self, *args, **kwargs):
        return self.reply


def play_one_month(reply):
    if not isinstance(reply, str):
        reply = json.dumps(reply)
    simulator = Simulator(create_player(), create_economy(), months=1)
    simulator.agent = FakeAgent(reply)
    simulator.run()
    return simulator


def assert_money_untouched(simulator):
    assert simulator.player.cash == pytest.approx(START + MONTHLY)
    assert simulator.player.investments == 0


@pytest.mark.parametrize(
    "reply",
    ["I think I should wait this month.", '```json\n{"action": "do_nothing"}\n```'],
    ids=["plain-text", "markdown-block"],
)
def test_1_reply_that_is_not_json_does_not_stop_the_run(reply):
    simulator = play_one_month(reply)
    assert len(simulator.history) == 1
    assert_money_untouched(simulator)


@pytest.mark.parametrize(
    "reply",
    [
        {"action": "do_nothing", "parameters": {}},
        {
            "thought": "invest",
            "action": "allocate_capital",
            "parameters": {"amount": "5000", "asset": "stocks"},
        },
    ],
    ids=["no-thought", "amount-is-text"],
)
def test_2_missing_field_or_wrong_type_does_not_stop_the_run(reply):
    assert len(play_one_month(reply).history) == 1


def test_3_negative_amount_creates_no_money():
    simulator = play_one_month(
        {
            "thought": "short",
            "action": "allocate_capital",
            "parameters": {"amount": -100_000, "asset": "stocks"},
        }
    )
    assert_money_untouched(simulator)


def test_4_unknown_asset_costs_nothing():
    simulator = play_one_month(
        {
            "thought": "gold",
            "action": "allocate_capital",
            "parameters": {"amount": 10_000, "asset": "gold"},
        }
    )
    assert_money_untouched(simulator)


def test_5_made_up_project_costs_nothing():
    simulator = play_one_month(
        {
            "thought": "moon",
            "action": "start_side_project",
            "parameters": {"project": "moon_base"},
        }
    )
    assert_money_untouched(simulator)
    assert simulator.player.projects == []


class ScriptedAgent:
    """Gives the listed replies in order and remembers what it was told."""

    def __init__(self, replies):
        self.replies = iter(replies)
        self.calls = []

    def decide(self, state, rejected=None, error=None):
        self.calls.append((rejected, error))
        return next(self.replies)


GOOD = json.dumps(
    {
        "thought": "invest",
        "action": "allocate_capital",
        "parameters": {"amount": 1000, "asset": "stocks"},
    }
)


def play(replies, months):
    simulator = Simulator(create_player(), create_economy(), months=months)
    simulator.agent = ScriptedAgent(replies)
    simulator.run()
    return simulator


def test_a_bad_reply_is_asked_again_once_with_its_error():
    simulator = play(["not json", GOOD], months=1)
    first, second = simulator.agent.calls
    assert first == (None, None)
    assert second[0] == "not json" and "Invalid JSON" in second[1]
    assert simulator.player.investments > 0
    assert simulator.history[0]["skipped"] is False


def test_two_bad_replies_skip_the_month_and_are_counted():
    simulator = play(["bad", "still bad", GOOD], months=1)
    assert len(simulator.agent.calls) == 2  # never a third question in the same month
    month = simulator.history[0]
    assert month["decision"]["action"] == "do_nothing"
    assert month["skipped"] is True and len(month["errors"]) == 2
    assert_money_untouched(simulator)


def test_twelve_months_of_bad_replies_still_finish():
    bad = [
        "hello",
        "",
        "[]",
        "null",
        "{",
        '{"action": "invest"}',
        '{"thought": "x", "action": "fly", "parameters": {}}',
        '{"thought": "x", "action": "allocate_capital", "parameters": {"amount": NaN}}',
        '{"thought": "x", "action": "allocate_capital", "parameters": null}',
        '{"thought": "x", "action": "develop_capability", "parameters": {}}',
        '{"thought": 1, "action": "do_nothing", "parameters": {}}',
        '{"thought": "x", "action": ["do_nothing"], "parameters": {}}',
    ]
    simulator = play([reply for reply in bad for _ in range(2)], months=12)
    assert [month["skipped"] for month in simulator.history] == [True] * 12
    assert simulator.player.cash == pytest.approx(START + 12 * MONTHLY)


@pytest.mark.parametrize(
    "action, parameters",
    [
        ("allocate_capital", {"amount": 5000, "asset": "stocks"}),
        ("develop_capability", {"capability": "cloud"}),
        ("start_side_project", {"project": "saas"}),
        ("optimize_lifestyle", {"area": "general"}),
        ("do_nothing", {}),
    ],
)
def test_every_example_from_the_prompt_is_accepted(action, parameters):
    month = play_one_month(
        {"thought": "x", "action": action, "parameters": parameters}
    ).history[0]
    assert month["errors"] == [] and month["decision"]["action"] == action
