import re
from aiogram import Router, F
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery, ReplyKeyboardRemove
from aiogram.fsm.context import FSMContext

router = Router()

DATE_PATTERN = re.compile(r"^\d{2}\.\d{2}\.\d{4}$")
TIME_PATTERN = re.compile(r"^\d{1,2}[:.]\d{2}$")


def validate_date(text: str) -> bool:
    """Проверяет, что строка соответствует формату ДД.ММ.ГГГГ."""
    return bool(DATE_PATTERN.match(text))


def validate_time(text: str) -> bool:
    """Проверяет, что строка соответствует формату ЧЧ:ММ (или ЧЧ.ММ)."""
    return bool(TIME_PATTERN.match(text))


def calc_hours(start_str: str, end_str: str) -> int:
    """
    Вычисляет количество отработанных часов.
    Поддерживает ночные смены (например, 22:00 → 06:00 = 8 часов).
    Принимает формат ЧЧ:ММ или ЧЧ.ММ. Минимум 1 час.
    """
    # Нормализация разделителя
    start_str = start_str.replace(".", ":")
    end_str = end_str.replace(".", ":")
    try:
        sh, sm = map(int, start_str.split(":"))
        eh, em = map(int, end_str.split(":"))
    except (ValueError, AttributeError):
        return 1

    start_minutes = sh * 60 + sm
    end_minutes = eh * 60 + em

    diff_minutes = end_minutes - start_minutes
    if diff_minutes <= 0:
        # Ночная смена — добавляем 24 часа
        diff_minutes += 24 * 60

    hours = max(1, diff_minutes // 60)
    return hours


@router.callback_query(F.data == "cancel_fsm")
async def cancel_fsm_call(call: CallbackQuery, state: FSMContext):
    """Глобальный обработчик кнопки Отмена в inline-меню."""
    await state.clear()
    await call.message.edit_text("❌ Действие отменено.")
    await call.answer()


@router.message(Command("cancel"))
async def cancel_handler(message: Message, state: FSMContext):
    """Глобальный обработчик команды /cancel."""
    current = await state.get_state()
    await state.clear()
    if current:
        await message.answer(
            "❌ Действие отменено. Можете начать заново.",
            reply_markup=ReplyKeyboardRemove()
        )
    else:
        await message.answer("Нет активного действия для отмены.")
