from aiogram.fsm.state import State, StatesGroup


class TaskConfiguration(StatesGroup):
    waiting_for_task_name = State()
    waiting_for_task_type = State()
