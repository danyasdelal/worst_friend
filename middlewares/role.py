from typing import Any, Awaitable, Callable, Dict
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from sqlalchemy import select
from database.database import async_session
from database.models import User

class RoleMiddleware(BaseMiddleware):
    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        if not isinstance(event, (Message, CallbackQuery)):
            return await handler(event, data)

        telegram_id = event.from_user.id
        bot = data.get("bot")
        
        async with async_session() as session:
            result = await session.execute(select(User).where(User.telegram_id == telegram_id))
            user = result.scalar_one_or_none()
            
            needs_notification = False
            
            if not user:
                admins_result = await session.execute(select(User).where(User.role == 'admin'))
                admins = admins_result.scalars().all()
                
                # First ever user becomes admin, else pending
                role = "admin" if len(admins) == 0 else "pending"
                
                user = User(
                    telegram_id=telegram_id,
                    username=event.from_user.username,
                    full_name=event.from_user.full_name,
                    role=role
                )
                session.add(user)
                await session.commit()
                
                if role == "pending":
                    needs_notification = True
            elif user.role == "banned" and isinstance(event, Message) and getattr(event, "text", "") == "/start":
                user.role = "pending"
                user.username = event.from_user.username
                user.full_name = event.from_user.full_name
                await session.commit()
                needs_notification = True
                
            if needs_notification and bot:
                admins_result = await session.execute(select(User).where(User.role == 'admin'))
                admins = admins_result.scalars().all()
                
                msg_text = (f"🆕 <b>Заявка на доступ:</b>\n"
                            f"Имя: {user.full_name}\n"
                            f"Username: @{user.username}\n"
                            f"ID: {telegram_id}\n\n"
                            f"Выберите роль для сотрудника:")
                
                markup = InlineKeyboardMarkup(inline_keyboard=[
                    [InlineKeyboardButton(text="Упаковщик", callback_data=f"admin_assign:{telegram_id}:packer")],
                    [InlineKeyboardButton(text="Бухгалтер (ДДС)", callback_data=f"admin_assign:{telegram_id}:accountant")],
                    [InlineKeyboardButton(text="Логист", callback_data=f"admin_assign:{telegram_id}:logist")],
                    [InlineKeyboardButton(text="Зав.Складом", callback_data=f"admin_assign:{telegram_id}:warehouse_manager")],
                    [InlineKeyboardButton(text="Администратор", callback_data=f"admin_assign:{telegram_id}:admin")],
                    [InlineKeyboardButton(text="❌ Бан", callback_data=f"admin_assign:{telegram_id}:banned")]
                ])
                for admin in admins:
                    try:
                        await bot.send_message(admin.telegram_id, msg_text, reply_markup=markup, parse_mode="HTML")
                    except Exception:
                        pass
            
            if user.role in ["pending", "banned"]:
                if isinstance(event, Message):
                    if user.role == "pending":
                        await event.answer("⛔️ Ваш аккаунт находится на рассмотрении.\nОжидайте выдачи прав администратором.")
                    else:
                        await event.answer("⛔️ Ваш доступ к боту заблокирован.\nЕсли хотите подать повторную заявку, нажмите /start")
                elif isinstance(event, CallbackQuery):
                    await event.answer("Доступ закрыт", show_alert=True)
                return # Block further execution
            
            data["db_user"] = user
            
        return await handler(event, data)
