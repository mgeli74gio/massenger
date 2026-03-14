#!/usr/bin/env python3
import asyncio
import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from server.database.db_manager import DatabaseManager

async def init_db():
    print("🔄 Initializing database...")
    db_manager = DatabaseManager("sqlite+aiosqlite:///./messenger.db")
    await db_manager.create_tables()
    print("✅ Database initialized successfully!")

if __name__ == "__main__":
    asyncio.run(init_db())
