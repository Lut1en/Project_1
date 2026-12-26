from aiogram.fsm.state import State, StatesGroup


class TaskConfiguration(StatesGroup):
    waiting_for_task_name = State()
    waiting_for_comment = State()
    waiting_for_task_type = State()
    waiting_for_interval = State()
    waiting_for_date = State()
    waiting_for_time = State()
    waitnig_for_confirmation = State()
