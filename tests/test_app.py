"""End-to-end smoke tests that drive the real Streamlit app headlessly."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")


def fresh(secret=30):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    at.session_state["secret"] = secret
    return at


def guess(at, text):
    at.text_input[0].set_value(text).run()
    at.button[0].click().run()
    assert not at.exception
    return at


def texts(at):
    return " ".join(e.value for e in list(at.warning) + list(at.error) + list(at.success))


def test_app_starts_clean():
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert at.session_state["attempts"] == 0


def test_too_high_guess_gets_verified_hint():
    at = guess(fresh(30), "50")
    assert "Go LOWER" in texts(at)
    assert "between 1 and 49" in texts(at)
    assert at.session_state["attempts"] == 1


def test_hint_narrows_over_multiple_guesses():
    at = guess(fresh(30), "50")
    at = guess(at, "10")
    assert "between 11 and 49" in texts(at)


@pytest.mark.parametrize("bad", ["", "abc", "3.5", "0", "101", "-4"])
def test_invalid_input_does_not_cost_an_attempt(bad):
    at = guess(fresh(30), bad)
    assert at.session_state["attempts"] == 0
    assert len(at.error) >= 1


def test_winning_ends_game():
    at = guess(fresh(30), "30")
    assert at.session_state["status"] == "won"
    assert "You won" in texts(at)


def test_losing_after_attempt_limit():
    at = fresh(30)          # Normal: 8 attempts
    for _ in range(8):
        at = guess(at, "49")
    assert at.session_state["status"] == "lost"
    assert "Out of attempts" in texts(at)


def test_new_game_resets_everything():
    at = guess(fresh(30), "50")
    at.button[1].click().run()
    assert at.session_state["attempts"] == 0
    assert at.session_state["moves"] == []
    assert at.session_state["status"] == "playing"


def test_secret_hidden_unless_developer_mode():
    at = fresh(30)
    assert len(at.expander) == 0
    at.sidebar.checkbox[0].check().run()
    assert len(at.expander) == 1
