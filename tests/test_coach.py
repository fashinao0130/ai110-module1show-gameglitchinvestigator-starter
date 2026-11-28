import logging

from coach import Hint, draft_hint, fallback_hint, generate_hint, plan, verify_hint


def test_plan_narrows_range_from_history():
    moves = [(50, "Too High"), (25, "Too Low"), (37, "Too High")]
    assert plan(moves, 1, 100) == (26, 36)


def test_plan_empty_history_is_full_range():
    assert plan([], 1, 100) == (1, 100)


def test_draft_states_range_and_midpoint():
    hint = draft_hint([(50, "Too High")], 1, 100)
    assert (hint.lo, hint.hi, hint.suggestion) == (1, 49, 25)
    assert "1" in hint.text and "49" in hint.text


def test_draft_single_candidate_left():
    hint = draft_hint([(4, "Too Low"), (6, "Too High")], 1, 20)
    assert (hint.lo, hint.hi) == (5, 5)
    assert "5" in hint.text


def test_draft_notes_wasted_guess():
    hint = draft_hint([(10, "Too Low"), (5, "Too Low")], 1, 20)
    assert "already ruled out" in hint.text


def test_draft_repeat_guess_is_flagged():
    hint = draft_hint([(10, "Too Low"), (10, "Too Low")], 1, 20)
    assert "already ruled out" in hint.text


def test_verify_accepts_correct_hint():
    hint = draft_hint([(50, "Too High")], 1, 100)
    assert verify_hint(hint, secret=30, last_guess=50, last_outcome="Too High")[0]


def test_verify_rejects_range_excluding_secret():
    hint = Hint("The secret is between 60 and 90. Try 75 to cut the range in half.", 60, 90, 75)
    ok, reason = verify_hint(hint, secret=30, last_guess=50, last_outcome="Too High")
    assert not ok and "outside" in reason


def test_verify_rejects_wrong_direction():
    # Secret is inside the range, but the hint doesn't move below a too-high guess.
    hint = Hint("The secret is between 30 and 60. Try 45 to cut the range in half.", 30, 60, 45)
    ok, reason = verify_hint(hint, secret=40, last_guess=50, last_outcome="Too High")
    assert not ok and "lower" in reason


def test_verify_rejects_suggestion_outside_range():
    hint = Hint("The secret is between 1 and 49. Try 80 to cut the range in half.", 1, 49, 80)
    assert not verify_hint(hint, secret=30, last_guess=50, last_outcome="Too High")[0]


def test_verify_rejects_text_that_hides_range():
    hint = Hint("Think carefully.", 1, 49, 25)
    assert not verify_hint(hint, secret=30, last_guess=50, last_outcome="Too High")[0]


def test_generate_hint_happy_path_no_retries():
    hint = generate_hint([(50, "Too High")], 1, 100, secret=30)
    assert hint.source == "coach" and hint.retries == 0


def test_generate_hint_retries_after_bad_draft():
    calls = []

    def flaky(moves, low, high, attempt=0):
        calls.append(attempt)
        if attempt == 0:
            return Hint("The secret is between 60 and 90. Try 75.", 60, 90, 75)
        return draft_hint(moves, low, high, attempt)

    hint = generate_hint([(50, "Too High")], 1, 100, secret=30, drafter=flaky)
    assert hint.source == "coach" and hint.retries == 1
    assert calls == [0, 1]


def test_generate_hint_falls_back_when_retries_exhausted(caplog):
    def always_wrong(moves, low, high, attempt=0):
        return Hint("The secret is between 60 and 90. Try 75.", 60, 90, 75)

    with caplog.at_level(logging.WARNING, logger="glitch.coach"):
        hint = generate_hint([(50, "Too High")], 1, 100, secret=30,
                             drafter=always_wrong, max_retries=2)
    assert hint.source == "fallback"
    assert "LOWER" in hint.text            # plain, correct direction
    assert hint.retries == 3
    assert any("falling back" in r.message for r in caplog.records)


def test_generate_hint_survives_drafter_crash():
    def boom(moves, low, high, attempt=0):
        raise RuntimeError("kaboom")

    hint = generate_hint([(10, "Too Low")], 1, 20, secret=15, drafter=boom)
    assert hint.source == "fallback" and "HIGHER" in hint.text


def test_generate_hint_never_raises_on_empty_history():
    hint = generate_hint([], 1, 20, secret=5)
    assert hint.source == "fallback"


def test_fallback_matches_check_guess():
    assert "LOWER" in fallback_hint([(9, "Too High")], 3).text
    assert "HIGHER" in fallback_hint([(1, "Too Low")], 3).text


def test_coach_signature_has_no_secret():
    # Structural guard: planning and drafting cannot see the secret.
    import inspect
    assert "secret" not in inspect.signature(plan).parameters
    assert "secret" not in inspect.signature(draft_hint).parameters
