"""Agentic hint coach: PLAN -> ACT -> CHECK -> (retry | fall back).

No network, no API keys. The coach reasons only from the guess history; it is
never given the secret while it plans or drafts. The secret is used in exactly
one place, the CHECK step, which verifies the draft before the player sees it.
"""
from dataclasses import dataclass
from typing import Callable, List, Optional, Tuple

from app_logging import get_logger
from logic_utils import check_guess

logger = get_logger("glitch.coach")

Move = Tuple[int, str]  # (guess, outcome) with outcome from check_guess
MAX_RETRIES = 2


@dataclass
class Hint:
    text: str
    lo: Optional[int] = None          # lowest number still possible
    hi: Optional[int] = None          # highest number still possible
    suggestion: Optional[int] = None  # number the coach suggests trying next
    source: str = "coach"             # "coach" or "fallback"
    retries: int = 0                  # failed drafts before this hint
    reason: str = ""                  # why the last draft failed, if any


# ---------------------------------------------------------------- 1. PLAN
def plan(moves: List[Move], low: int, high: int) -> Tuple[int, int]:
    """Work out the range the secret can still be in, from history alone."""
    lo, hi = low, high
    for guess, outcome in moves:
        if outcome == "Too Low":
            lo = max(lo, guess + 1)
        elif outcome == "Too High":
            hi = min(hi, guess - 1)
        elif outcome == "Win":
            lo = hi = guess
    return lo, hi


# ----------------------------------------------------------------- 2. ACT
def draft_hint(moves: List[Move], low: int, high: int, attempt: int = 0) -> Hint:
    """Draft a hint from the planned range. `attempt` is the retry number."""
    if not moves:
        raise ValueError("No guesses yet, nothing to coach.")

    lo, hi = plan(moves, low, high)
    if lo > hi:
        raise ValueError(f"Inconsistent history, empty range {lo}..{hi}.")

    note = ""
    if len(moves) > 1:
        prev_lo, prev_hi = plan(moves[:-1], low, high)
        if not (prev_lo <= moves[-1][0] <= prev_hi):
            note = "That guess was already ruled out. "

    if lo == hi:
        return Hint(f"{note}Only one number is left: {lo}.", lo, hi, lo)

    mid = (lo + hi) // 2
    text = (
        f"{note}The secret is between {lo} and {hi}. "
        f"Try {mid} to cut the range in half."
    )
    return Hint(text, lo, hi, mid)


# --------------------------------------------------------------- 3. CHECK
def verify_hint(hint: Hint, secret: int, last_guess: int, last_outcome: str):
    """Check a draft against ground truth. Returns (ok, reason)."""
    if hint.lo is None or hint.hi is None:
        return False, "hint has no range"
    if hint.lo > hint.hi:
        return False, "range is empty"
    if not (hint.lo <= secret <= hint.hi):
        return False, "secret is outside the stated range"
    if hint.suggestion is not None and not (hint.lo <= hint.suggestion <= hint.hi):
        return False, "suggestion is outside the stated range"
    if last_outcome == "Too High" and not hint.hi < last_guess:
        return False, "hint does not move lower after a too-high guess"
    if last_outcome == "Too Low" and not hint.lo > last_guess:
        return False, "hint does not move higher after a too-low guess"
    if hint.lo != hint.hi and (str(hint.lo) not in hint.text or str(hint.hi) not in hint.text):
        return False, "text does not state the range"
    return True, ""


# ------------------------------------------------------ 4. RETRY / FALLBACK
def fallback_hint(moves: List[Move], secret: int) -> Hint:
    """Plain, always-correct hint straight from check_guess."""
    if not moves:
        return Hint("Make a guess to get started.", source="fallback")
    _, message = check_guess(moves[-1][0], secret)
    return Hint(message, source="fallback")


def generate_hint(
    moves: List[Move],
    low: int,
    high: int,
    secret: int,
    drafter: Callable[..., Hint] = draft_hint,
    max_retries: int = MAX_RETRIES,
) -> Hint:
    """Run the full loop. Never raises; always returns a verified hint."""
    last_guess, last_outcome = moves[-1] if moves else (None, None)
    reason = ""
    try:
        for attempt in range(max_retries + 1):
            hint = drafter(moves, low, high, attempt)
            ok, reason = verify_hint(hint, secret, last_guess, last_outcome)
            if ok:
                hint.retries = attempt
                logger.info(
                    "hint ok guess=%s outcome=%s range=%s-%s retries=%d",
                    last_guess, last_outcome, hint.lo, hint.hi, attempt,
                )
                return hint
            logger.warning(
                "hint rejected attempt=%d reason=%s guess=%s outcome=%s",
                attempt, reason, last_guess, last_outcome,
            )
    except Exception:
        logger.exception("coach error, using fallback")
        reason = "coach error"

    logger.warning("falling back to plain hint (last reason: %s)", reason)
    hint = fallback_hint(moves, secret)
    hint.retries = max_retries + 1
    hint.reason = reason
    return hint
