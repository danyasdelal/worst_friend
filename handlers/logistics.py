from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from datetime import datetime, timedelta
from database.database import async_session
from database.models import User, LogisticsRecord
from services.google_sheets import gsheets
from config import config
from utils.helpers import validate_date
from utils.keyboards import make_inline

router = Router()

class LogisticsFSM(StatesGroup):
    date = State()
    marketplace = State()
    client_ip = State()
    boxes_count = State()
    pallets_count = State()
    driver = State()
    driver_pay = State()
    client_price = State()
    confirm = State()

MARKETPLACES = ["WB Коледино", "WB Казань", "WB Тула", "WB Подольск", "Другой"]
DRIVERS = ["Шоах Газель", "Другой водитель"]
TAX_RATE = 0.07


@router.message(F.text == "🚛 Логистика")
@router.message(Command("logistics"))
async def logistics_start(message: Message, db_user: User, state: FSMContext):
    if db_user.role not in ["admin", "logist"]:
        return await message.answer("У вас нет доступа к этому модулю.")

    today = datetime.now().strftime("%d.%m.%Y")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")
    await state.set_state(LogisticsFSM.date)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сегодня", callback_data=f"log_date:{today}"),
         InlineKeyboardButton(text="Вчера", callback_data=f"log_date:{yesterday}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
    ])
    await message.answer("🚛 Новая отгрузка на ВБ.\nВведите дату в чат (ДД.ММ.ГГГГ) или выберите из списка:", reply_markup=markup)

@router.callback_query(LogisticsFSM.date, F.data.startswith("log_date:"))
async def logistics_date_cb(call: CallbackQuery, state: FSMContext):
    date_val = call.data.split(":", 1)[1]
    await state.update_data(date=date_val)
    await state.set_state(LogisticsFSM.marketplace)
    await call.message.edit_text(f"🚛 Дата: {date_val}\n🏪 Выберите Маркетплейс:", reply_markup=make_inline(MARKETPLACES, "log_mp"))
    await call.answer()

@router.message(LogisticsFSM.date)
async def logistics_date(message: Message, state: FSMContext):
    date_text = message.text
    if not validate_date(date_text):
        return await message.answer("❌ Неверный формат даты. Введите в формате ДД.ММ.ГГГГ:")
    await state.update_data(date=date_text)
    await state.set_state(LogisticsFSM.marketplace)
    await message.answer(f"🚛 Дата: {date_text}\n🏪 Выберите Маркетплейс:", reply_markup=make_inline(MARKETPLACES, "log_mp"))

@router.callback_query(LogisticsFSM.marketplace, F.data.startswith("log_mp:"))
async def logistics_marketplace(call: CallbackQuery, state: FSMContext):
    mp = call.data.split(":", 1)[1]
    await state.update_data(marketplace=mp)
    await state.set_state(LogisticsFSM.client_ip)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
    ])
    await call.message.edit_text(f"🏪 Маркетплейс: {mp}\n👤 Напишите в чат Клиента (ИП):", reply_markup=markup)
    await call.answer()

@router.message(LogisticsFSM.client_ip)
async def logistics_client_ip(message: Message, state: FSMContext):
    await state.update_data(client_ip=message.text)
    await state.set_state(LogisticsFSM.boxes_count)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
    ])
    await message.answer(f"👤 Клиент: {message.text}\n📦 Введите в чат количество коробов (число):", reply_markup=markup)

@router.message(LogisticsFSM.boxes_count)
async def logistics_boxes(message: Message, state: FSMContext):
    try:
        boxes = int(message.text)
        await state.update_data(boxes_count=boxes)
        
        calc_pallets = 0 if boxes <= 16 else (boxes + 15) // 16
        await state.update_data(auto_pallets=calc_pallets)
        await state.set_state(LogisticsFSM.pallets_count)

        if calc_pallets == 0:
            text = f"Бот: {boxes} коробов — без палеты (0 палет)."
            btn = "0"
        else:
            text = f"Бот: {boxes} коробов > 16 → это {calc_pallets} палет(а/ы)."
            btn = str(calc_pallets)
            
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text=f"{btn} палет ✅", callback_data=f"log_pal:{btn}")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
        ])

        await message.answer(
            f"🎯 Определение палет:\n{text}\n\nПодтвердите кнопкой автоматический расчет или введите количество палет вручную (число):",
            reply_markup=markup
        )
    except ValueError:
        await message.answer("❌ Введите число.")

@router.callback_query(LogisticsFSM.pallets_count, F.data.startswith("log_pal:"))
async def logistics_pallets_cb(call: CallbackQuery, state: FSMContext):
    pallets = int(call.data.split(":", 1)[1])
    await state.update_data(pallets_count=pallets)
    await state.set_state(LogisticsFSM.driver)
    await call.message.edit_text(f"🎯 Палет: {pallets}\n🚗 Выберите водителя:", reply_markup=make_inline(DRIVERS, "log_drv"))
    await call.answer()

@router.message(LogisticsFSM.pallets_count)
async def logistics_pallets_msg(message: Message, state: FSMContext):
    try:
        pallets = int(message.text.split()[0])
        await state.update_data(pallets_count=pallets)
        await state.set_state(LogisticsFSM.driver)
        await message.answer(f"🎯 Палет: {pallets}\n🚗 Выберите водителя:", reply_markup=make_inline(DRIVERS, "log_drv"))
    except ValueError:
        await message.answer("❌ Введите число.")

@router.callback_query(LogisticsFSM.driver, F.data.startswith("log_drv:"))
async def logistics_driver(call: CallbackQuery, state: FSMContext):
    driver = call.data.split(":", 1)[1]
    await state.update_data(driver=driver)
    await state.set_state(LogisticsFSM.driver_pay)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
    ])
    await call.message.edit_text(f"🚗 Водитель: {driver}\n💵 Сколько заплатили водителю? Введите число в чат:", reply_markup=markup)
    await call.answer()

@router.message(LogisticsFSM.driver_pay)
async def logistics_driver_pay(message: Message, state: FSMContext):
    try:
        pay = int(message.text.replace(" ", ""))
        await state.update_data(driver_pay=pay)
        await state.set_state(LogisticsFSM.client_price)
        
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
        ])
        await message.answer(f"💵 ЗП водителю: {pay}\n📋 Введите сумму, которую выставили клиенту (выручка клиента):", reply_markup=markup)
    except ValueError:
        await message.answer("❌ Введите число.")

@router.message(LogisticsFSM.client_price)
async def logistics_client_price(message: Message, state: FSMContext):
    try:
        client_price = int(message.text.replace(" ", ""))
        data = await state.get_data()
        driver_pay = data['driver_pay']
        tax = int(client_price * TAX_RATE)
        profit = client_price - tax - driver_pay

        await state.update_data(client_price=client_price, tax=tax, profit=profit)

        warn = "⚠️ (убыток)" if profit < 0 else "✅ (в плюсе)"
        text = (f"📊 Итог по рейсу:\n"
                f"Клиент: {data['client_ip']} -> {data['marketplace']}\n"
                f"- Выручка: {client_price} руб.\n"
                f"- Водителю: {driver_pay} руб.\n"
                f"- Налог {int(TAX_RATE*100)}%: {tax} руб.\n"
                f"- Заработок: <b>{profit} руб.</b> {warn}\n\n"
                f"Сохранить?")

        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="✅ СОХРАНИТЬ", callback_data="log_confirm:yes")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
        ])
        await state.set_state(LogisticsFSM.confirm)
        await message.answer(text, reply_markup=markup, parse_mode="HTML")
    except ValueError:
        await message.answer("❌ Введите число.")

@router.callback_query(LogisticsFSM.confirm, F.data == "log_confirm:yes")
async def logistics_confirm(call: CallbackQuery, state: FSMContext, db_user: User):
    data = await state.get_data()
    async with async_session() as session:
        record = LogisticsRecord(
            date=data['date'],
            marketplace=data['marketplace'],
            client_ip=data['client_ip'],
            boxes_count=data['boxes_count'],
            pallets_count=data['pallets_count'],
            driver=data['driver'],
            driver_pay=data['driver_pay'],
            client_price=data['client_price'],
            tax=data['tax'],
            profit=data['profit'],
            user_id=db_user.id
        )
        session.add(record)
        await session.commit()

    await call.message.edit_text("⏳ Сохранение в Google Sheets...")
    await gsheets.append_row(config.sheet_id_logistics, "Логистика WB", [
        data['date'], data['driver'], "WB", data['boxes_count'], data['pallets_count'],
        data['driver_pay'], data['client_price'], data['tax'], data['profit'], db_user.username
    ])

    await state.clear()
    await call.message.edit_text("✅ Отгрузка (Логистика) успешно сохранена в базу и Sheets!")
    await call.answer()
