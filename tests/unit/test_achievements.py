from datetime import date

from trackerbot.services.achievements import best_streak


def test_best_streak_handles_gaps() -> None:
    completions = [date(2026, 3, 1), date(2026, 3, 2), date(2026, 3, 5), date(2026, 3, 6), date(2026, 3, 7)]
    assert best_streak(completions) == 3
