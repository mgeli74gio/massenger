from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker
from sqlalchemy import select, update, delete, and_, or_
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import os

from .models import Base, User, Contact, Chat, ChatMember, Message

class DatabaseManager:
    def __init__(self, database_url: str = None):
        if database_url is None:
            database_url = "sqlite+aiosqlite:///./messenger.db"
        
        self.engine = create_async_engine(
            database_url,
            echo=True,
            future=True
        )
        self.async_session = sessionmaker(
            self.engine, class_=AsyncSession, expire_on_commit=False
        )
    
    @asynccontextmanager
    async def get_session(self):
        async with self.async_session() as session:
            try:
                yield session
                await session.commit()
            except Exception:
                await session.rollback()
                raise
            finally:
                await session.close()
    
    async def create_tables(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        print("✅ Tables created successfully!")
    
    async def get_user(self, user_id: str) -> Optional[User]:
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.id == user_id, User.is_deleted == False)
            )
            return result.scalar_one_or_none()
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.username == username, User.is_deleted == False)
            )
            return result.scalar_one_or_none()
    
    async def create_user(self, user_data: Dict[str, Any]) -> Optional[User]:
        async with self.get_session() as session:
            # Проверяем, существует ли пользователь
            existing = await self.get_user_by_username(user_data['username'])
            if existing:
                return None
            
            # Создаем нового пользователя
            user = User(**user_data)
            session.add(user)
            await session.flush()
            await session.refresh(user)
            return user
