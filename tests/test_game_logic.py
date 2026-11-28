import pytest

from logic_utils import (
    check_guess,
    get_attempt_limit,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)


def test_winning_guess():
    outcome, _ = check_guess(50, 50)
    assert outcome == "Win"


def test_guess_too_high():
    outcome, message = check_guess(60, 50)
    assert outcome == "Too High"
    assert "LOWER" in message


def test_guess_too_low():
    outcome, message = check_guess(40, 50)
    assert outcome == "Too Low"
    assert "HIGHER" in message


def test_ranges_widen_with_difficulty():
    easy, normal, hard = (get_range_for_difficulty(d) for d in ("Easy", "Normal", "Hard"))
    assert easy == (1, 20) and normal == (1, 50) and hard == (1, 100)


def test_attempt_limits():
    assert get_attempt_limit("Easy") == 6
    assert get_attempt_limit("Normal") == 8
    assert get_attempt_limit("Hard") == 5
    assert get_attempt_limit("nonsense") == 8


@pytest.mark.parametrize("raw", [None, "", "   "])
def test_parse_blank_rejected(raw):
    ok, value, err = parse_guess(raw)
    assert not ok and value is None and err


@pytest.mark.parametrize("raw", ["abc", "1e", "12abc", "--3"])
def test_parse_non_numbers_rejected(raw):
    ok, _, err = parse_guess(raw)
    assert not ok and "not a number" in err


@pytest.mark.parametrize("raw", ["3.9", "nan", "inf", "5.0"])
def test_parse_decimals_not_truncated(raw):
    ok, value, err = parse_guess(raw)
    assert not ok and value is None and "whole number" in err


def test_parse_strips_whitespace():
    assert parse_guess("  7 ") == (True, 7, None)


def test_parse_range_enforced():
    assert parse_guess("0", 1, 20)[0] is False
    assert parse_guess("21", 1, 20)[0] is False
    assert parse_guess("-5", 1, 20)[0] is False
    assert parse_guess("1", 1, 20)[0] is True
    assert parse_guess("20", 1, 20)[0] is True


def test_wrong_guess_always_costs_points():
    for attempt in range(1, 9):
        assert update_score(0, "Too High", attempt) == -5
        assert update_score(0, "Too Low", attempt) == -5


def test_win_score_has_floor_and_adds():
    assert update_score(0, "Win", 1) == 80
    assert update_score(0, "Win", 20) == 10
    assert update_score(15, "Win", 1) == 95
