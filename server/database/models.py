from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Boolean, Text, JSON
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime
import uuid

Base = declarative_base()

def generate_uuid():
    return str(uuid.uuid4())

class User(Base):
    __tablename__ = 'users'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    username = Column(String(50), unique=True, nullable=False, index=True)
    phone_number = Column(String(20), unique=True, nullable=True)
    email = Column(String(100), unique=True, nullable=True)
    password_hash = Column(String(128), nullable=False)
    
    # Профиль
    first_name = Column(String(50))
    last_name = Column(String(50))
    bio = Column(Text)
    avatar_url = Column(String(500))
    status = Column(String(100), default="Hey there! I'm using Messenger")
    
    # Криптография
    public_key = Column(Text, nullable=True)
    
    # Статус
    is_online = Column(Boolean, default=False)
    last_seen = Column(DateTime, nullable=True)
    is_verified = Column(Boolean, default=False)
    is_deleted = Column(Boolean, default=False)
    
    # Настройки
    settings = Column(JSON, default={})
    
    # Таймстемпы
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class UserDevice(Base):
    __tablename__ = 'user_devices'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    device_name = Column(String(100))
    device_type = Column(String(20))
    push_token = Column(String(500))
    last_active = Column(DateTime, default=datetime.utcnow)


class Contact(Base):
    __tablename__ = 'contacts'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    contact_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    nickname = Column(String(50))
    is_blocked = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Chat(Base):
    __tablename__ = 'chats'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    name = Column(String(100))
    type = Column(String(20))  # private, group, channel
    avatar_url = Column(String(500))
    
    created_by = Column(String(36), ForeignKey('users.id'), nullable=True)
    is_public = Column(Boolean, default=False)
    invite_link = Column(String(200))
    
    permissions = Column(JSON, default={})
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class ChatMember(Base):
    __tablename__ = 'chat_members'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    chat_id = Column(String(36), ForeignKey('chats.id', ondelete='CASCADE'))
    role = Column(String(20), default='member')
    joined_at = Column(DateTime, default=datetime.utcnow)
    last_read_message_id = Column(String(36), ForeignKey('messages.id'), nullable=True)
    muted_until = Column(DateTime, nullable=True)


class Message(Base):
    __tablename__ = 'messages'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    sender_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    chat_id = Column(String(36), ForeignKey('chats.id', ondelete='CASCADE'))
    
    content_type = Column(String(20), default='text')
    content = Column(Text)
    
    reply_to_id = Column(String(36), ForeignKey('messages.id'), nullable=True)
    edited_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)
    
    is_read = Column(Boolean, default=False)
    is_delivered = Column(Boolean, default=False)
    
    media_url = Column(String(500), nullable=True)
    media_size = Column(Integer, nullable=True)
    media_duration = Column(Integer, nullable=True)
    thumbnail_url = Column(String(500), nullable=True)
    
    latitude = Column(Integer, nullable=True)
    longitude = Column(Integer, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)


class Call(Base):
    __tablename__ = 'calls'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    chat_id = Column(String(36), ForeignKey('chats.id', ondelete='CASCADE'))
    initiated_by = Column(String(36), ForeignKey('users.id'))
    call_type = Column(String(20))
    status = Column(String(20))
    started_at = Column(DateTime)
    ended_at = Column(DateTime, nullable=True)
    duration = Column(Integer, nullable=True)


class File(Base):
    __tablename__ = 'files'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    filename = Column(String(255))
    file_path = Column(String(500))
    file_size = Column(Integer)
    mime_type = Column(String(100))
    hash = Column(String(64))
    is_encrypted = Column(Boolean, default=True)
    uploaded_at = Column(DateTime, default=datetime.utcnow)


class Story(Base):
    __tablename__ = 'stories'
    
    id = Column(String(36), primary_key=True, default=generate_uuid)
    user_id = Column(String(36), ForeignKey('users.id', ondelete='CASCADE'))
    media_url = Column(String(500))
    media_type = Column(String(20))
    caption = Column(Text)
    viewers = Column(JSON, default=list)
    expires_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.utcnow)
