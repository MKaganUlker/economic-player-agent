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
