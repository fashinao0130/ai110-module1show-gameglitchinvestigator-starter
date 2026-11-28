from simulate import (
    MIN_CONSISTENCY,
    MIN_SOUNDNESS,
    candidates,
    faulty_drafter,
    play_game,
    run_simulation,
    summarize,
)

GAMES = 60  # small enough to keep the suite fast; run simulate.py for more


def test_hints_are_sound_and_consistent():
    _, totals = run_simulation(games=GAMES, seed=1)
    s = summarize(totals)
    assert totals["hints"] > 500
    assert s["soundness"] >= MIN_SOUNDNESS
    assert s["consistency"] >= MIN_CONSISTENCY


def test_default_coach_never_falls_back():
    _, totals = run_simulation(games=GAMES, seed=2)
    assert totals["fallback"] == 0
    assert summarize(totals)["tightness"] == 1.0


def test_check_step_blocks_a_buggy_drafter():
    _, totals = run_simulation(games=GAMES, seed=3, drafter=faulty_drafter(0.3))
    s = summarize(totals)
    assert s["soundness"] == 1.0          # nothing false reaches the player
    assert totals["retried"] > 0          # ...because the check caught bad drafts


def test_simulation_is_reproducible():
    assert play_game("Normal", "random", 42) == play_game("Normal", "random", 42)
    a = run_simulation(games=10, seed=5)[1]
    b = run_simulation(games=10, seed=5)[1]
    assert a == b


def test_oracle_matches_known_case():
    assert candidates([(50, "Too High"), (25, "Too Low")], 1, 100) == list(range(26, 50))
