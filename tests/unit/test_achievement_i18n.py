from trackerbot.enums import Locale
from trackerbot.i18n import translate


def test_achievement_translations_exist() -> None:
    assert translate("achievement_first_done_title", Locale.RU) == "Первый шаг"
    assert translate("achievement_first_done_description", Locale.EN) == "Complete your first activity."
