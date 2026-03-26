from __future__ import annotations

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup

from trackerbot.enums import ActivityKind, Locale, TrackMode
from trackerbot.i18n import translate
from trackerbot.schemas import TodayItem
from trackerbot.utils.schedule import mask_to_weekdays


def main_menu(locale: Locale) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=translate("create_activity", locale), callback_data="menu:create")],
            [InlineKeyboardButton(text=translate("today_title", locale), callback_data="menu:today")],
            [InlineKeyboardButton(text=translate("open_stats", locale), callback_data="menu:stats")],
            [InlineKeyboardButton(text=translate("open_achievements", locale), callback_data="menu:achievements")],
            [InlineKeyboardButton(text=translate("open_settings", locale), callback_data="menu:settings")],
        ]
    )


def reply_main_menu(locale: Locale) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text=translate("reply_today", locale)),
                KeyboardButton(text=translate("reply_create", locale)),
            ],
            [
                KeyboardButton(text=translate("reply_stats", locale)),
                KeyboardButton(text=translate("reply_achievements", locale)),
            ],
            [KeyboardButton(text=translate("reply_settings", locale))],
        ],
        resize_keyboard=True,
        is_persistent=True,
        input_field_placeholder=translate("reply_placeholder", locale),
    )


def kind_keyboard(locale: Locale) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=translate("habit_label", locale), callback_data=f"kind:{ActivityKind.HABIT.value}"),
                InlineKeyboardButton(text=translate("task_label", locale), callback_data=f"kind:{ActivityKind.TASK.value}"),
            ]
        ]
    )


def habit_mode_keyboard(locale: Locale) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=translate("track_binary", locale), callback_data=f"track:{TrackMode.BINARY.value}"),
                InlineKeyboardButton(text=translate("track_count", locale), callback_data=f"track:{TrackMode.COUNT.value}"),
            ]
        ]
    )


def weekdays_keyboard(locale: Locale, selected_mask: int) -> InlineKeyboardMarkup:
    rows: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    selected_days = set(mask_to_weekdays(selected_mask))
    for day in range(7):
        marker = "✅" if day in selected_days else "◻️"
        row.append(
            InlineKeyboardButton(
                text=f"{marker} {translate(f'weekday_{day}', locale)}",
                callback_data=f"weekday:{day}",
            )
        )
        if len(row) == 2:
            rows.append(row)
            row = []
    if row:
        rows.append(row)
    rows.append(
        [
            InlineKeyboardButton(text=translate("weekday_select_all", locale), callback_data="weekday:all"),
            InlineKeyboardButton(text=translate("weekday_clear_all", locale), callback_data="weekday:none"),
        ]
    )
    rows.append([InlineKeyboardButton(text=translate("done_button", locale), callback_data="weekday:done")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def today_keyboard(locale: Locale, items: list[TodayItem]) -> InlineKeyboardMarkup:
    rows = []
    for item in items:
        if item.track_mode == TrackMode.COUNT and item.target_value:
            prefix = "✅" if item.done else "🔢"
            rows.append(
                [
                    InlineKeyboardButton(
                        text=f"{prefix} {item.title} {item.current_value}/{item.target_value}",
                        callback_data=f"progress:{item.activity_id}",
                    )
                ]
            )
            if item.current_value > 0:
                rows.append(
                    [
                        InlineKeyboardButton(
                            text=translate("reset_progress_button", locale),
                            callback_data=f"progress_reset:{item.activity_id}",
                        )
                    ]
                )
            continue
        prefix = "✅" if item.done else "⬜"
        rows.append([InlineKeyboardButton(text=f"{prefix} {item.title}", callback_data=f"toggle:{item.activity_id}")])
    rows.append([InlineKeyboardButton(text=translate("create_activity", locale), callback_data="menu:create")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def stats_keyboard(locale: Locale) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=translate("stats_day", locale), callback_data="stats:day"),
                InlineKeyboardButton(text=translate("stats_week", locale), callback_data="stats:week"),
            ],
            [
                InlineKeyboardButton(text=translate("stats_month", locale), callback_data="stats:month"),
                InlineKeyboardButton(text=translate("stats_year", locale), callback_data="stats:year"),
            ],
            [InlineKeyboardButton(text=translate("stats_by_activity", locale), callback_data="stats:activity_list")],
        ]
    )


def activity_stats_list_keyboard(locale: Locale, activities: list[tuple[int, str]]) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=title, callback_data=f"stats_activity_select:{activity_id}")]
        for activity_id, title in activities
    ]
    rows.append([InlineKeyboardButton(text=translate("back_to_stats", locale), callback_data="stats:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def activity_stats_period_keyboard(locale: Locale, activity_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=translate("stats_day", locale), callback_data=f"stats_activity:{activity_id}:day"),
                InlineKeyboardButton(text=translate("stats_week", locale), callback_data=f"stats_activity:{activity_id}:week"),
            ],
            [
                InlineKeyboardButton(text=translate("stats_month", locale), callback_data=f"stats_activity:{activity_id}:month"),
                InlineKeyboardButton(text=translate("stats_year", locale), callback_data=f"stats_activity:{activity_id}:year"),
            ],
            [InlineKeyboardButton(text=translate("stats_choose_other_activity", locale), callback_data="stats:activity_list")],
            [InlineKeyboardButton(text=translate("back_to_stats", locale), callback_data="stats:menu")],
        ]
    )


def activity_settings_list_keyboard(locale: Locale, activities) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=activity.title, callback_data=f"settings_activity:{activity.id}")]
        for activity in activities
    ]
    rows.append([InlineKeyboardButton(text=translate("back_to_settings", locale), callback_data="settings:menu")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def activity_editor_keyboard(locale: Locale, activity_id: int, is_count: bool) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=translate("rename_activity", locale), callback_data=f"settings_activity_rename:{activity_id}")],
    ]
    if is_count:
        rows.append([InlineKeyboardButton(text=translate("change_target", locale), callback_data=f"settings_activity_target:{activity_id}")])
    rows.extend(
        [
            [InlineKeyboardButton(text=translate("edit_reminders", locale), callback_data=f"settings_activity_reminders:{activity_id}")],
            [InlineKeyboardButton(text=translate("delete_activity", locale), callback_data=f"settings_activity_delete:{activity_id}")],
            [InlineKeyboardButton(text=translate("back_to_settings", locale), callback_data="settings:activities")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reminder_list_keyboard(locale: Locale, activity_id: int, reminders) -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text=reminder.reminder_time.strftime("%H:%M"), callback_data=f"settings_reminder:{activity_id}:{reminder.id}")]
        for reminder in reminders
    ]
    rows.extend(
        [
            [InlineKeyboardButton(text=translate("add_reminder", locale), callback_data=f"settings_reminder_add:{activity_id}")],
            [InlineKeyboardButton(text=translate("back_to_activity", locale), callback_data=f"settings_activity:{activity_id}")],
        ]
    )
    return InlineKeyboardMarkup(inline_keyboard=rows)


def reminder_actions_keyboard(locale: Locale, activity_id: int, reminder_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=translate("change_reminder_time", locale), callback_data=f"settings_reminder_edit:{activity_id}:{reminder_id}")],
            [InlineKeyboardButton(text=translate("delete_reminder", locale), callback_data=f"settings_reminder_delete:{activity_id}:{reminder_id}")],
            [InlineKeyboardButton(text=translate("back_to_reminders", locale), callback_data=f"settings_activity_reminders:{activity_id}")],
        ]
    )


def delete_activity_keyboard(locale: Locale, activity_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=translate("confirm_delete_yes", locale), callback_data=f"settings_activity_delete_confirm:{activity_id}")],
            [InlineKeyboardButton(text=translate("confirm_delete_no", locale), callback_data=f"settings_activity:{activity_id}")],
        ]
    )


def settings_keyboard(locale: Locale) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text=translate("set_ru", locale), callback_data="locale:ru"),
                InlineKeyboardButton(text=translate("set_en", locale), callback_data="locale:en"),
            ],
            [InlineKeyboardButton(text=translate("set_timezone", locale), callback_data="settings:timezone")],
            [InlineKeyboardButton(text=translate("set_manage_activities", locale), callback_data="settings:activities")],
        ]
    )
