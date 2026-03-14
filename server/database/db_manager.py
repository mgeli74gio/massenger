from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, declarative_base
from sqlalchemy import select, update, delete, and_, or_
from contextlib import asynccontextmanager
from typing import Optional, List, Dict, Any
from datetime import datetime
import uuid
import os

from .models import Base, User, Contact, Chat, ChatMember, Message

class DatabaseManager:
    def __init__(self, database_url: str = None):
        # Используем SQLite по умолчанию
        if database_url is None:
            database_url = "sqlite+aiosqlite:///./messenger.db"
        
        # Для SQLite не нужно конвертировать, для PostgreSQL оставляем как есть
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
    
    async def drop_tables(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        print("✅ Tables dropped successfully!")
    
    # User methods
    async def create_user(self, user_data: Dict[str, Any]) -> Optional[User]:
        async with self.get_session() as session:
            # Проверяем, существует ли пользователь
            existing = await self.get_user_by_username(user_data['username'])
            if existing:
                return None
            
            user = User(**user_data)
            session.add(user)
            await session.flush()
            return user
    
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
    
    async def get_user_by_phone(self, phone: str) -> Optional[User]:
        async with self.get_session() as session:
            result = await session.execute(
                select(User).where(User.phone_number == phone, User.is_deleted == False)
            )
            return result.scalar_one_or_none()
    
    async def update_user(self, user_id: str, updates: Dict[str, Any]) -> bool:
        async with self.get_session() as session:
            result = await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(**updates, updated_at=datetime.utcnow())
            )
            return result.rowcount > 0
    
    async def update_user_status(self, user_id: str, is_online: bool):
        async with self.get_session() as session:
            await session.execute(
                update(User)
                .where(User.id == user_id)
                .values(is_online=is_online, last_seen=datetime.utcnow())
            )
    
    # Contact methods
    async def add_contact(self, user_id: str, contact_id: str, nickname: str = None):
        async with self.get_session() as session:
            contact = Contact(
                id=str(uuid.uuid4()),
                user_id=user_id,
                contact_id=contact_id,
                nickname=nickname
            )
            session.add(contact)
            await session.flush()
            return contact
    
    async def get_contacts(self, user_id: str) -> List[Dict]:
        async with self.get_session() as session:
            result = await session.execute(
                select(Contact).where(Contact.user_id == user_id, Contact.is_blocked == False)
            )
            contacts = []
            for contact in result.scalars():
                user = await self.get_user(contact.contact_id)
                if user:
                    contacts.append({
                        'contact_id': contact.contact_id,
                        'username': user.username,
                        'first_name': user.first_name,
                        'last_name': user.last_name,
                        'nickname': contact.nickname,
                        'is_online': user.is_online,
                        'avatar_url': user.avatar_url
                    })
            return contacts
    
    async def block_contact(self, user_id: str, contact_id: str) -> bool:
        async with self.get_session() as session:
            result = await session.execute(
                update(Contact)
                .where(
                    and_(
                        Contact.user_id == user_id,
                        Contact.contact_id == contact_id
                    )
                )
                .values(is_blocked=True)
            )
            return result.rowcount > 0
    
    # Chat methods
    async def create_private_chat(self, user1_id: str, user2_id: str) -> Optional[Chat]:
        async with self.get_session() as session:
            # Проверяем, существует ли уже чат между этими пользователями
            existing = await session.execute(
                select(Chat)
                .join(ChatMember)
                .where(
                    Chat.type == 'private',
                    ChatMember.user_id.in_([user1_id, user2_id])
                )
                .group_by(Chat.id)
                .having(func.count(ChatMember.user_id) == 2)
            )
            
            if existing.first():
                return existing.first()[0]
            
            # Создаем новый чат
            chat = Chat(
                id=str(uuid.uuid4()),
                type='private'
            )
            session.add(chat)
            await session.flush()
            
            # Добавляем участников
            for user_id in [user1_id, user2_id]:
                member = ChatMember(
                    id=str(uuid.uuid4()),
                    user_id=user_id,
                    chat_id=chat.id,
                    role='member'
                )
                session.add(member)
            
            return chat
    
    async def create_group_chat(self, name: str, creator_id: str, member_ids: List[str]) -> Optional[Chat]:
        async with self.get_session() as session:
            chat = Chat(
                id=str(uuid.uuid4()),
                name=name,
                type='group',
                created_by=creator_id
            )
            session.add(chat)
            await session.flush()
            
            # Добавляем создателя
            creator_member = ChatMember(
                id=str(uuid.uuid4()),
                user_id=creator_id,
                chat_id=chat.id,
                role='creator'
            )
            session.add(creator_member)
            
            # Добавляем остальных участников
            for member_id in member_ids:
                if member_id != creator_id:
                    member = ChatMember(
                        id=str(uuid.uuid4()),
                        user_id=member_id,
                        chat_id=chat.id,
                        role='member'
                    )
                    session.add(member)
            
            return chat
    
    async def get_user_chats(self, user_id: str) -> List[Dict]:
        async with self.get_session() as session:
            result = await session.execute(
                select(Chat)
                .join(ChatMember)
                .where(ChatMember.user_id == user_id)
                .order_by(Chat.updated_at.desc())
            )
            
            chats = []
            for chat in result.scalars():
                if chat.type == 'private':
                    # Находим другого участника
                    other_member = await session.execute(
                        select(ChatMember)
                        .where(
                            and_(
                                ChatMember.chat_id == chat.id,
                                ChatMember.user_id != user_id
                            )
                        )
                    )
                    other = other_member.scalar_one_or_none()
                    if other:
                        other_user = await self.get_user(other.user_id)
                        if other_user:
                            chat_info = {
                                'id': chat.id,
                                'type': 'private',
                                'name': f"{other_user.first_name or ''} {other_user.last_name or ''}".strip() or other_user.username,
                                'avatar_url': other_user.avatar_url,
                                'is_online': other_user.is_online,
                                'last_seen': other_user.last_seen,
                                'updated_at': chat.updated_at
                            }
                            chats.append(chat_info)
                else:
                    # Подсчитываем количество участников
                    members_count = await session.execute(
                        select(func.count(ChatMember.id))
                        .where(ChatMember.chat_id == chat.id)
                    )
                    chat_info = {
                        'id': chat.id,
                        'type': 'group',
                        'name': chat.name,
                        'avatar_url': chat.avatar_url,
                        'member_count': members_count.scalar(),
                        'updated_at': chat.updated_at
                    }
                    chats.append(chat_info)
            
            return chats
    
    # Message methods
    async def create_message(self, message_data: Dict[str, Any]) -> Optional[Message]:
        async with self.get_session() as session:
            message = Message(**message_data)
            session.add(message)
            await session.flush()
            
            # Обновляем время последнего обновления чата
            await session.execute(
                update(Chat)
                .where(Chat.id == message_data['chat_id'])
                .values(updated_at=datetime.utcnow())
            )
            
            return message
    
    async def get_chat_messages(self, chat_id: str, limit: int = 50, before: datetime = None) -> List[Message]:
        async with self.get_session() as session:
            query = select(Message).where(
                Message.chat_id == chat_id,
                Message.deleted_at == None
            )
            
            if before:
                query = query.where(Message.created_at < before)
            
            query = query.order_by(Message.created_at.desc()).limit(limit)
            
            result = await session.execute(query)
            return result.scalars().all()
    
    async def mark_messages_as_read(self, message_ids: List[str], user_id: str):
        async with self.get_session() as session:
            for message_id in message_ids:
                await session.execute(
                    update(Message)
                    .where(Message.id == message_id)
                    .values(is_read=True)
                )