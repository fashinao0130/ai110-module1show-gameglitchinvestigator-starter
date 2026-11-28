"""Pure game logic (no Streamlit dependency) so it can be unit tested directly."""

ATTEMPT_LIMITS = {"Easy": 6, "Normal": 8, "Hard": 5}


def get_range_for_difficulty(difficulty: str):
    """Return (low, high) inclusive range for a given difficulty."""
    if difficulty == "Easy":
        return 1, 20
    if difficulty == "Normal":
        return 1, 50
    if difficulty == "Hard":
        return 1, 100
    return 1, 100


def get_attempt_limit(difficulty: str) -> int:
    """Return how many guesses a difficulty allows."""
    return ATTEMPT_LIMITS.get(difficulty, ATTEMPT_LIMITS["Normal"])


def parse_guess(raw, low=None, high=None):
    """
    Parse user input into an int guess.

    Guardrails: blank input, non-numbers, decimals (never silently truncated),
    and (when low/high are given) out-of-range numbers are all rejected.

    Returns: (ok: bool, guess_int: int | None, error_message: str | None)
    """
    if raw is None:
        return False, None, "Enter a guess."

    text = str(raw).strip()
    if text == "":
        return False, None, "Enter a guess."

    try:
        value = int(text)
    except ValueError:
        try:
            float(text)
        except ValueError:
            return False, None, "That is not a number."
        # A float like "3.9", "nan" or "inf": a number, but not a whole one.
        return False, None, "Enter a whole number (no decimals)."

    if low is not None and high is not None and not (low <= value <= high):
        return False, None, f"Guess must be between {low} and {high}."

    return True, value, None


def check_guess(guess, secret):
    """
    Compare guess to secret and return (outcome, message).

    outcome examples: "Win", "Too High", "Too Low"
    The outcome says what the guess WAS; the message says what to do NEXT.
    """
    if guess == secret:
        return "Win", "🎉 Correct!"

    if guess > secret:
        return "Too High", "📉 Go LOWER!"

    return "Too Low", "📈 Go HIGHER!"


def update_score(current_score: int, outcome: str, attempt_number: int):
    """Update score based on outcome and attempt number."""
    if outcome == "Win":
        points = 100 - 10 * (attempt_number + 1)
        if points < 10:
            points = 10
        return current_score + points

    # A wrong guess always costs 5 points. (Previously "Too High" gave +5 on
    # even attempts, so a wrong guess could raise the score.)
    if outcome in ("Too High", "Too Low"):
        return current_score - 5

    return current_score
