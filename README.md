# Game Glitch Investigator

## Original Project

This project extends **Game Glitch Investigator** (Module 1). It began as a small
Streamlit number-guessing game that was deliberately full of bugs, and my original
goal was simply to find them, fix them, and understand why they happened. In its
fixed form it lets a player pick a difficulty, guess a secret number within a
limited number of attempts, and get higher/lower hints and a score along the way.

## Title and Summary

**Game Glitch Investigator: Agentic Hint Coach.**
The original game only ever said "higher" or "lower". This version adds a hint
coach that tracks everything the player has already learned and tells them exactly
where the secret can still be, for example *"The secret is between 11 and 49. Try 30
to cut the range in half."* Before any hint reaches the player, it is checked
against the real answer, and if the coach can't produce a correct hint it falls back
to the plain "higher/lower" message instead of guessing.

It matters because a hint that is *wrong* is worse than no hint: the original game's
hints lied to the player. This project is a small, concrete example of how to make an
automated helper trustworthy, by verifying its output and measuring how often it is
right, rather than just assuming it works. It needs no API keys, no network, and
costs nothing to run.

## Architecture Overview

The full diagram is in [system_diagram.mmd](system_diagram.mmd). In short:

1. **The player** types a guess into the Streamlit app (`app.py`).
2. **Game logic** (`logic_utils.py`) validates the input and decides the true outcome
   (Win, Too High, Too Low). Invalid input is rejected here and never costs an attempt.
3. **The hint coach** (`coach.py`) runs a four-step agentic loop:
   - **Plan:** compute the range the secret can still be in, from the guess history only.
   - **Act:** draft a hint from that range.
   - **Check:** verify the draft against the real secret and last outcome.
   - **Retry or fall back:** redo a failed draft up to 2 times, then show the plain hint.
4. **Logging** (`app_logging.py`) records each guess, accepted hint, rejected draft, and
   fallback to `logs/game.log`.
5. **Testing** (`tests/` and `simulate.py`) checks the AI's output automatically: unit
   tests, end-to-end app tests, and a simulation harness that plays thousands of games
   and grades every hint with an independent brute-force oracle.
6. **Humans** review the generated reliability report and the log, and tune the coach
   if numbers slip. The player also always gets a safe plain hint when the coach is unsure.

The coach is never given the secret while planning or drafting (a test enforces this).
The secret is used only in the check step.

## Setup Instructions

Requires **Python 3.10 to 3.13** (3.14+ may fail to install some dependencies).

1. Clone the repo and open a terminal **inside the project folder** (the one that
   contains `app.py`):
   ```bash
   git clone https://github.com/fashinao0130/ai110-module1show-gameglitchinvestigator-starter
   cd ai110-module1show-gameglitchinvestigator-starter
   ```
2. Create and activate a virtual environment:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate        # Windows: .venv\Scripts\activate
   ```
   When it works, your terminal prompt starts with `(.venv)`.
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. **Run the Streamlit app:**
   ```bash
   python -m streamlit run app.py
   ```
   Streamlit starts a local server and opens the game in your browser, usually at
   <http://localhost:8501>. If the browser doesn't open by itself, copy that address
   from the terminal output into your browser. (If Streamlit asks for an email on
   first launch, you can just press Enter to skip it.)
5. **Play:** pick a difficulty in the sidebar, type a guess, and click **Submit Guess**.
   Tick **Developer mode** in the sidebar to see the secret and debug info.
6. **Stop the app:** go back to the terminal and press `Ctrl+C`.
7. (Optional) Run the tests and the reliability simulation, with the virtual
   environment still active:
   ```bash
   python -m pytest -v
   python simulate.py
   ```

Next time, you only need to repeat the `cd`, `source .venv/bin/activate`, and
`python -m streamlit run app.py` steps; the install only has to happen once.

## Sample Interactions

These outputs were captured from the running app and coach, not written by hand.

**1. A normal game** (Normal difficulty, range 1 to 50, secret is 30)

| Player guesses | System responds |
|---|---|
| `50` | Go LOWER! 49 numbers are still possible. The secret is between 1 and 49. Try 25 to cut the range in half.<br>✓ Hint verified against the real answer.<br>You have 7 guesses left. Halving the range needs at most 6 more. |
| `10` | Go HIGHER! 39 numbers are still possible. The secret is between 11 and 49. Try 30 to cut the range in half.<br>✓ Hint verified against the real answer.<br>You have 6 guesses left. Halving the range needs at most 6 more. |
| `30` | You won! The secret was 30. Final score: 50 |

Each hint is narrower than the last because the coach remembers earlier guesses, and
the "verified" line appears only after the check step passes.

With **Developer mode** on, a "Coach trace" panel shows the plan, act, and check steps
for the latest hint (it never prints the secret). After the first guess above it shows:

```
PLAN: from the guess history, the secret is in 1 to 49.
ACT (draft 1): "49 numbers are still possible. The secret is between 1 and 49. Try 25 to cut the range in half."
CHECK: PASS, the draft matches the real answer.
Result: coach, retries: 0
```

If a draft fails the check, the trace shows the rejected draft, the reason, and any
retry or fallback. A fallback shows "⚠️ Coach was unsure, so this is a basic hint."
instead of the verified line. When the range needs more guesses than you have left,
the app adds a "Heads up" line.

**2. Bad input is rejected without costing an attempt**

| Player types | System responds | Attempts used |
|---|---|---|
| `3.9` | Enter a whole number (no decimals). | 0 |
| `abc` | That is not a number. | 0 |
| `99` | Guess must be between 1 and 50. | 0 |
| *(blank)* | Enter a guess. | 0 |

**3. The check step catching a bad hint** (Normal difficulty, range 1 to 50, secret is 30, player guessed 50)

A deliberately faulty drafter claims *"The secret is between 60 and 90"*, which would
send the player the wrong way. The check rejects it:

- **One bad draft, then a good one:** the coach retries and shows
  *"49 numbers are still possible. The secret is between 1 and 49. Try 25 to cut the range in half."* (logged as 1 retry).
- **Every draft bad:** after 3 failed drafts the coach gives up and shows the plain
  *"📉 Go LOWER!"* instead, and the reason is written to the log.

## Design Decisions

- **Rule-based coach, not an LLM.** I wanted the project to run for free, with no API
  keys to leak and no risk of an unexpected bill, and I wanted tests that give the same
  result every time. The trade-off is that the coach's "intelligence" is its plan, act,
  check loop and its measured reliability, not free-form language generation.
- **The coach can't see the secret while drafting.** Only the check step uses it. This
  makes the check meaningful, because it is judging the draft against information the
  drafter never had. The trade-off is that the coach can only narrow the range, not
  reason about patterns in how the secret was chosen.
- **Fall back instead of failing.** Any error or repeated bad draft produces the plain
  hint, so the game never crashes because of the coach. The trade-off is a less helpful
  hint in those rare cases.
- **Independent oracle for testing.** The simulation grades hints by brute force over
  every possible secret, not by reusing the coach's own check, so a mistake in the check
  can't hide itself. The trade-off is that the oracle is slower and only works because
  the game is small.
- **Guardrails.** Blank, non-numeric, decimal, and out-of-range guesses are rejected
  (decimals are no longer silently truncated), retries are capped at 2, and the secret
  is hidden unless Developer mode is on.
- **Fixed a leftover scoring bug.** A wrong guess now always costs 5 points; before,
  "Too High" could raise the score on even attempts.
- **Hard mode left as designed.** It gives 5 guesses for 1 to 100, which is tighter than
  perfect binary search needs. I left it because it is a difficulty choice, not a bug.

## Testing Summary

**At a glance:** 66 out of 66 automated tests passed. Across 12,854 simulated hints,
100% were sound and 100% were consistent. With 30% of drafts deliberately corrupted,
the check step caught the bad ones (16.7% retried, 1.6% fell back to the plain hint)
and no false hint reached the player, but the hints that did get through were less
precise (tightness fell from 100% to 82.5%). Every guess, rejected draft, and
fallback is logged to `logs/game.log` with the reason. I did not add confidence
scores or human evaluation; reliability is measured by automated tests, the
simulation, and logging.

**What worked**
- 66 automated tests pass, covering the game logic, the coach (including retry and
  fallback paths), the simulation thresholds, and the real Streamlit app run headlessly.
- The simulation graded 12,854 hints across every difficulty and four player strategies
  (random, edge-hugging, repeating, and following the coach): **100% sound** (the secret
  was always inside the stated range) and **100% consistent** (same history, same hint).
- In a stress test where 30% of drafts were deliberately corrupted, the check step
  retried 16.7% of drafts and fell back on 1.6%, and no false hint reached the player.
  Details are in [reports/reliability_report.md](reports/reliability_report.md).


**What I learned**
- The check step only catches hints that are *false*. A draft that is wrongly narrow but
  still contains the secret would pass, which shows up as lower "tightness" in the stress test.
- Even following every hint perfectly, Hard mode is only winnable about 37% of the time,
  so measuring the system also exposed a difficulty-balance question.

## Reflection

This project taught me that the hard part of using AI is not getting an answer, it is
knowing when to trust it. The original game "worked" while quietly giving wrong hints,
and the same risk applies to any automated helper, so the most valuable pieces turned out
to be the check step and the independent tests, not the hint-writing itself. It also
reminded me to start from what can go wrong (bad input, bad drafts, crashes) and design
the safe fallback first.


## Project Layout

| File | Purpose |
|---|---|
| `app.py` | Streamlit UI and game flow |
| `logic_utils.py` | Pure game logic: ranges, parsing, outcomes, scoring |
| `coach.py` | The agentic hint coach (plan, act, check, retry, fallback) |
| `app_logging.py` | Logging setup (writes `logs/game.log`) |
| `simulate.py` | Reliability harness and report generator |
| `tests/` | Unit, simulation, and headless end-to-end app tests |
| `reports/reliability_report.md` | Latest generated reliability report |
| `system_diagram.mmd` | System diagram (Mermaid) |
