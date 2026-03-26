from trackerbot.i18n import translate


def test_translate_uses_locale() -> None:
    assert translate("welcome", "ru").startswith("Привет")
    assert translate("welcome", "en").startswith("Hi")
