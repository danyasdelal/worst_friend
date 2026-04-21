import asyncio
from config import config
from services.google_sheets import gsheets


async def test_sheets():
    success = True
    print("\n--- НАЧАЛО ТЕСТА GOOGLE SHEETS ВЫГРУЗКИ ---\n")

    print("1. Тестируем: ОДДС (Fin таблица, динамическая вкладка)...")
    sheet_name = gsheets.get_current_sheet_name()
    res = await gsheets.append_row(config.sheet_id_dds, sheet_name, ["TEST", "РАСХОД", "TEST_CAT", "TEST_SUBCAT", 100, "bot_test"])
    print(f"ОДДС OK: {res}\n")
    if not res:
        success = False

    print("2. Тестируем: Логистика WB (Logistics таблица)...")
    res = await gsheets.append_row(config.sheet_id_logistics, "Логистика WB", ["TEST", "Driver", "WB", "ClientIP", 100, 4, 3000, 10000, 700, 6300, "bot_test"])
    print(f"Логистика OK: {res}\n")
    if not res:
        success = False

    print("3. Тестируем: Грузчики (Loaders таблица)...")
    res = await gsheets.append_row(config.sheet_id_loaders, "Грузчики", ["TEST", "Loader", "Client", "Combo", 0, "00:00", "01:00", 1, 350, 1000, "bot_test"])
    print(f"Грузчики OK: {res}\n")
    if not res:
        success = False

    print("4. Тестируем: График и фот (Schedule таблица)...")
    res = await gsheets.append_row(config.sheet_id_schedule, "График и фот", ["TEST", "Employee", "00:00", "01:00", 1, 350, 350, "bot_test"])
    print(f"График OK: {res}\n")
    if not res:
        success = False

    print("5. Тестируем: Отчет по упаковке (Packing таблица)...")
    res = await gsheets.append_row(config.sheet_id_packing, "Отчет по упаковке ", ["TEST", "Emp", "Client", "Item", 100, 5, 500, 0, "bot_test"])
    print(f"Упаковка OK: {res}\n")
    if not res:
        success = False

    print("------------------------------------------")
    if success:
        print("✅ ВСЕ 5 ТЕСТОВ ПРОШЛИ УСПЕШНО! Доступ есть, вкладки найдены.")
    else:
        print("❌ ОШИБКА: Один или несколько тестов провалились. Проверьте логи.")


if __name__ == "__main__":
    asyncio.run(test_sheets())
