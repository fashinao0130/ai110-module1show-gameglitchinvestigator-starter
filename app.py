import random

import streamlit as st

from app_logging import get_logger
from coach import generate_hint
from logic_utils import (
    check_guess,
    get_attempt_limit,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)

logger = get_logger("glitch.app")

st.set_page_config(page_title="Game Glitch Investigator", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("Guess the secret number. An AI hint coach narrows it down for you.")

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox("Difficulty", ["Easy", "Normal", "Hard"], index=1)
dev_mode = st.sidebar.checkbox(
    "Developer mode", value=False, help="Shows the secret and debug info."
)

attempt_limit = get_attempt_limit(difficulty)
low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")


def reset_game():
    """Reset every piece of game state for the current difficulty."""
    st.session_state.secret = random.randint(low, high)
    st.session_state.attempts = 0
    st.session_state.score = 0
    st.session_state.status = "playing"
    # (guess, outcome) pairs; the coach plans its hints from this.
    st.session_state.moves = []
    st.session_state.last_hint = None  # most recent coach result, for dev trace
    logger.info("new game difficulty=%s range=%d-%d", difficulty, low, high)


if "secret" not in st.session_state:
    reset_game()
    st.session_state.difficulty = difficulty
    # Message carried across an st.rerun() to be shown on the next pass.
    st.session_state.notice = None

# Changing difficulty changes the range, so the old secret is no longer valid.
if st.session_state.difficulty != difficulty:
    st.session_state.difficulty = difficulty
    reset_game()

st.subheader("Make a guess")

raw_guess = st.text_input("Enter your guess:", key=f"guess_input_{difficulty}")

col1, col2, col3 = st.columns(3)
with col1:
    submit = st.button("Submit Guess 🚀")
with col2:
    new_game = st.button("New Game 🔁")
with col3:
    show_hint = st.checkbox("Show hint", value=True)

if new_game:
    reset_game()
    # st.rerun() throws away anything drawn before it, so stash the notice and
    # render it after the rerun.
    st.session_state.notice = "New game started."
    st.rerun()

# Process the guess BEFORE rendering so the screen reflects current state.
feedback = []
celebrate = False

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        feedback.append((st.success, "You already won. Start a new game to play again."))
    else:
        feedback.append((st.error, "Game over. Start a new game to try again."))
elif submit:
    ok, guess_int, err = parse_guess(raw_guess, low, high)

    if not ok:
        # Invalid input never costs an attempt.
        logger.info("rejected input %r: %s", raw_guess, err)
        feedback.append((st.error, err))
    else:
        st.session_state.attempts += 1
        outcome, message = check_guess(guess_int, st.session_state.secret)
        st.session_state.moves.append((guess_int, outcome))
        logger.info(
            "guess=%d outcome=%s attempt=%d/%d",
            guess_int, outcome, st.session_state.attempts, attempt_limit,
        )

        st.session_state.score = update_score(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
        )

        if outcome == "Win":
            celebrate = True
            st.session_state.last_hint = None
            st.session_state.status = "won"
            feedback.append((
                st.success,
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}",
            ))
        else:
            if show_hint:
                # The coach plans, drafts, and checks; it never raises and
                # always returns a verified hint (or the plain fallback).
                hint = generate_hint(
                    st.session_state.moves, low, high, st.session_state.secret
                )
                st.session_state.last_hint = hint
                feedback.append((st.warning, f"{message} {hint.text}"))

                if hint.source == "fallback":
                    feedback.append((st.caption, "⚠️ Coach was unsure, so this is a basic hint."))
                else:
                    fixed = f" (corrected after {hint.retries} bad draft{'s' if hint.retries != 1 else ''})" if hint.retries else ""
                    feedback.append((st.caption, f"✓ Hint verified against the real answer{fixed}."))

                    left = attempt_limit - st.session_state.attempts
                    if hint.guesses_needed is not None and left > 0:
                        if hint.guesses_needed > left:
                            pace = (
                                f"Heads up: you have {left} guesses left, but even perfect "
                                f"halving may need {hint.guesses_needed} more. You may need some luck."
                            )
                        else:
                            pace = (
                                f"You have {left} guesses left. Halving the range "
                                f"needs at most {hint.guesses_needed} more."
                            )
                        feedback.append((st.caption, pace))
            if st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                feedback.append((
                    st.error,
                    f"Out of attempts! The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}",
                ))

if st.session_state.notice:
    st.success(st.session_state.notice)
    st.session_state.notice = None

for show, text in feedback:
    show(text)

if celebrate:
    st.balloons()

attempts_left = max(attempt_limit - st.session_state.attempts, 0)

st.info(f"Guess a number between {low} and {high}. Attempts left: {attempts_left}")

if dev_mode:
    with st.expander("Developer Debug Info", expanded=True):
        st.write("Secret:", st.session_state.secret)
        st.write("Attempts left:", attempts_left)
        st.write("Score:", st.session_state.score)
        st.write("Difficulty:", difficulty)
        st.write(
            "History:",
            {n: move for n, move in enumerate(st.session_state.moves, start=1)},
        )

    last = st.session_state.last_hint
    if last is not None:
        with st.expander("Coach trace (plan → act → check)", expanded=True):
            for line in last.trace:
                st.write(line)
            st.write(f"Result: **{last.source}**, retries: {last.retries}")

st.divider()
st.caption("Hints are drafted by a rule-based coach and verified before you see them.")
