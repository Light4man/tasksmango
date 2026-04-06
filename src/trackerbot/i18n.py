from __future__ import annotations

from collections.abc import Mapping

from trackerbot.enums import Locale


TRANSLATIONS: dict[str, dict[str, str]] = {
    "welcome": {
        "ru": "Привет! Я помогу отслеживать привычки и задачи.",
        "en": "Hi! I can help you track habits and tasks.",
    },
    "main_menu": {"ru": "Главное меню", "en": "Main menu"},
    "reply_today": {"ru": "План на день", "en": "Plan for the day"},
    "reply_create": {"ru": "Создать", "en": "Create"},
    "reply_stats": {"ru": "Статистика", "en": "Stats"},
    "reply_achievements": {"ru": "Ачивки", "en": "Achievements"},
    "reply_settings": {"ru": "Настройки", "en": "Settings"},
    "reply_placeholder": {"ru": "Выберите действие", "en": "Choose an action"},
    "today_title": {"ru": "План на сегодня", "en": "Today"},
    "today_empty": {"ru": "На сегодня активностей нет.", "en": "No activities scheduled for today."},
    "done_mark": {"ru": "Выполнено", "en": "Done"},
    "missed_mark": {"ru": "Пропуск", "en": "Missed"},
    "open_stats": {"ru": "Статистика", "en": "Stats"},
    "open_achievements": {"ru": "Ачивки", "en": "Achievements"},
    "open_settings": {"ru": "Настройки", "en": "Settings"},
    "create_activity": {"ru": "Создать активность", "en": "Create activity"},
    "choose_kind": {"ru": "Выберите тип активности.", "en": "Choose activity type."},
    "choose_habit_mode": {"ru": "Как отслеживать эту привычку?", "en": "How should this habit be tracked?"},
    "track_binary": {"ru": "Готово/нет", "en": "Done/Not done"},
    "track_count": {"ru": "По количеству", "en": "By count"},
    "enter_title": {"ru": "Введите название активности.", "en": "Enter activity title."},
    "enter_description": {"ru": "Введите описание или '-' чтобы пропустить.", "en": "Enter description or '-' to skip."},
    "enter_target_value": {"ru": "Введите дневную цель числом. Например: 10.", "en": "Enter the daily target as a number. Example: 10."},
    "choose_weekdays": {"ru": "Выберите дни недели и нажмите Готово.", "en": "Choose weekdays and press Done."},
    "enter_reminders": {
        "ru": "Введите напоминания через запятую в формате HH:MM или '-' чтобы пропустить.",
        "en": "Enter reminder times as HH:MM separated by commas or '-' to skip.",
    },
    "activity_created": {"ru": "Активность создана.", "en": "Activity created."},
    "settings_text": {
        "ru": "Язык: {lang}\nЧасовой пояс: {timezone}",
        "en": "Language: {lang}\nTimezone: {timezone}",
    },
    "manage_activities_title": {
        "ru": "Выберите привычку или задачу для редактирования.",
        "en": "Choose a habit or task to edit.",
    },
    "manage_activities_empty": {
        "ru": "Пока нет активностей для редактирования.",
        "en": "There are no activities to edit yet.",
    },
    "activity_editor_text": {
        "ru": "Активность: {title}\nТип: {kind}\nРежим: {mode}\nЦель: {target}\nНапоминания: {reminders}",
        "en": "Activity: {title}\nType: {kind}\nMode: {mode}\nTarget: {target}\nReminders: {reminders}",
    },
    "activity_mode_binary": {"ru": "Готово/нет", "en": "Done/Not done"},
    "activity_mode_count": {"ru": "По количеству", "en": "By count"},
    "prompt_timezone": {
        "ru": "Введите timezone: например UTC, UTC+2 или UTC-8.",
        "en": "Enter a timezone: for example Europe/Kiev, UTC, UTC+2, or UTC-8.",
    },
    "prompt_activity_title": {
        "ru": "Введите новое название активности.",
        "en": "Enter a new activity title.",
    },
    "prompt_activity_target": {
        "ru": "Введите новую дневную цель числом.",
        "en": "Enter a new daily target as a number.",
    },
    "prompt_new_reminder": {
        "ru": "Введите новое время напоминания в формате HH:MM.",
        "en": "Enter a new reminder time as HH:MM.",
    },
    "prompt_edit_reminder": {
        "ru": "Введите новое время для этого напоминания в формате HH:MM.",
        "en": "Enter a new time for this reminder as HH:MM.",
    },
    "timezone_updated": {"ru": "Часовой пояс обновлён.", "en": "Timezone updated."},
    "locale_updated": {"ru": "Язык обновлён.", "en": "Language updated."},
    "activity_title_updated": {"ru": "Название активности обновлено.", "en": "Activity title updated."},
    "activity_target_updated": {"ru": "Дневная цель обновлена.", "en": "Daily target updated."},
    "activity_deleted": {"ru": "Активность удалена.", "en": "Activity deleted."},
    "reminders_title": {"ru": "Напоминания для {title}", "en": "Reminders for {title}"},
    "reminders_empty": {"ru": "Напоминаний пока нет.", "en": "There are no reminders yet."},
    "reminder_added": {"ru": "Напоминание добавлено.", "en": "Reminder added."},
    "reminder_updated": {"ru": "Время напоминания обновлено.", "en": "Reminder time updated."},
    "reminder_deleted": {"ru": "Напоминание удалено.", "en": "Reminder deleted."},
    "reminder_duplicate": {"ru": "Такое время напоминания уже есть.", "en": "This reminder time already exists."},
    "stats_day": {"ru": "День", "en": "Day"},
    "stats_week": {"ru": "Неделя", "en": "Week"},
    "stats_month": {"ru": "Месяц", "en": "Month"},
    "stats_year": {"ru": "Год", "en": "Year"},
    "stats_menu_text": {"ru": "Выберите период или откройте статистику по активности.", "en": "Choose a period or open stats by activity."},
    "stats_by_activity": {"ru": "По активности", "en": "By activity"},
    "stats_choose_activity": {"ru": "Выберите активность для просмотра статистики.", "en": "Choose an activity to view stats."},
    "stats_choose_period_for_activity": {"ru": "Выберите период для этой активности.", "en": "Choose a period for this activity."},
    "stats_choose_other_activity": {"ru": "Другая активность", "en": "Another activity"},
    "stats_no_activities": {"ru": "У вас пока нет активностей для статистики.", "en": "You do not have any activities for stats yet."},
    "back_to_stats": {"ru": "Назад к статистике", "en": "Back to stats"},
    "stats_template": {
        "ru": (
            "Период: {start} - {end}\n"
            "Запланировано: {planned}\n"
            "Выполнено: {completed}\n"
            "Пропущено: {missed}\n"
            "Процент: {rate}%\n"
            "Текущий стрик: {current_streak}\n"
            "Лучший стрик: {best_streak}\n"
            "Топ: {top}"
        ),
        "en": (
            "Period: {start} - {end}\n"
            "Planned: {planned}\n"
            "Completed: {completed}\n"
            "Missed: {missed}\n"
            "Rate: {rate}%\n"
            "Current streak: {current_streak}\n"
            "Best streak: {best_streak}\n"
            "Top: {top}"
        ),
    },
    "stats_activity_template": {
        "ru": (
            "Активность: {title}\n"
            "Период: {start} - {end}\n"
            "Запланировано: {planned}\n"
            "Выполнено: {completed}\n"
            "Пропущено: {missed}\n"
            "Процент: {rate}%\n"
            "Текущий стрик: {current_streak}\n"
            "Лучший стрик: {best_streak}"
        ),
        "en": (
            "Activity: {title}\n"
            "Period: {start} - {end}\n"
            "Planned: {planned}\n"
            "Completed: {completed}\n"
            "Missed: {missed}\n"
            "Rate: {rate}%\n"
            "Current streak: {current_streak}\n"
            "Best streak: {best_streak}"
        ),
    },
    "achievements_title": {"ru": "Ачивки", "en": "Achievements"},
    "no_achievements": {"ru": "Пока ничего не открыто.", "en": "Nothing unlocked yet."},
    "achievement_first_done_title": {"ru": "Первый шаг", "en": "First step"},
    "achievement_first_done_description": {"ru": "Выполните первую активность.", "en": "Complete your first activity."},
    "achievement_streak_3_title": {"ru": "Серия 3 дня", "en": "3-day streak"},
    "achievement_streak_3_description": {"ru": "Выполняйте активности 3 дня подряд.", "en": "Complete activities 3 days in a row."},
    "achievement_streak_7_title": {"ru": "Серия 7 дней", "en": "7-day streak"},
    "achievement_streak_7_description": {"ru": "Выполняйте активности 7 дней подряд.", "en": "Complete activities 7 days in a row."},
    "achievement_streak_30_title": {"ru": "Серия 30 дней", "en": "30-day streak"},
    "achievement_streak_30_description": {"ru": "Выполняйте активности 30 дней подряд.", "en": "Complete activities 30 days in a row."},
    "achievement_done_10_title": {"ru": "10 выполнений", "en": "10 completions"},
    "achievement_done_10_description": {"ru": "Сделайте 10 выполнений.", "en": "Complete activities 10 times."},
    "achievement_done_50_title": {"ru": "50 выполнений", "en": "50 completions"},
    "achievement_done_50_description": {"ru": "Сделайте 50 выполнений.", "en": "Complete activities 50 times."},
    "achievement_done_100_title": {"ru": "100 выполнений", "en": "100 completions"},
    "achievement_done_100_description": {"ru": "Сделайте 100 выполнений.", "en": "Complete activities 100 times."},
    "saved_done": {"ru": "Статус обновлён.", "en": "Status updated."},
    "progress_prompt": {"ru": "Введите, сколько вы сделали сегодня для \"{title}\". Сейчас: {current}/{target}.", "en": "Enter how much you did today for \"{title}\". Current: {current}/{target}."},
    "progress_added": {"ru": "Прогресс обновлён: {current}/{target}.", "en": "Progress updated: {current}/{target}."},
    "progress_reset": {"ru": "Прогресс за сегодня сброшен.", "en": "Today's progress has been reset."},
    "activity_not_scheduled_today": {
        "ru": "Эта активность не запланирована на сегодня.",
        "en": "This activity is not scheduled for today.",
    },
    "reset_progress_button": {"ru": "Сбросить", "en": "Reset"},
    "invalid_positive_number": {"ru": "Введите положительное целое число.", "en": "Enter a positive whole number."},
    "invalid_time": {"ru": "Не удалось распознать время. Используйте HH:MM.", "en": "Could not parse time. Use HH:MM."},
    "invalid_timezone": {
        "ru": "Неизвестный часовой пояс. Используйте Europe/Kiev, UTC, UTC+2 или UTC-8.",
        "en": "Unknown timezone. Use Europe/Kiev, UTC, UTC+2, or UTC-8.",
    },
    "invalid_weekdays": {"ru": "Выберите хотя бы один день недели.", "en": "Choose at least one weekday."},
    "reminder_message": {"ru": "Напоминание: сегодня нужно выполнить \"{title}\".", "en": "Reminder: \"{title}\" is due today."},
    "habit_label": {"ru": "Привычка", "en": "Habit"},
    "task_label": {"ru": "Задача", "en": "Task"},
    "count_label": {"ru": "Количество", "en": "Count"},
    "count_rate_label": {"ru": "Процент по количеству", "en": "Count rate"},
    "count_remaining_label": {"ru": "Осталось до цели", "en": "Remaining to goal"},
    "count_average_label": {"ru": "Среднее за запланированный день", "en": "Average per planned day"},
    "weekday_0": {"ru": "Пн", "en": "Mon"},
    "weekday_1": {"ru": "Вт", "en": "Tue"},
    "weekday_2": {"ru": "Ср", "en": "Wed"},
    "weekday_3": {"ru": "Чт", "en": "Thu"},
    "weekday_4": {"ru": "Пт", "en": "Fri"},
    "weekday_5": {"ru": "Сб", "en": "Sat"},
    "weekday_6": {"ru": "Вс", "en": "Sun"},
    "weekday_select_all": {"ru": "Отметить все", "en": "Select all"},
    "weekday_clear_all": {"ru": "Снять все", "en": "Clear all"},
    "done_button": {"ru": "Готово", "en": "Done"},
    "set_ru": {"ru": "Русский", "en": "Russian"},
    "set_en": {"ru": "English", "en": "English"},
    "set_timezone": {"ru": "Сменить врем. пояс", "en": "Change timezone"},
    "set_manage_activities": {"ru": "Редактировать активности", "en": "Edit activities"},
    "rename_activity": {"ru": "Переименовать", "en": "Rename"},
    "change_target": {"ru": "Сменить цель", "en": "Change target"},
    "edit_reminders": {"ru": "Напоминания", "en": "Reminders"},
    "add_reminder": {"ru": "Добавить время", "en": "Add time"},
    "change_reminder_time": {"ru": "Сменить время", "en": "Change time"},
    "delete_reminder": {"ru": "Удалить напоминание", "en": "Delete reminder"},
    "delete_activity": {"ru": "Удалить активность", "en": "Delete activity"},
    "confirm_delete_activity": {"ru": "Удалить эту активность?", "en": "Delete this activity?"},
    "confirm_delete_yes": {"ru": "Да, удалить", "en": "Yes, delete"},
    "confirm_delete_no": {"ru": "Отмена", "en": "Cancel"},
    "back_to_settings": {"ru": "Назад к настройкам", "en": "Back to settings"},
    "back_to_activity": {"ru": "Назад к активности", "en": "Back to activity"},
    "back_to_reminders": {"ru": "Назад к напоминаниям", "en": "Back to reminders"},
    "activity_not_found": {"ru": "Активность не найдена.", "en": "Activity not found."},
}


def translate(key: str, locale: Locale | str, **kwargs: object) -> str:
    normalized = Locale(locale)
    mapping: Mapping[str, str] | None = TRANSLATIONS.get(key)
    if mapping is None:
        return key
    text = mapping.get(normalized.value, mapping[Locale.EN.value])
    return text.format(**kwargs)
