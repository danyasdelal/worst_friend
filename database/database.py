from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
from sqlalchemy.orm import DeclarativeBase

from config import config


class Base(DeclarativeBase):
    pass


engine = create_async_engine(config.db_url, echo=False)
async_session = async_sessionmaker(engine, expire_on_commit=False)


async def init_db():
    # Явный импорт всех моделей гарантирует их регистрацию на Base до create_all
    import database.models  # noqa: F401
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
