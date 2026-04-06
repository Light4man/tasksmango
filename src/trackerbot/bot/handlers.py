from __future__ import annotations

from datetime import UTC, datetime, time

from aiogram import F, Router
from aiogram.dispatcher.event.bases import SkipHandler
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import async_sessionmaker

from trackerbot.bot.keyboards import (
    activity_stats_list_keyboard,
    activity_stats_period_keyboard,
    activity_editor_keyboard,
    activity_settings_list_keyboard,
    delete_activity_keyboard,
    habit_mode_keyboard,
    kind_keyboard,
    main_menu,
    reminder_actions_keyboard,
    reminder_list_keyboard,
    reply_main_menu,
    settings_keyboard,
    stats_keyboard,
    today_keyboard,
    weekdays_keyboard,
)
from trackerbot.bot.states import CreateActivityStates, ProgressStates, SettingsStates
from trackerbot.config import Settings
from trackerbot.enums import ActivityKind, Locale, PERIODS, TrackMode
from trackerbot.i18n import translate
from trackerbot.schemas import ActivityCreate
from trackerbot.services.achievements import AchievementService
from trackerbot.services.activities import ActivityService
from trackerbot.services.completions import ActivityNotScheduledTodayError, CompletionService
from trackerbot.services.stats import StatsService
from trackerbot.services.users import UserService
from trackerbot.utils.schedule import mask_to_weekdays, weekdays_to_mask
from trackerbot.utils.timezones import validate_timezone


def create_router(session_factory: async_sessionmaker, settings: Settings) -> Router:
    router = Router()

    async def resolve_user(telegram_id: int):
        async with session_factory() as session:
            user_service = UserService(session)
            achievement_service = AchievementService(session)
            user = await user_service.ensure_user(
                telegram_id=telegram_id,
                default_locale=settings.default_locale,
                default_timezone=settings.default_timezone,
            )
            await achievement_service.sync_definitions()
            await session.commit()
            return user

    async def show_today(target: Message | CallbackQuery, user_id: int, locale: Locale, timezone: str) -> None:
        async with session_factory() as session:
            items = await ActivityService(session).list_today(user_id=user_id, timezone=timezone, now_utc=datetime.now(UTC))
        text = _format_today(items, locale)
        keyboard = today_keyboard(locale, items)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    async def show_settings(target: Message | CallbackQuery, user_id: int, locale: Locale, timezone: str) -> None:
        text = translate("settings_text", locale, lang=locale.value, timezone=timezone)
        keyboard = settings_keyboard(locale)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    async def refresh_reply_menu(target: Message | CallbackQuery, locale: Locale) -> None:
        if isinstance(target, CallbackQuery):
            await target.message.answer(translate("main_menu", locale), reply_markup=reply_main_menu(locale))
        else:
            await target.answer(translate("main_menu", locale), reply_markup=reply_main_menu(locale))

    async def show_activity_settings_list(target: Message | CallbackQuery, user_id: int, locale: Locale) -> None:
        async with session_factory() as session:
            activities = await ActivityService(session).list_user_activities(user_id)
        if activities:
            text = translate("manage_activities_title", locale)
            keyboard = activity_settings_list_keyboard(locale, activities)
        else:
            text = translate("manage_activities_empty", locale)
            keyboard = settings_keyboard(locale)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    async def show_activity_editor(target: Message | CallbackQuery, user_id: int, locale: Locale, activity_id: int) -> None:
        async with session_factory() as session:
            activity = await ActivityService(session).get_user_activity(user_id, activity_id)
        if activity is None:
            if isinstance(target, CallbackQuery):
                await target.answer(translate("activity_not_found", locale), show_alert=True)
                await show_activity_settings_list(target, user_id, locale)
            else:
                await target.answer(translate("activity_not_found", locale))
            return
        text = _format_activity_editor(activity, locale)
        keyboard = activity_editor_keyboard(locale, activity.id, activity.track_mode == TrackMode.COUNT)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    async def show_reminders_editor(target: Message | CallbackQuery, user_id: int, locale: Locale, activity_id: int) -> None:
        async with session_factory() as session:
            activity = await ActivityService(session).get_user_activity(user_id, activity_id)
        if activity is None:
            if isinstance(target, CallbackQuery):
                await target.answer(translate("activity_not_found", locale), show_alert=True)
                await show_activity_settings_list(target, user_id, locale)
            else:
                await target.answer(translate("activity_not_found", locale))
            return
        text = _format_reminders_editor(activity, locale)
        keyboard = reminder_list_keyboard(locale, activity.id, activity.reminders)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    async def show_stats_menu(target: Message | CallbackQuery, locale: Locale) -> None:
        text = translate("stats_menu_text", locale)
        keyboard = stats_keyboard(locale)
        if isinstance(target, CallbackQuery):
            await target.message.edit_text(text, reply_markup=keyboard)
            await target.answer()
        else:
            await target.answer(text, reply_markup=keyboard)

    def menu_texts(key: str) -> set[str]:
        values = {
            translate(key, Locale.RU),
            translate(key, Locale.EN),
        }
        legacy: dict[str, set[str]] = {
            "reply_today": {
                "Сегодня",
                "План на сегодня",
                "Today",
                "Plan for today",
            }
        }
        values.update(legacy.get(key, set()))
        return values

    @router.message(Command("start"))
    async def start(message: Message) -> None:
        user = await resolve_user(message.from_user.id)
        await message.answer(
            translate("welcome", user.locale),
            reply_markup=reply_main_menu(user.locale),
        )
        await message.answer(translate("main_menu", user.locale), reply_markup=main_menu(user.locale))

    @router.message(Command("today"))
    async def today(message: Message) -> None:
        user = await resolve_user(message.from_user.id)
        await show_today(message, user.id, user.locale, user.timezone)

    @router.message(Command("stats"))
    async def stats(message: Message) -> None:
        user = await resolve_user(message.from_user.id)
        await show_stats_menu(message, user.locale)

    @router.message(Command("achievements"))
    async def achievements(message: Message) -> None:
        user = await resolve_user(message.from_user.id)
        async with session_factory() as session:
            items = await AchievementService(session).list_user_achievements(user.id, user.locale)
        lines = [translate("achievements_title", user.locale)]
        unlocked = 0
        for item in items:
            status = "✅" if item.unlocked_at else "⬜"
            if item.unlocked_at:
                unlocked += 1
            lines.append(f"{status} {item.title} - {item.description}")
        if unlocked == 0:
            lines.append(translate("no_achievements", user.locale))
        await message.answer("\n".join(lines))

    @router.message(Command("settings"))
    async def settings_command(message: Message) -> None:
        user = await resolve_user(message.from_user.id)
        await show_settings(message, user.id, user.locale, user.timezone)

    @router.message()
    async def handle_reply_menu(message: Message, state: FSMContext) -> None:
        text = (message.text or "").strip()
        if not text:
            raise SkipHandler()

        user = await resolve_user(message.from_user.id)

        if text in menu_texts("reply_today"):
            await state.clear()
            await show_today(message, user.id, user.locale, user.timezone)
            return

        if text in menu_texts("reply_create"):
            await state.clear()
            await state.set_state(CreateActivityStates.waiting_kind)
            await state.update_data(weekdays_mask=0)
            await message.answer(translate("choose_kind", user.locale), reply_markup=kind_keyboard(user.locale))
            return

        if text in menu_texts("reply_stats"):
            await state.clear()
            await show_stats_menu(message, user.locale)
            return

        if text in menu_texts("reply_achievements"):
            await state.clear()
            async with session_factory() as session:
                items = await AchievementService(session).list_user_achievements(user.id, user.locale)
            lines = [translate("achievements_title", user.locale)]
            unlocked = 0
            for item in items:
                status = "✅" if item.unlocked_at else "⬜"
                if item.unlocked_at:
                    unlocked += 1
                lines.append(f"{status} {item.title} - {item.description}")
            if unlocked == 0:
                lines.append(translate("no_achievements", user.locale))
            await message.answer("\n".join(lines))
            return

        if text in menu_texts("reply_settings"):
            await state.clear()
            await show_settings(message, user.id, user.locale, user.timezone)
            return

        raise SkipHandler()

    @router.callback_query(F.data == "menu:create")
    async def menu_create(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        await state.set_state(CreateActivityStates.waiting_kind)
        await state.update_data(weekdays_mask=0)
        await callback.message.edit_text(translate("choose_kind", user.locale), reply_markup=kind_keyboard(user.locale))
        await callback.answer()

    @router.callback_query(F.data == "menu:today")
    async def menu_today(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        await show_today(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data == "menu:stats")
    async def menu_stats(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        await show_stats_menu(callback, user.locale)

    @router.callback_query(F.data == "menu:achievements")
    async def menu_achievements(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        async with session_factory() as session:
            items = await AchievementService(session).list_user_achievements(user.id, user.locale)
        lines = [translate("achievements_title", user.locale)]
        unlocked = 0
        for item in items:
            status = "✅" if item.unlocked_at else "⬜"
            if item.unlocked_at:
                unlocked += 1
            lines.append(f"{status} {item.title} - {item.description}")
        if unlocked == 0:
            lines.append(translate("no_achievements", user.locale))
        await callback.message.edit_text("\n".join(lines))
        await callback.answer()

    @router.callback_query(F.data == "menu:settings")
    async def menu_settings(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        await show_settings(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data == "settings:menu")
    async def settings_menu(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        await show_settings(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data == "settings:activities")
    async def settings_activities(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        await show_activity_settings_list(callback, user.id, user.locale)

    @router.callback_query(F.data.startswith("settings_activity_rename:"))
    async def request_activity_rename(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await state.set_state(SettingsStates.waiting_activity_title)
        await state.update_data(settings_activity_id=activity_id)
        await callback.message.answer(translate("prompt_activity_title", user.locale))
        await callback.answer()

    @router.message(SettingsStates.waiting_activity_title)
    async def update_activity_title(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        data = await state.get_data()
        activity_id = data.get("settings_activity_id")
        if activity_id is None:
            await state.clear()
            return
        async with session_factory() as session:
            activity_service = ActivityService(session)
            activity = await activity_service.get_user_activity(user.id, int(activity_id))
            if activity is None:
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            try:
                await activity_service.update_title(activity, message.text.strip())
            except ValueError:
                await message.answer(translate("prompt_activity_title", user.locale))
                return
            await session.commit()
        await state.clear()
        await message.answer(translate("activity_title_updated", user.locale))
        await show_activity_editor(message, user.id, user.locale, int(activity_id))

    @router.callback_query(F.data.startswith("settings_activity_target:"))
    async def request_activity_target(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await state.set_state(SettingsStates.waiting_activity_target)
        await state.update_data(settings_activity_id=activity_id)
        await callback.message.answer(translate("prompt_activity_target", user.locale))
        await callback.answer()

    @router.message(SettingsStates.waiting_activity_target)
    async def update_activity_target(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        data = await state.get_data()
        activity_id = data.get("settings_activity_id")
        if activity_id is None:
            await state.clear()
            return
        try:
            target_value = _parse_positive_int(message.text)
        except ValueError:
            await message.answer(translate("invalid_positive_number", user.locale))
            return
        async with session_factory() as session:
            activity_service = ActivityService(session)
            activity = await activity_service.get_user_activity(user.id, int(activity_id))
            if activity is None:
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            try:
                await activity_service.update_target_value(activity, target_value)
            except ValueError:
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            await session.commit()
        await state.clear()
        await message.answer(translate("activity_target_updated", user.locale))
        await show_activity_editor(message, user.id, user.locale, int(activity_id))

    @router.callback_query(F.data.startswith("settings_activity_reminders:"))
    async def settings_activity_reminders(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await show_reminders_editor(callback, user.id, user.locale, activity_id)

    @router.callback_query(F.data.startswith("settings_reminder_add:"))
    async def request_new_reminder(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await state.set_state(SettingsStates.waiting_new_reminder)
        await state.update_data(settings_activity_id=activity_id)
        await callback.message.answer(translate("prompt_new_reminder", user.locale))
        await callback.answer()

    @router.message(SettingsStates.waiting_new_reminder)
    async def add_new_reminder(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        data = await state.get_data()
        activity_id = data.get("settings_activity_id")
        if activity_id is None:
            await state.clear()
            return
        try:
            reminder_time = _parse_single_time(message.text)
        except ValueError:
            await message.answer(translate("invalid_time", user.locale))
            return
        async with session_factory() as session:
            activity_service = ActivityService(session)
            activity = await activity_service.get_user_activity(user.id, int(activity_id))
            if activity is None:
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            try:
                await activity_service.add_reminder(activity, reminder_time)
            except ValueError:
                await message.answer(translate("reminder_duplicate", user.locale))
                return
            await session.commit()
        await state.clear()
        await message.answer(translate("reminder_added", user.locale))
        await show_reminders_editor(message, user.id, user.locale, int(activity_id))

    @router.callback_query(F.data.startswith("settings_reminder_edit:"))
    async def request_edit_reminder(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        _, activity_id_str, reminder_id_str = callback.data.split(":")
        await state.set_state(SettingsStates.waiting_edit_reminder)
        await state.update_data(settings_activity_id=int(activity_id_str), settings_reminder_id=int(reminder_id_str))
        await callback.message.answer(translate("prompt_edit_reminder", user.locale))
        await callback.answer()

    @router.message(SettingsStates.waiting_edit_reminder)
    async def edit_reminder_time(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        data = await state.get_data()
        activity_id = data.get("settings_activity_id")
        reminder_id = data.get("settings_reminder_id")
        if activity_id is None or reminder_id is None:
            await state.clear()
            return
        try:
            reminder_time = _parse_single_time(message.text)
        except ValueError:
            await message.answer(translate("invalid_time", user.locale))
            return
        async with session_factory() as session:
            activity_service = ActivityService(session)
            reminder = await activity_service.get_user_reminder(user.id, int(activity_id), int(reminder_id))
            if reminder is None:
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            try:
                await activity_service.update_reminder_time(reminder, reminder_time)
            except ValueError:
                await message.answer(translate("reminder_duplicate", user.locale))
                return
            await session.commit()
        await state.clear()
        await message.answer(translate("reminder_updated", user.locale))
        await show_reminders_editor(message, user.id, user.locale, int(activity_id))

    @router.callback_query(F.data.startswith("settings_reminder_delete:"))
    async def delete_reminder(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        _, activity_id_str, reminder_id_str = callback.data.split(":")
        async with session_factory() as session:
            activity_service = ActivityService(session)
            reminder = await activity_service.get_user_reminder(user.id, int(activity_id_str), int(reminder_id_str))
            if reminder is None:
                await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
                return
            await activity_service.delete_reminder(reminder)
            await session.commit()
        await callback.answer(translate("reminder_deleted", user.locale))
        await show_reminders_editor(callback, user.id, user.locale, int(activity_id_str))

    @router.callback_query(F.data.startswith("settings_reminder:"))
    async def reminder_actions(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        _, activity_id_str, reminder_id_str = callback.data.split(":")
        activity_id = int(activity_id_str)
        reminder_id = int(reminder_id_str)
        async with session_factory() as session:
            activity_service = ActivityService(session)
            reminder = await activity_service.get_user_reminder(user.id, activity_id, reminder_id)
        if reminder is None:
            await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
            return
        await callback.message.edit_text(
            f"{translate('edit_reminders', user.locale)}\n{reminder.reminder_time.strftime('%H:%M')}",
            reply_markup=reminder_actions_keyboard(user.locale, activity_id, reminder_id),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("settings_activity_delete_confirm:"))
    async def confirm_delete_activity(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        async with session_factory() as session:
            activity_service = ActivityService(session)
            activity = await activity_service.get_user_activity(user.id, activity_id)
            if activity is None:
                await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
                return
            await activity_service.delete_activity(activity)
            await session.commit()
        await callback.answer(translate("activity_deleted", user.locale))
        await show_activity_settings_list(callback, user.id, user.locale)

    @router.callback_query(F.data.startswith("settings_activity_delete:"))
    async def request_delete_activity(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await callback.message.edit_text(
            translate("confirm_delete_activity", user.locale),
            reply_markup=delete_activity_keyboard(user.locale, activity_id),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("settings_activity:"))
    async def settings_activity(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.clear()
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await show_activity_editor(callback, user.id, user.locale, activity_id)

    @router.callback_query(CreateActivityStates.waiting_kind, F.data.startswith("kind:"))
    async def choose_kind(callback: CallbackQuery, state: FSMContext) -> None:
        kind = ActivityKind(callback.data.split(":", maxsplit=1)[1])
        user = await resolve_user(callback.from_user.id)
        await state.update_data(kind=kind.value)
        if kind == ActivityKind.HABIT:
            await state.set_state(CreateActivityStates.waiting_track_mode)
            await callback.message.edit_text(
                translate("choose_habit_mode", user.locale),
                reply_markup=habit_mode_keyboard(user.locale),
            )
            await callback.answer()
            return
        await state.update_data(track_mode=TrackMode.BINARY.value, target_value=None)
        await state.set_state(CreateActivityStates.waiting_title)
        await callback.message.edit_text(translate("enter_title", user.locale))
        await callback.answer()

    @router.callback_query(CreateActivityStates.waiting_track_mode, F.data.startswith("track:"))
    async def choose_track_mode(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        track_mode = TrackMode(callback.data.split(":", maxsplit=1)[1])
        await state.update_data(track_mode=track_mode.value, target_value=None)
        await state.set_state(CreateActivityStates.waiting_title)
        await callback.message.edit_text(translate("enter_title", user.locale))
        await callback.answer()

    @router.message(CreateActivityStates.waiting_title)
    async def receive_title(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        await state.update_data(title=message.text.strip())
        await state.set_state(CreateActivityStates.waiting_description)
        await message.answer(translate("enter_description", user.locale))

    @router.message(CreateActivityStates.waiting_description)
    async def receive_description(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        description = None if message.text.strip() == "-" else message.text.strip()
        await state.update_data(description=description)
        data = await state.get_data()
        if data.get("track_mode") == TrackMode.COUNT.value:
            await state.set_state(CreateActivityStates.waiting_target_value)
            await message.answer(translate("enter_target_value", user.locale))
            return
        await state.set_state(CreateActivityStates.waiting_weekdays)
        await message.answer(
            translate("choose_weekdays", user.locale),
            reply_markup=weekdays_keyboard(user.locale, data.get("weekdays_mask", 0)),
        )

    @router.message(CreateActivityStates.waiting_target_value)
    async def receive_target_value(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        try:
            target_value = _parse_positive_int(message.text)
        except ValueError:
            await message.answer(translate("invalid_positive_number", user.locale))
            return
        await state.update_data(target_value=target_value)
        data = await state.get_data()
        await state.set_state(CreateActivityStates.waiting_weekdays)
        await message.answer(
            translate("choose_weekdays", user.locale),
            reply_markup=weekdays_keyboard(user.locale, data.get("weekdays_mask", 0)),
        )

    @router.callback_query(F.data.startswith("weekday:"))
    async def handle_weekdays(callback: CallbackQuery, state: FSMContext) -> None:
        current_state = await state.get_state()
        if current_state != CreateActivityStates.waiting_weekdays.state:
            await callback.answer()
            return
        user = await resolve_user(callback.from_user.id)
        payload = callback.data.split(":", maxsplit=1)[1]
        data = await state.get_data()
        selected = set(mask_to_weekdays(data.get("weekdays_mask", 0)))
        if payload == "done":
            if not selected:
                await callback.answer(translate("invalid_weekdays", user.locale), show_alert=True)
                return
            await state.update_data(weekdays_mask=weekdays_to_mask(selected))
            await state.set_state(CreateActivityStates.waiting_reminders)
            await callback.message.edit_text(translate("enter_reminders", user.locale))
            await callback.answer()
            return
        if payload == "all":
            selected = set(range(7))
        elif payload == "none":
            selected = set()
        else:
            day = int(payload)
            if day in selected:
                selected.remove(day)
            else:
                selected.add(day)
        mask = weekdays_to_mask(selected)
        await state.update_data(weekdays_mask=mask)
        await callback.message.edit_reply_markup(reply_markup=weekdays_keyboard(user.locale, mask))
        await callback.answer()

    @router.message(CreateActivityStates.waiting_reminders)
    async def receive_reminders(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        try:
            reminder_times = _parse_reminders(message.text)
        except ValueError:
            await message.answer(translate("invalid_time", user.locale))
            return
        data = await state.get_data()
        async with session_factory() as session:
            activity_service = ActivityService(session)
            activity = await activity_service.create_activity(
                ActivityCreate(
                    user_id=user.id,
                    kind=ActivityKind(data["kind"]),
                    track_mode=TrackMode(data.get("track_mode", TrackMode.BINARY.value)),
                    title=data["title"],
                    description=data.get("description"),
                    target_value=data.get("target_value"),
                    weekdays_mask=data["weekdays_mask"],
                    reminder_times=reminder_times,
                )
            )
            await session.commit()
        await state.clear()
        await message.answer(f"{translate('activity_created', user.locale)} #{activity.id}")
        await show_today(message, user.id, user.locale, user.timezone)

    @router.callback_query(F.data.startswith("toggle:"))
    async def toggle_activity(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        async with session_factory() as session:
            completion_service = CompletionService(session)
            achievement_service = AchievementService(session)
            try:
                await completion_service.toggle_today(user.id, activity_id, user.timezone, datetime.now(UTC))
            except LookupError:
                await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
                return
            except ActivityNotScheduledTodayError:
                await callback.answer(translate("activity_not_scheduled_today", user.locale), show_alert=True)
                return
            await achievement_service.evaluate_for_user(user.id)
            await session.commit()
        await show_today(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data.startswith("progress:"))
    async def prompt_progress(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        async with session_factory() as session:
            activity = await ActivityService(session).get_user_activity(user.id, activity_id)
        if activity is None or activity.track_mode != TrackMode.COUNT or activity.target_value is None:
            await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
            return
        current_value = None
        async with session_factory() as session:
            items = await ActivityService(session).list_today(user.id, user.timezone, datetime.now(UTC))
        for item in items:
            if item.activity_id == activity_id:
                current_value = item.current_value
                break
        if current_value is None:
            await callback.answer(translate("activity_not_scheduled_today", user.locale), show_alert=True)
            return
        await state.set_state(ProgressStates.waiting_value)
        await state.update_data(progress_activity_id=activity_id)
        await callback.message.answer(
            translate(
                "progress_prompt",
                user.locale,
                title=activity.title,
                current=current_value,
                target=activity.target_value,
            )
        )
        await callback.answer()

    @router.message(ProgressStates.waiting_value)
    async def receive_progress_value(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        data = await state.get_data()
        activity_id = data.get("progress_activity_id")
        if activity_id is None:
            await state.clear()
            return
        try:
            amount = _parse_positive_int(message.text)
        except ValueError:
            await message.answer(translate("invalid_positive_number", user.locale))
            return
        async with session_factory() as session:
            completion_service = CompletionService(session)
            achievement_service = AchievementService(session)
            try:
                completion = await completion_service.add_value_today(
                    user.id,
                    int(activity_id),
                    user.timezone,
                    amount,
                    datetime.now(UTC),
                )
            except ActivityNotScheduledTodayError:
                await message.answer(translate("activity_not_scheduled_today", user.locale))
                await state.clear()
                return
            except (LookupError, ValueError):
                await message.answer(translate("activity_not_found", user.locale))
                await state.clear()
                return
            await achievement_service.evaluate_for_user(user.id)
            await session.commit()
        await state.clear()
        async with session_factory() as session:
            activity = await ActivityService(session).get_user_activity(user.id, int(activity_id))
        target_value = activity.target_value if activity else completion.value_count or 0
        await message.answer(
            translate(
                "progress_added",
                user.locale,
                current=completion.value_count or 0,
                target=target_value,
            )
        )
        await show_today(message, user.id, user.locale, user.timezone)

    @router.callback_query(F.data.startswith("progress_reset:"))
    async def reset_progress(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        async with session_factory() as session:
            completion_service = CompletionService(session)
            try:
                await completion_service.reset_value_today(user.id, activity_id, user.timezone, datetime.now(UTC))
            except ActivityNotScheduledTodayError:
                await callback.answer(translate("activity_not_scheduled_today", user.locale), show_alert=True)
                return
            except (LookupError, ValueError):
                await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
                return
            await session.commit()
        await callback.answer(translate("progress_reset", user.locale))
        await show_today(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data.startswith("stats:"))
    async def stats_period(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        period = callback.data.split(":", maxsplit=1)[1]
        if period == "menu":
            await show_stats_menu(callback, user.locale)
            return
        if period == "activity_list":
            async with session_factory() as session:
                activities = await StatsService(session).list_user_activities(user.id)
            if not activities:
                await callback.message.edit_text(
                    translate("stats_no_activities", user.locale),
                    reply_markup=stats_keyboard(user.locale),
                )
                await callback.answer()
                return
            await callback.message.edit_text(
                translate("stats_choose_activity", user.locale),
                reply_markup=activity_stats_list_keyboard(user.locale, activities),
            )
            await callback.answer()
            return
        if period not in PERIODS:
            await callback.answer()
            return
        async with session_factory() as session:
            summary = await StatsService(session).summary_for_period(user.id, user.timezone, period, datetime.now(UTC))
        text = _format_stats_summary(summary, user.locale)
        await callback.message.edit_text(text, reply_markup=stats_keyboard(user.locale))
        await callback.answer()

    @router.callback_query(F.data.startswith("stats_activity_select:"))
    async def stats_activity_select(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        activity_id = int(callback.data.split(":", maxsplit=1)[1])
        await callback.message.edit_text(
            translate("stats_choose_period_for_activity", user.locale),
            reply_markup=activity_stats_period_keyboard(user.locale, activity_id),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("stats_activity:"))
    async def stats_for_activity(callback: CallbackQuery) -> None:
        user = await resolve_user(callback.from_user.id)
        _, activity_id_str, period = callback.data.split(":")
        if period not in PERIODS:
            await callback.answer()
            return
        async with session_factory() as session:
            try:
                summary = await StatsService(session).activity_summary_for_period(
                    user.id,
                    int(activity_id_str),
                    user.timezone,
                    period,
                    datetime.now(UTC),
                )
            except LookupError:
                await callback.answer(translate("activity_not_found", user.locale), show_alert=True)
                return
        text = _format_stats_summary(summary, user.locale)
        await callback.message.edit_text(
            text,
            reply_markup=activity_stats_period_keyboard(user.locale, int(activity_id_str)),
        )
        await callback.answer()

    @router.callback_query(F.data.startswith("locale:"))
    async def change_locale(callback: CallbackQuery) -> None:
        locale = Locale(callback.data.split(":", maxsplit=1)[1])
        async with session_factory() as session:
            user_service = UserService(session)
            db_user = await user_service.ensure_user(
                telegram_id=callback.from_user.id,
                default_locale=settings.default_locale,
                default_timezone=settings.default_timezone,
            )
            await user_service.update_locale(db_user, locale)
            await session.commit()
            user = db_user
        await callback.answer(translate("locale_updated", user.locale))
        await refresh_reply_menu(callback, user.locale)
        await show_settings(callback, user.id, user.locale, user.timezone)

    @router.callback_query(F.data == "settings:timezone")
    async def request_timezone(callback: CallbackQuery, state: FSMContext) -> None:
        user = await resolve_user(callback.from_user.id)
        await state.set_state(SettingsStates.waiting_timezone)
        await callback.message.answer(translate("prompt_timezone", user.locale))
        await callback.answer()

    @router.message(SettingsStates.waiting_timezone)
    async def update_timezone(message: Message, state: FSMContext) -> None:
        user = await resolve_user(message.from_user.id)
        try:
            timezone = validate_timezone(message.text.strip())
        except ValueError:
            await message.answer(translate("invalid_timezone", user.locale))
            return
        async with session_factory() as session:
            user_service = UserService(session)
            db_user = await user_service.ensure_user(
                telegram_id=message.from_user.id,
                default_locale=settings.default_locale,
                default_timezone=settings.default_timezone,
            )
            await user_service.update_timezone(db_user, timezone)
            await session.commit()
            user = db_user
        await state.clear()
        await message.answer(translate("timezone_updated", user.locale))
        await show_settings(message, user.id, user.locale, user.timezone)

    return router


def _format_today(items, locale: Locale) -> str:
    if not items:
        return f"{translate('today_title', locale)}\n{translate('today_empty', locale)}"
    lines = [translate("today_title", locale)]
    for item in items:
        kind = translate("habit_label", locale) if item.kind == ActivityKind.HABIT else translate("task_label", locale)
        if item.track_mode == TrackMode.COUNT and item.target_value:
            status = translate("done_mark", locale) if item.done else f"{item.current_value}/{item.target_value}"
            lines.append(f"• {item.title} [{kind}] - {status}")
            continue
        status = translate("done_mark", locale) if item.done else "-"
        lines.append(f"• {item.title} [{kind}] - {status}")
    return "\n".join(lines)


def _format_activity_editor(activity, locale: Locale) -> str:
    kind = translate("habit_label", locale) if activity.kind == ActivityKind.HABIT else translate("task_label", locale)
    mode = translate("activity_mode_count", locale) if activity.track_mode == TrackMode.COUNT else translate("activity_mode_binary", locale)
    target = str(activity.target_value) if activity.target_value is not None else "-"
    reminders = ", ".join(reminder.reminder_time.strftime("%H:%M") for reminder in activity.reminders) or "-"
    return translate(
        "activity_editor_text",
        locale,
        title=activity.title,
        kind=kind,
        mode=mode,
        target=target,
        reminders=reminders,
    )


def _format_reminders_editor(activity, locale: Locale) -> str:
    reminders = "\n".join(f"• {reminder.reminder_time.strftime('%H:%M')}" for reminder in activity.reminders)
    body = reminders or translate("reminders_empty", locale)
    return f"{translate('reminders_title', locale, title=activity.title)}\n{body}"


def _format_stats_summary(summary, locale: Locale) -> str:
    top = ", ".join(f"{title} ({count})" for title, count in summary.top_activities) or "-"
    template_key = "stats_activity_template" if summary.activity_id is not None else "stats_template"
    text = translate(
        template_key,
        locale,
        title=summary.activity_title or "-",
        start=summary.start_date.isoformat(),
        end=summary.end_date.isoformat(),
        planned=summary.planned,
        completed=summary.completed,
        missed=summary.missed,
        rate=summary.completion_rate,
        current_streak=summary.current_streak,
        best_streak=summary.best_streak,
        top=top,
    )
    if summary.value_target:
        value_rate = round((summary.value_total / summary.value_target) * 100, 2) if summary.value_target else 0.0
        remaining = max(summary.value_target - summary.value_total, 0)
        average = round(summary.value_total / summary.planned, 2) if summary.planned else 0.0
        text = (
            f"{text}\n"
            f"{translate('count_label', locale)}: {summary.value_total}/{summary.value_target}\n"
            f"{translate('count_rate_label', locale)}: {value_rate}%\n"
            f"{translate('count_remaining_label', locale)}: {remaining}\n"
            f"{translate('count_average_label', locale)}: {average}"
        )
    return text


def _parse_positive_int(value: str | None) -> int:
    if value is None:
        raise ValueError("missing number")
    parsed = int(value.strip())
    if parsed <= 0:
        raise ValueError("number must be positive")
    return parsed


def _parse_single_time(value: str | None) -> time:
    reminders = _parse_reminders(value)
    if len(reminders) != 1:
        raise ValueError("expected a single time")
    return reminders[0]


def _parse_reminders(value: str | None) -> list[time]:
    if value is None:
        return []
    raw = value.strip()
    if raw == "-":
        return []
    reminders: list[time] = []
    for part in raw.split(","):
        chunk = part.strip()
        hour_str, minute_str = chunk.split(":")
        reminders.append(time(hour=int(hour_str), minute=int(minute_str)))
    return sorted(reminders)
