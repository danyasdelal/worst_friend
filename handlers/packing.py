from aiogram import Router, F
from aiogram.types import Message, CallbackQuery, InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State
from datetime import datetime, timedelta
from database.database import async_session
from database.models import User, PackingRecord
from services.google_sheets import gsheets
from config import config
from utils.helpers import validate_date
from utils.keyboards import make_inline

router = Router()

class PackingFSM(StatesGroup):
    date = State()
    employee = State()
    client_ip = State()
    item_type = State()
    count = State()
    price_per_item = State()
    defect_count = State()

EMPLOYEES = ["Гоар", "Мунира", "Румия", "Анастасия", "Анна", "Фатима", "Светлана", "Другой"]
CLIENTS = ["Попов", "Свиридова", "Другой"]


@router.message(F.text == "📦 Упаковка")
@router.message(Command("packing"))
async def packing_start(message: Message, db_user: User, state: FSMContext):
    if db_user.role not in ["admin", "warehouse_manager", "packer"]:
        return await message.answer("У вас нет доступа к этому модулю.")

    today = datetime.now().strftime("%d.%m.%Y")
    yesterday = (datetime.now() - timedelta(days=1)).strftime("%d.%m.%Y")
    await state.set_state(PackingFSM.date)
    await state.update_data(packing_items=[])
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сегодня", callback_data=f"pack_date:{today}"),
         InlineKeyboardButton(text="Вчера", callback_data=f"pack_date:{yesterday}")],
        [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
    ])
    await message.answer("📦 Отчет по упаковке товара.\nВведите дату в чат (ДД.ММ.ГГГГ) или выберите:", reply_markup=markup)

@router.callback_query(PackingFSM.date, F.data.startswith("pack_date:"))
async def packing_date_cb(call: CallbackQuery, state: FSMContext):
    date_val = call.data.split(":", 1)[1]
    await state.update_data(date=date_val)
    await state.set_state(PackingFSM.employee)
    await call.message.edit_text(f"📅 Дата: {date_val}\n👤 Выберите кто упаковал товар:", reply_markup=make_inline(EMPLOYEES, "pack_emp"))
    await call.answer()

@router.message(PackingFSM.date)
async def packing_date_msg(message: Message, state: FSMContext):
    if not validate_date(message.text):
        return await message.answer("❌ Неверный формат даты. Введите в формате ДД.ММ.ГГГГ:")
    await state.update_data(date=message.text)
    await state.set_state(PackingFSM.employee)
    await message.answer(f"📅 Дата: {message.text}\n👤 Выберите кто упаковал товар:", reply_markup=make_inline(EMPLOYEES, "pack_emp"))

@router.callback_query(PackingFSM.employee, F.data.startswith("pack_emp:"))
async def packing_emp(call: CallbackQuery, state: FSMContext):
    emp = call.data.split(":", 1)[1]
    await state.update_data(employee=emp)
    await state.set_state(PackingFSM.client_ip)
    await call.message.edit_text(f"👤 Сотрудник: {emp}\n🏢 Выберите клиента (ИП):", reply_markup=make_inline(CLIENTS, "pack_client"))
    await call.answer()

@router.callback_query(PackingFSM.client_ip, F.data.startswith("pack_client:"))
async def packing_client_cb(call: CallbackQuery, state: FSMContext):
    client = call.data.split(":", 1)[1]
    await state.update_data(client_ip=client)
    await state.set_state(PackingFSM.item_type)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]])
    await call.message.edit_text(f"🏢 Клиент: {client}\n📦 Введите текстом вид товара (например 'чайная пара'):", reply_markup=markup)
    await call.answer()

@router.message(PackingFSM.client_ip)
async def packing_client_msg(message: Message, state: FSMContext):
    await state.update_data(client_ip=message.text)
    await state.set_state(PackingFSM.item_type)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]])
    await message.answer(f"🏢 Клиент: {message.text}\n📦 Введите текстом вид товара (например 'чайная пара'):", reply_markup=markup)

@router.message(PackingFSM.item_type)
async def packing_item_type(message: Message, state: FSMContext):
    await state.update_data(item_type=message.text)
    await state.set_state(PackingFSM.count)
    
    markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]])
    await message.answer(f"Товар: {message.text}\n🔢 Введите количество единиц товара (число):", reply_markup=markup)

@router.message(PackingFSM.count)
async def packing_count(message: Message, state: FSMContext):
    try:
        count = int(message.text)
        await state.update_data(count=count)
        await state.set_state(PackingFSM.price_per_item)
        
        markup = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]])
        await message.answer(f"Единиц: {count}\n💰 Введите цену за упаковку 1 шт. (руб):", reply_markup=markup)
    except ValueError:
        await message.answer("❌ Введите число.")

@router.message(PackingFSM.price_per_item)
async def packing_price(message: Message, state: FSMContext):
    try:
        price = float(message.text.replace(",", "."))
        await state.update_data(price_per_item=price)
        await state.set_state(PackingFSM.defect_count)
        
        markup = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Без брака", callback_data="pack_defect:0")],
            [InlineKeyboardButton(text="❌ Отмена", callback_data="cancel_fsm")]
        ])
        await message.answer(f"Цена 1шт: {price}\n🚫 Количество брака (введите число или выберите):", reply_markup=markup)
    except ValueError:
        await message.answer("❌ Введите число.")

async def process_packing(defect: int, message_or_call, state: FSMContext, db_user: User):
    data = await state.get_data()
    revenue = data['count'] * data['price_per_item']

    async with async_session() as session:
        record = PackingRecord(
            date=data['date'],
            employee_name=data['employee'],
            client_ip=data['client_ip'],
            item_type=data['item_type'],
            count=data['count'],
            price_per_item=data['price_per_item'],
            revenue=revenue,
            defect_count=defect,
            user_id=db_user.id
        )
        session.add(record)
        await session.commit()

    if isinstance(message_or_call, CallbackQuery):
        await message_or_call.message.edit_text("⏳ Сохранение в Google Sheets...")
    else:
        await message_or_call.answer("⏳ Сохранение в Google Sheets...")

    await gsheets.append_row(config.sheet_id_packing, "Отчет по упаковке ", [
        data['date'], data['employee'], data['client_ip'], data['item_type'],
        data['count'], data['price_per_item'], revenue, defect, db_user.username
    ])

    packing_items = data.get('packing_items', [])
    packing_items.append({
        "client": data['client_ip'],
        "item": data['item_type'],
        "count": data['count'],
        "revenue": revenue
    })
    await state.update_data(packing_items=packing_items)

    text = f"✅ Запись сохранена!\nВыручка за партию '{data['item_type']}': <b>{revenue} руб.</b>"
    
    markup = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Добавить ещё партию", callback_data="pack_more")],
        [InlineKeyboardButton(text="Завершить отчет", callback_data="pack_finish")]
    ])
    
    if isinstance(message_or_call, CallbackQuery):
        await message_or_call.message.edit_text(text, reply_markup=markup, parse_mode="HTML")
        await message_or_call.answer()
    else:
        await message_or_call.answer(text, reply_markup=markup, parse_mode="HTML")

@router.callback_query(PackingFSM.defect_count, F.data.startswith("pack_defect:"))
async def packing_defect_cb(call: CallbackQuery, state: FSMContext, db_user: User):
    defect = int(call.data.split(":", 1)[1])
    await process_packing(defect, call, state, db_user)

@router.message(PackingFSM.defect_count)
async def packing_defect_msg(message: Message, state: FSMContext, db_user: User):
    try:
        defect = int(message.text)
        await process_packing(defect, message, state, db_user)
    except ValueError:
        await message.answer("❌ Ошибка. Введите число.")

@router.callback_query(F.data == "pack_more")
async def packing_more(call: CallbackQuery, state: FSMContext):
    await state.set_state(PackingFSM.employee)
    await call.message.edit_text("👤 Запись новой партии.\nВыберите кто упаковал:", reply_markup=make_inline(EMPLOYEES, "pack_emp"))
    await call.answer()

@router.callback_query(F.data == "pack_finish")
async def packing_finish(call: CallbackQuery, state: FSMContext):
    data = await state.get_data()
    packing_items = data.get('packing_items', [])

    total_rev = sum(i['revenue'] for i in packing_items)
    text = f"✅ Отчет по упаковке за {data['date']} готов!\n\nИтоговая выручка за все партии: <b>{total_rev} руб.</b>"
    await state.clear()
    await call.message.edit_text(text, parse_mode="HTML")
    await call.answer()
