from fastapi import FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel, EmailStr
from typing import Optional, List
import uuid
from datetime import datetime, timedelta
import jwt
import bcrypt

from .database.db_manager_simple import DatabaseManager
security = HTTPBearer(auto_error=True)  # auto_error=True чтобы автоматически возвращать 403

app = FastAPI(title="Messenger API")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Security
security = HTTPBearer(auto_error=False)  # Не выдавать ошибку автоматически
SECRET_KEY = "your-secret-key-change-this"
ALGORITHM = "HS256"

# Database
db_manager = DatabaseManager("sqlite+aiosqlite:///./messenger.db")

# Pydantic models
class UserCreate(BaseModel):
    username: str
    password: str
    phone_number: Optional[str] = None
    email: Optional[EmailStr] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None

class UserLogin(BaseModel):
    username: str
    password: str

class TokenResponse(BaseModel):
    access_token: str
    token_type: str
    user_id: str

@app.get("/")
async def root():
    return {
        "message": "Messenger API is running",
        "version": "1.0.0",
        "status": "online",
        "database": "SQLite"
    }

@app.post("/api/auth/register", response_model=TokenResponse)
async def register(user_data: UserCreate):
    try:
        # Проверяем существование пользователя
        existing = await db_manager.get_user_by_username(user_data.username)
        if existing:
            raise HTTPException(status_code=400, detail="Username already exists")
        
        # Хешируем пароль
        password_hash = bcrypt.hashpw(user_data.password.encode('utf-8'), bcrypt.gensalt())
        
        # Создаем пользователя
        user = await db_manager.create_user({
            "id": str(uuid.uuid4()),
            "username": user_data.username,
            "password_hash": password_hash.decode('utf-8'),
            "phone_number": user_data.phone_number,
            "email": user_data.email,
            "first_name": user_data.first_name,
            "last_name": user_data.last_name
        })
        
        if not user:
            raise HTTPException(status_code=500, detail="Failed to create user")
        
        # Генерируем токен
        token = jwt.encode({
            "sub": user.id,
            "username": user.username,
            "exp": datetime.utcnow() + timedelta(days=7)
        }, SECRET_KEY, algorithm=ALGORITHM)
        
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user_id=user.id
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in register: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/auth/login", response_model=TokenResponse)
async def login(login_data: UserLogin):
    try:
        user = await db_manager.get_user_by_username(login_data.username)
        if not user:
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        if not bcrypt.checkpw(
            login_data.password.encode('utf-8'), 
            user.password_hash.encode('utf-8')
        ):
            raise HTTPException(status_code=401, detail="Invalid credentials")
        
        token = jwt.encode({
            "sub": user.id,
            "username": user.username,
            "exp": datetime.utcnow() + timedelta(days=7)
        }, SECRET_KEY, algorithm=ALGORITHM)
        
        return TokenResponse(
            access_token=token,
            token_type="bearer",
            user_id=user.id
        )
    except HTTPException:
        raise
    except Exception as e:
        print(f"Error in login: {e}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/users/me")
async def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    try:
        # Получаем токен из заголовка Authorization
        token = credentials.credentials
        
        # Декодируем токен
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        # Получаем пользователя из БД
        user = await db_manager.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        # Возвращаем данные пользователя
        return {
            "id": user.id,
            "username": user.username,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "email": user.email,
            "phone_number": user.phone_number,
            "avatar_url": user.avatar_url,
            "is_online": user.is_online,
            "last_seen": user.last_seen
        }
    except jwt.ExpiredSignatureError:
        raise HTTPException(status_code=401, detail="Token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Invalid token")
    except Exception as e:
        print(f"Error in get_current_user: {e}")
        raise HTTPException(status_code=500, detail=str(e))
    
# Добавим debug endpoint для проверки
@app.get("/debug/users")
async def debug_users():
    """Debug endpoint to see all users"""
    # Это временный эндпоинт для отладки
    return {"message": "Debug endpoint"}

@app.get("/debug/test")
async def debug_test(token: str):
    """Тестовый эндпоинт для проверки токена"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return {"status": "ok", "payload": payload}
    except Exception as e:
        return {"status": "error", "error": str(e)}