from datetime import date

from trackerbot.services.stats import calculate_streaks


def test_calculate_streaks() -> None:
    completion_dates = {date(2026, 3, 24), date(2026, 3, 25), date(2026, 3, 26), date(2026, 3, 20)}
    current, best = calculate_streaks(completion_dates, date(2026, 3, 26))
    assert current == 3
    assert best == 3
