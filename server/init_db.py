import asyncio
from database.db_manager import DatabaseManager
from database.models import Base

async def init_db():
    db_manager = DatabaseManager("postgresql://messenger:messenger@postgres/messenger")
    await db_manager.create_tables()
    print("Database initialized successfully!")

if __name__ == "__main__":
    asyncio.run(init_db())