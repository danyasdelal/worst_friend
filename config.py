from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    bot_token: str
    db_url: str = "sqlite+aiosqlite:///database.sqlite"
    
    # ID таблиц Google Sheets
    sheet_id_dds: str = ""
    sheet_id_logistics: str = ""
    sheet_id_loaders: str = ""
    sheet_id_schedule: str = ""
    sheet_id_packing: str = ""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

config = Settings()
