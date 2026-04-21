from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery, Message, InlineKeyboardMarkup, InlineKeyboardButton
from database.database import async_session
from database.models import User
from sqlalchemy import select

router = Router()

ROLE_NAMES = {
    "packer": "Упаковщик",
    "accountant": "Бухгалтер (ДДС)",
    "logist": "Логист",
    "warehouse_manager": "Зав. Складом",
    "admin": "Администратор",
    "banned": "Заблокирован"
}

@router.callback_query(F.data.startswith("admin_assign:"))
async def assign_role(call: CallbackQuery, bot: Bot):
    parts = call.data.split(":")
    target_id = int(parts[1])
    new_role = parts[2]
    
    async with async_session() as session:
        # Check if caller is admin (just in case, although router should be protected, wait, we don't have role checks in standard callbacks yet. Let's do it manually)
        caller_res = await session.execute(select(User).where(User.telegram_id == call.from_user.id))
        caller = caller_res.scalar_one_or_none()
        if not caller or caller.role != "admin":
            return await call.answer("Нет прав!", show_alert=True)
            
        target_res = await session.execute(select(User).where(User.telegram_id == target_id))
        target_user = target_res.scalar_one_or_none()
        if not target_user:
            return await call.answer("Пользователь не найден", show_alert=True)
            
        # Иерархия админов
        if target_user.id == caller.id:
            return await call.answer("Вы не можете изменять права самому себе!", show_alert=True)
        if target_user.role == "admin" and target_user.id < caller.id:
            return await call.answer("Доступ запрещен: этот Администратор старше вас по иерархии!", show_alert=True)
            
        target_user.role = new_role
        await session.commit()
        
    await call.message.edit_text(
        f"{call.message.text}\n\n✅ <b>Решение:</b> выдана роль <b>{ROLE_NAMES.get(new_role, new_role)}</b>",
        reply_markup=None,
        parse_mode="HTML"
    )
    
    # Notify user
    try:
        if new_role == "banned":
            await bot.send_message(target_id, "⛔️ Ваша заявка отклонена. Доступ запрещен.")
        else:
            await bot.send_message(target_id, f"🎉 Ваша заявка одобрена!\nВам выдана роль: <b>{ROLE_NAMES.get(new_role, new_role)}</b>\nОтправьте /start для обновления меню.", parse_mode="HTML")
    except Exception:
        pass
        
    await call.answer("Роль назначена!")

@router.message(F.text == "⚙️ Пользователи")
async def show_users(message: Message, db_user: User):
    if db_user.role != "admin":
        return await message.answer("Нет доступа.")
        
    async with async_session() as session:
        res = await session.execute(select(User).order_by(User.id))
        users = res.scalars().all()
        
    if not users:
        return await message.answer("Пользователей нет.")
        
    await message.answer("👥 <b>Список пользователей:</b>", parse_mode="HTML")
    
    for u in users:
        r_name = ROLE_NAMES.get(u.role, u.role)
        text = f"👤 {u.full_name} (@{u.username if u.username else 'нет'})\nID: <code>{u.telegram_id}</code>\nТекущая роль: <b>{r_name}</b>"
        
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✏️ Изменить роль", callback_data=f"admin_change_role_start:{u.telegram_id}")],
            [InlineKeyboardButton(text="❌ Удалить (Бан)", callback_data=f"admin_assign:{u.telegram_id}:banned")]
        ])
        await message.answer(text, reply_markup=markup, parse_mode="HTML")

@router.callback_query(F.data.startswith("admin_change_role_start:"))
async def change_role_start(call: CallbackQuery, db_user: User):
    if db_user.role != "admin":
        return await call.answer("Нет доступа.", show_alert=True)
        
    target_id = int(call.data.split(":")[1])
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Упаковщик", callback_data=f"admin_assign:{target_id}:packer")],
        [InlineKeyboardButton(text="Бухгалтер (ДДС)", callback_data=f"admin_assign:{target_id}:accountant")],
        [InlineKeyboardButton(text="Логист", callback_data=f"admin_assign:{target_id}:logist")],
        [InlineKeyboardButton(text="Зав.Складом", callback_data=f"admin_assign:{target_id}:warehouse_manager")],
        [InlineKeyboardButton(text="Администратор", callback_data=f"admin_assign:{target_id}:admin")]
    ])
    
    # We shouldn't append to text if it already has "Выберите новую роль:"
    base_text = call.message.text.split("\n\nВыберите")[0]
    await call.message.edit_text(base_text + "\n\n👇 Выберите новую роль:", reply_markup=markup, parse_mode="HTML")
    await call.answer()

@router.message(F.text.startswith("/setrole "))
async def manual_setrole(message: Message, db_user: User):
    if db_user.role != "admin":
        return await message.answer("Нет доступа.")
        
    parts = message.text.split(" ")
    if len(parts) != 3:
        return await message.answer("Использование: /setrole 123456789 admin")
        
    try:
        t_id = int(parts[1])
    except ValueError:
        return await message.answer("ID должен быть числом.")
        
    new_role = parts[2]
    if new_role not in ROLE_NAMES and new_role != "pending":
        return await message.answer(f"Неизвестная роль. Доступные: {', '.join(ROLE_NAMES.keys())}")
        
    async with async_session() as session:
        t_res = await session.execute(select(User).where(User.telegram_id == t_id))
        t_user = t_res.scalar_one_or_none()
        if not t_user:
            return await message.answer("Пользователь с таким ID не найден.")

        full_name = t_user.full_name  # Сохраняем до закрытия сессии
        t_user.role = new_role
        await session.commit()
        
    await message.answer(f"✅ Роль пользователя {full_name} успешно изменена на {new_role}.")
