from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton


def make_keyboard(items: list[str]) -> ReplyKeyboardMarkup:
    """Создаёт ReplyKeyboard с кнопками из списка строк (по одной на строку)."""
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=item)] for item in items],
        resize_keyboard=True
    )


def make_inline(items: list[str], callback_prefix: str, back_data: str | None = None, cols: int = 2) -> InlineKeyboardMarkup:
    """Создаёт InlineKeyboard с кнопками из списка строк.

    Args:
        items: список текстов для кнопок
        callback_prefix: префикс callback_data (формат: "prefix:item")
        back_data: если указан, добавляет кнопку "Назад" с этим callback_data
        cols: кнопок в одном ряду (по умолчанию 2)
    """
    buttons = []
    row = []
    for item in items:
        cb_data = f"{callback_prefix}:{item[:40]}"
        row.append(InlineKeyboardButton(text=item, callback_data=cb_data))
        if len(row) == cols:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    if back_data:
        buttons.append([InlineKeyboardButton(text="↩️ Назад", callback_data=back_data)])
    else:
        buttons.append([InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")])
    return InlineKeyboardMarkup(inline_keyboard=buttons)
