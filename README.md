# Economic Player Agent

[![ci](https://github.com/MKaganUlker/economic-player-agent/actions/workflows/tests.yml/badge.svg)](https://github.com/MKaganUlker/economic-player-agent/actions/workflows/tests.yml)

An experiment: a local LLM plays a person in a small simulated economy and picks one action a month.
The part worth reading is the gate between the model and the simulation, because a language model
sometimes returns text, a missing field or a negative amount where a decision was expected.

```
state -> prompt -> local LLM (Ollama) -> parse_reply (Pydantic) -> action -> next month
                        ^                       |
                        +-- error message ------+   one retry, then the month is skipped
```

## What happens to a bad reply

| Reply | Result |
|---|---|
| Not JSON, or JSON inside a code block | Rejected; the model sees its reply and the error, and gets one more try |
| Missing field, or a number sent as text | Same |
| Negative amount, unknown asset, made-up project | Same; no money moves |
| Second bad reply in a month | The month is skipped and counted |

There is one retry on purpose: more would hide how often the model is wrong. The run ends with the
number of rejected replies and skipped months. Every check comes before any money moves.

## The world

- **Player:** cash, salary, expenses, investments, capabilities, side projects
- **Economy:** inflation, stock return and unemployment drift a little at random every month
- **Actions:** invest, develop a capability, start a side project, cut expenses, wait

## Run

Needs [Ollama](https://ollama.com) and a model; set its name in `config.py`.

```bash
pip install -r requirements.txt
python main.py               # 12 months
python -m pytest -q tests    # fake replies, no model needed
```

## Known limits

This is an unfinished experiment, and its results say nothing about how good a model is at managing money:

- Capabilities and side projects cost money but never pay back, so the long-term choices the prompt
  encourages always lose.
- Only stock return changes the outcome; inflation and unemployment are shown to the model but have no effect.
- Runs are not reproducible, because the random changes have no fixed seed.
- Memory records capability choices only, not investments or rejected actions.
- There is no comparison with simple rules yet.

For an agent with a measured evaluation, see
[support-agent-evals](https://github.com/MKaganUlker/support-agent-evals).

## How it was built

The validation and its tests were written with AI coding agents (Claude Code).
