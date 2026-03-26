from aiogram.fsm.state import State, StatesGroup


class CreateActivityStates(StatesGroup):
    waiting_kind = State()
    waiting_track_mode = State()
    waiting_title = State()
    waiting_description = State()
    waiting_target_value = State()
    waiting_weekdays = State()
    waiting_reminders = State()


class SettingsStates(StatesGroup):
    waiting_timezone = State()
    waiting_activity_title = State()
    waiting_activity_target = State()
    waiting_new_reminder = State()
    waiting_edit_reminder = State()


class ProgressStates(StatesGroup):
    waiting_value = State()
