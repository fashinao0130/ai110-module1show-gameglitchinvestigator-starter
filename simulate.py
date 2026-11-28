"""Reliability harness for the hint coach.

Plays many seeded, automated games and grades every hint the player would have
seen against an INDEPENDENT oracle (brute force over every possible secret), not
against the coach's own check.

Run:  python simulate.py            (default 200 games per difficulty/strategy)
      python simulate.py --games 500 --seed 7
"""
import argparse
import logging
import random
import zlib
from pathlib import Path

from coach import Hint, draft_hint, generate_hint, plan
from logic_utils import check_guess, get_attempt_limit, get_range_for_difficulty

DIFFICULTIES = ["Easy", "Normal", "Hard"]
STRATEGIES = ["random", "edges", "repeat", "follow_coach"]

# Pass/fail thresholds (also enforced by tests/test_simulation.py).
MIN_SOUNDNESS = 1.0     # every hint shown must be true
MIN_CONSISTENCY = 1.0   # same history must always give the same hint


# ------------------------------------------------------------------ oracle
def candidates(moves, low, high):
    """Every secret that is consistent with the history (brute force)."""
    return [
        n for n in range(low, high + 1)
        if all(check_guess(g, n)[0] == o for g, o in moves)
    ]


def grade_hint(hint: Hint, moves, low, high, secret):
    """Return (sound, tight) for one hint, judged by brute force."""
    if hint.source == "fallback":
        # A fallback hint is sound when its direction matches ground truth.
        _, message = check_guess(moves[-1][0], secret)
        return hint.text == message, False
    cands = candidates(moves, low, high)
    sound = (
        hint.lo <= secret <= hint.hi
        and (hint.suggestion is None or hint.lo <= hint.suggestion <= hint.hi)
        and (hint.lo == hint.hi or (str(hint.lo) in hint.text and str(hint.hi) in hint.text))
    )
    tight = (hint.lo, hint.hi) == (min(cands), max(cands))
    return sound, tight


# -------------------------------------------------------------- strategies
def next_guess(strategy, rng, low, high, moves, last_hint, state):
    if strategy == "random":
        return rng.randint(low, high)
    if strategy == "edges":  # alternate the extremes, repeating them
        return low if len(moves) % 2 == 0 else high
    if strategy == "repeat":  # keep repeating the very first guess
        state.setdefault("first", rng.randint(low, high))
        return state["first"]
    if strategy == "follow_coach":
        if last_hint is not None and last_hint.suggestion is not None:
            return last_hint.suggestion
        lo, hi = plan(moves, low, high)
        return (lo + hi) // 2
    raise ValueError(f"unknown strategy {strategy}")


# ---------------------------------------------------------- faulty drafter
def faulty_drafter(rate):
    """A deliberately buggy drafter, to prove the CHECK step catches bad hints.

    Deterministic: whether a draft is corrupted depends only on the history and
    attempt number. A corrupted draft claims only the upper half of the range.
    """
    def drafter(moves, low, high, attempt=0):
        hint = draft_hint(moves, low, high, attempt)
        if hint.lo == hint.hi:
            return hint
        # crc32, not hash(): str hashes are randomized per process.
        if zlib.crc32(repr((moves, attempt)).encode()) % 100 < rate * 100:
            lo = (hint.lo + hint.hi) // 2 + 1
            mid = (lo + hint.hi) // 2
            return Hint(
                f"The secret is between {lo} and {hint.hi}. Try {mid} to cut the range in half.",
                lo, hint.hi, mid,
            )
        return hint
    return drafter


# -------------------------------------------------------------------- game
def play_game(difficulty, strategy, seed, drafter=draft_hint):
    rng = random.Random(seed)
    low, high = get_range_for_difficulty(difficulty)
    limit = get_attempt_limit(difficulty)
    secret = rng.randint(low, high)

    moves, last_hint, state = [], None, {}
    stats = dict(hints=0, sound=0, tight=0, fallback=0, retried=0,
                 consistent=0, won=False, attempts=0)

    for _ in range(limit):
        guess = next_guess(strategy, rng, low, high, moves, last_hint, state)
        outcome, _ = check_guess(guess, secret)
        moves.append((guess, outcome))
        stats["attempts"] += 1
        if outcome == "Win":
            stats["won"] = True
            break

        hint = generate_hint(moves, low, high, secret, drafter=drafter)
        again = generate_hint(moves, low, high, secret, drafter=drafter)
        sound, tight = grade_hint(hint, moves, low, high, secret)
        stats["hints"] += 1
        stats["sound"] += sound
        stats["tight"] += tight
        stats["fallback"] += hint.source == "fallback"
        stats["retried"] += hint.retries > 0
        stats["consistent"] += hint == again
        last_hint = hint
    return stats


def run_simulation(games=200, seed=0, drafter=draft_hint):
    """Play games for every difficulty x strategy. Returns (rows, totals)."""
    rows = []
    for d_i, difficulty in enumerate(DIFFICULTIES):
        for s_i, strategy in enumerate(STRATEGIES):
            agg = dict(hints=0, sound=0, tight=0, fallback=0, retried=0,
                       consistent=0, wins=0, games=games, win_attempts=0)
            for g in range(games):
                game_seed = seed * 1_000_003 + d_i * 100_000 + s_i * 10_000 + g
                s = play_game(difficulty, strategy, game_seed, drafter)
                for key in ("hints", "sound", "tight", "fallback", "retried", "consistent"):
                    agg[key] += s[key]
                agg["wins"] += s["won"]
                agg["win_attempts"] += s["attempts"] if s["won"] else 0
            agg.update(difficulty=difficulty, strategy=strategy)
            rows.append(agg)

    totals = {k: sum(r[k] for r in rows) for k in
              ("hints", "sound", "tight", "fallback", "retried", "consistent",
               "wins", "games", "win_attempts")}
    return rows, totals


def rate(num, den):
    return num / den if den else 1.0


def summarize(totals):
    return {
        "soundness": rate(totals["sound"], totals["hints"]),
        "tightness": rate(totals["tight"], totals["hints"]),
        "consistency": rate(totals["consistent"], totals["hints"]),
        "fallback_rate": rate(totals["fallback"], totals["hints"]),
        "retry_rate": rate(totals["retried"], totals["hints"]),
        "win_rate": rate(totals["wins"], totals["games"]),
        "avg_attempts_on_win": rate(totals["win_attempts"], totals["wins"]) if totals["wins"] else 0.0,
    }


# ------------------------------------------------------------------ report
def pct(x):
    return f"{x * 100:.1f}%"


def render_report(games, seed, rows, totals, faulty_rows, faulty_totals, fault_rate):
    s, f = summarize(totals), summarize(faulty_totals)
    out = [
        "# Reliability Report: Hint Coach",
        "",
        f"Seeded simulation: {games} games per difficulty x strategy, seed {seed}. "
        "Every hint is graded by a brute-force oracle that is independent of the coach.",
        "",
        "## Overall",
        "",
        "| Metric | Result | Meaning |",
        "|---|---|---|",
        f"| Hints graded | {totals['hints']} | hints the player would have seen |",
        f"| Soundness | {pct(s['soundness'])} | hint is true: secret inside stated range (target 100%) |",
        f"| Tightness | {pct(s['tightness'])} | range equals the exact set of possible secrets |",
        f"| Consistency | {pct(s['consistency'])} | same history gives the same hint (target 100%) |",
        f"| Fallback rate | {pct(s['fallback_rate'])} | coach gave up, plain hint shown |",
        f"| Retry rate | {pct(s['retry_rate'])} | first draft rejected by the check |",
        f"| Win rate | {pct(s['win_rate'])} | across all strategies, incl. deliberately bad ones |",
        "",
        "## By difficulty and strategy",
        "",
        "| Difficulty | Strategy | Hints | Soundness | Tightness | Fallback | Win rate |",
        "|---|---|---|---|---|---|---|",
    ]
    for r in rows:
        out.append(
            f"| {r['difficulty']} | {r['strategy']} | {r['hints']} | "
            f"{pct(rate(r['sound'], r['hints']))} | {pct(rate(r['tight'], r['hints']))} | "
            f"{pct(rate(r['fallback'], r['hints']))} | {pct(rate(r['wins'], r['games']))} |"
        )
    out += [
        "",
        f"## Stress test: buggy drafter ({int(fault_rate * 100)}% of drafts corrupted)",
        "",
        "A deliberately faulty drafter claims the wrong half of the range. "
        "This shows what the CHECK step buys: bad drafts are retried or replaced "
        "by the plain fallback instead of reaching the player.",
        "",
        "| Metric | Result |",
        "|---|---|",
        f"| Soundness of hints shown | {pct(f['soundness'])} |",
        f"| Retry rate (check caught a bad draft) | {pct(f['retry_rate'])} |",
        f"| Fallback rate | {pct(f['fallback_rate'])} |",
        f"| Tightness | {pct(f['tightness'])} |",
        "",
        "Known limit: the check can only catch a hint that is *false*. A corrupted "
        "draft that happens to still contain the secret (it narrowed further than "
        "the evidence supports) passes, which is why tightness drops while "
        "soundness stays at 100%.",
        "",
    ]
    return "\n".join(out)


def main():
    parser = argparse.ArgumentParser(description="Hint coach reliability harness")
    parser.add_argument("--games", type=int, default=200)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--fault-rate", type=float, default=0.3)
    parser.add_argument("--report", default="reports/reliability_report.md")
    args = parser.parse_args()

    # Thousands of simulated hints would bury real gameplay entries in the log.
    # (Each get_logger() call sets its own level, so silence the coach directly.)
    logging.getLogger("glitch.coach").setLevel(logging.CRITICAL)

    rows, totals = run_simulation(args.games, args.seed)
    f_rows, f_totals = run_simulation(args.games, args.seed, faulty_drafter(args.fault_rate))
    report = render_report(args.games, args.seed, rows, totals, f_rows, f_totals, args.fault_rate)

    path = Path(__file__).resolve().parent / args.report
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(report, encoding="utf-8")
    print(report)
    print(f"Saved to {path}")

    s = summarize(totals)
    ok = s["soundness"] >= MIN_SOUNDNESS and s["consistency"] >= MIN_CONSISTENCY
    print("RESULT:", "PASS" if ok else "FAIL")
    raise SystemExit(0 if ok else 1)


if __name__ == "__main__":
    main()
