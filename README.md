# 🎮 Game Glitch Investigator: Agentic Hint Coach

A Streamlit number-guessing game extended with an **agentic hint coach** and a
**reliability testing system**. After each wrong guess, the coach narrows down
where the secret can still be, and every hint is verified against the real
answer before the player sees it.

No API keys, no network calls, no cost. Everything runs locally.

## How the AI feature works

The coach is an agentic workflow: **plan, act, check, then retry or fall back**.

1. **Plan:** from the guess history alone, work out the range the secret can still be in.
2. **Act:** draft a hint, e.g. *"The secret is between 26 and 49. Try 37 to cut the range in half."*
3. **Check:** verify the draft against ground truth (the secret is inside the stated range, the suggestion is inside it, the direction matches the last guess, and the text actually states the range).
4. **Retry or fall back:** a failed draft is re-drafted up to 2 times. If it still fails, or anything crashes, the player gets the plain "Go HIGHER/LOWER" hint instead.

The coach is never given the secret while planning or drafting (a test enforces
this). The secret is used only in the check step. The hint is integrated into the
game: it is what the player sees after each guess, not a side output.

See [system_diagram.mmd](system_diagram.mmd) for components, data flow, and
where testing and humans check the AI's output.

## Setup

Requires **Python 3.10 to 3.13**. (Python 3.14+ may fail to install some dependencies.)

```bash
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
python -m streamlit run app.py
```

Pick a difficulty, type a guess, and click **Submit Guess**. Turn on
**Developer mode** in the sidebar to see the secret and debug info.

## Test and measure reliability

```bash
python -m pytest -v                 # 56 tests: logic, coach, simulation, and the real app
python simulate.py                  # 200 seeded games per difficulty x strategy
python simulate.py --games 500 --seed 7
```

`simulate.py` plays thousands of automated games (random, edge-hugging,
repeating, and follow-the-coach strategies) and grades every hint with an
**independent brute-force oracle**, not the coach's own check. It writes
[reports/reliability_report.md](reports/reliability_report.md) and exits non-zero
if soundness or consistency drops below 100%.

Metrics reported: soundness, tightness, consistency, fallback rate, retry rate,
and win rate. It also runs a **stress test** with a deliberately buggy drafter
to show the check step stopping false hints from reaching the player.

## Guardrails

- Blank, non-numeric, decimal (`3.9`, `nan`), and out-of-range guesses are rejected, and rejected input never costs an attempt.
- The coach never raises: any error falls back to the plain hint, and the game keeps going.
- Retries are capped, so there are no loops.
- A wrong guess always costs 5 points (a leftover bug let "Too High" raise the score).

## Logging

Everything is written to `logs/game.log` (gitignored): new games, each guess and
outcome, rejected input, every hint accepted, every draft rejected and why, and
every fallback, with stack traces for errors. Read the log to audit when and why
the coach gave up.

## Project layout

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI and game flow |
| `logic_utils.py` | Pure game logic: ranges, parsing, outcomes, scoring |
| `coach.py` | The agentic hint coach (plan, act, check, retry, fallback) |
| `app_logging.py` | Logging setup |
| `simulate.py` | Reliability harness and report generator |
| `tests/` | Unit tests, simulation thresholds, and headless end-to-end app tests |
| `reports/reliability_report.md` | Latest generated reliability report |
| `system_diagram.mmd` | System diagram (Mermaid) |

## Limitations

- The coach is **rule-based**, not a language model. Its "intelligence" is the plan, act, check loop and its measured reliability, not free-form text generation.
- The check can only catch hints that are *false*. A draft that is wrongly over-narrow but still contains the secret would pass (shown in the stress test as lower tightness).
- Hard mode allows 5 guesses for 1 to 100, but perfect binary search can need 7, so even a player following every hint wins only about a third of the time. That is a difficulty-tuning choice, not a coach bug.
- The simulated players are scripted strategies, not real humans.
