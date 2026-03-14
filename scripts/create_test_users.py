#!/usr/bin/env python3
import requests
import json
import time
import sys

# Настройки
BASE_URL = "http://127.0.0.1:8001"
TIMEOUT = 10

def print_colored(text, color):
    """Цветной вывод в терминал"""
    colors = {
        'red': '\033[91m',
        'green': '\033[92m',
        'yellow': '\033[93m',
        'blue': '\033[94m',
        'purple': '\033[95m',
        'cyan': '\033[96m',
        'white': '\033[97m',
        'end': '\033[0m'
    }
    print(f"{colors.get(color, '')}{text}{colors['end']}")

def test_server_connection():
    """Проверяем подключение к серверу"""
    print_colored("\n🔍 Проверка подключения к серверу...", 'cyan')
    
    try:
        response = requests.get(f"{BASE_URL}/", timeout=TIMEOUT)
        if response.status_code == 200:
            print_colored(f"✅ Сервер доступен! Ответ: {response.json()}", 'green')
            return True
        else:
            print_colored(f"❌ Сервер вернул код {response.status_code}", 'red')
            return False
    except requests.exceptions.ConnectionError:
        print_colored(f"❌ Не удалось подключиться к серверу {BASE_URL}", 'red')
        print_colored("   Убедитесь, что сервер запущен командой:", 'yellow')
        print_colored("   uvicorn server.rest_api:app --reload --port 8001", 'yellow')
        return False
    except Exception as e:
        print_colored(f"❌ Ошибка: {e}", 'red')
        return False

def register_user(user_data):
    """Регистрирует нового пользователя"""
    username = user_data['username']
    print_colored(f"\n📝 Регистрация пользователя: {username}", 'cyan')
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json=user_data,
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            print_colored(f"✅ Пользователь {username} успешно создан!", 'green')
            print_colored(f"   ID: {data['user_id']}", 'white')
            print_colored(f"   Token: {data['access_token'][:50]}...", 'white')
            return data
        elif response.status_code == 400:
            error_data = response.json()
            if "already exists" in str(error_data):
                print_colored(f"⚠️  Пользователь {username} уже существует", 'yellow')
                # Пробуем залогиниться
                return login_user(user_data['username'], user_data['password'])
            else:
                print_colored(f"❌ Ошибка при создании {username}: {error_data}", 'red')
                return None
        else:
            print_colored(f"❌ Неизвестная ошибка при создании {username}: {response.status_code}", 'red')
            print_colored(f"   Ответ: {response.text}", 'red')
            return None
    except requests.exceptions.Timeout:
        print_colored(f"❌ Таймаут при создании {username}", 'red')
        return None
    except Exception as e:
        print_colored(f"❌ Ошибка при создании {username}: {e}", 'red')
        return None

def login_user(username, password):
    """Вход в систему"""
    print_colored(f"\n🔐 Попытка входа: {username}", 'cyan')
    
    login_data = {
        "username": username,
        "password": password
    }
    
    try:
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"},
            timeout=TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            print_colored(f"✅ Вход выполнен успешно для {username}!", 'green')
            print_colored(f"   Token: {data['access_token'][:50]}...", 'white')
            return data
        else:
            print_colored(f"❌ Ошибка входа для {username}: {response.json()}", 'red')
            return None
    except Exception as e:
        print_colored(f"❌ Ошибка при входе {username}: {e}", 'red')
        return None

def get_user_profile(token):
    """Получает профиль пользователя"""
    try:
        response = requests.get(
            f"{BASE_URL}/api/users/me",
            params={"token": token},
            timeout=TIMEOUT
        )
        
        if response.status_code == 200:
            data = response.json()
            print_colored(f"✅ Профиль получен для {data.get('username', 'unknown')}", 'green')
            return data
        else:
            print_colored(f"❌ Ошибка получения профиля: {response.json()}", 'red')
            return None
    except Exception as e:
        print_colored(f"❌ Ошибка при получении профиля: {e}", 'red')
        return None

def main():
    print("=" * 60)
    print_colored("🚀 СОЗДАНИЕ ТЕСТОВЫХ ПОЛЬЗОВАТЕЛЕЙ", 'purple')
    print("=" * 60)
    
    # Проверяем подключение к серверу
    if not test_server_connection():
        print_colored("\n❌ Не удалось подключиться к серверу. Запустите сервер и попробуйте снова.", 'red')
        sys.exit(1)
    
    # Тестовые пользователи
    test_users = [
        {
            "username": "alice",
            "password": "password123",
            "first_name": "Алиса",
            "last_name": "Смирнова",
            "email": "alice@example.com"
        },
        {
            "username": "bob",
            "password": "password123",
            "first_name": "Боб",
            "last_name": "Джонсон",
            "email": "bob@example.com"
        },
        {
            "username": "charlie",
            "password": "password123",
            "first_name": "Чарли",
            "last_name": "Браун",
            "email": "charlie@example.com"
        },
        {
            "username": "diana",
            "password": "password123",
            "first_name": "Диана",
            "last_name": "Принц",
            "email": "diana@example.com"
        }
    ]
    
    created_users = []
    
    # Создаем пользователей
    for user_data in test_users:
        result = register_user(user_data)
        if result:
            created_users.append({
                "username": user_data["username"],
                "user_id": result["user_id"],
                "token": result["access_token"]
            })
        time.sleep(0.5)  # Небольшая пауза между запросами
    
    print("\n" + "=" * 60)
    print_colored("📊 РЕЗУЛЬТАТЫ", 'purple')
    print("=" * 60)
    
    if created_users:
        print_colored(f"✅ Создано/получено {len(created_users)} пользователей:", 'green')
        for user in created_users:
            print_colored(f"   👤 {user['username']} (ID: {user['user_id'][:8]}...)", 'white')
        
        # Тестируем вход для первого пользователя
        if created_users:
            print("\n" + "=" * 60)
            print_colored("🔐 ТЕСТИРОВАНИЕ ВХОДА", 'purple')
            print("=" * 60)
            
            test_user = test_users[0]
            login_result = login_user(test_user["username"], test_user["password"])
            
            if login_result:
                # Получаем профиль
                profile = get_user_profile(login_result["access_token"])
                if profile:
                    print_colored("\n✅ Все тесты пройдены успешно!", 'green')
                    print_colored(f"   Пользователь {profile['username']} готов к использованию", 'green')
    else:
        print_colored("❌ Не удалось создать ни одного пользователя", 'red')
    
    print("\n" + "=" * 60)
    print_colored("🎉 ДАЛЬНЕЙШИЕ ДЕЙСТВИЯ:", 'purple')
    print("=" * 60)
    print_colored("1. Откройте в браузере: http://127.0.0.1:8001/docs", 'cyan')
    print_colored("2. Используйте токены для авторизации в Swagger UI", 'cyan')
    print_colored("3. Запустите WebSocket сервер: python server/websocket_server.py", 'cyan')
    print_colored("4. Откройте веб-клиент: cd client/web && python -m http.server 8080", 'cyan')
    print_colored("5. Перейдите по адресу: http://localhost:8080/test.html", 'cyan')

if __name__ == "__main__":
    main()
