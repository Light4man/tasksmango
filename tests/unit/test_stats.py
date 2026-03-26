from datetime import date

from trackerbot.bot.handlers import _format_stats_summary
from trackerbot.enums import Locale, TrackMode
from trackerbot.schemas import StatsSummary
from trackerbot.services.stats import calculate_streaks


def test_calculate_streaks() -> None:
    completion_dates = {date(2026, 3, 24), date(2026, 3, 25), date(2026, 3, 26), date(2026, 3, 20)}
    current, best = calculate_streaks(completion_dates, date(2026, 3, 26))
    assert current == 3
    assert best == 3


def test_format_stats_summary_shows_count_metrics() -> None:
    summary = StatsSummary(
        period="day",
        start_date=date(2026, 3, 26),
        end_date=date(2026, 3, 26),
        activity_id=1,
        activity_title="Подтягивания",
        track_mode=TrackMode.COUNT,
        planned=1,
        completed=0,
        missed=1,
        completion_rate=0.0,
        current_streak=0,
        best_streak=0,
        value_total=5,
        value_target=10,
        top_activities=[],
    )

    text = _format_stats_summary(summary, Locale.RU)

    assert "Количество: 5/10" in text
    assert "Процент по количеству: 50.0%" in text
    assert "Осталось до цели: 5" in text
    assert "Среднее за запланированный день: 5.0" in text
