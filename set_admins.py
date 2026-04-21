import asyncio
from database.database import async_session, init_db
from database.models import User
from sqlalchemy import select

async def set_admins():
    await init_db()
    admin_ids = [5232725525, 1036423703]
    
    async with async_session() as session:
        for tid in admin_ids:
            res = await session.execute(select(User).where(User.telegram_id == tid))
            user = res.scalar_one_or_none()
            if user:
                print(f"User {tid} found. Updating role to admin...")
                user.role = "admin"
            else:
                print(f"User {tid} not found. Creating as admin...")
                user = User(
                    telegram_id=tid,
                    username=f"admin_{tid}",
                    full_name="Администратор",
                    role="admin"
                )
                session.add(user)
        await session.commit()
    print("Admins successfully set in database!")

if __name__ == "__main__":
    asyncio.run(set_admins())
