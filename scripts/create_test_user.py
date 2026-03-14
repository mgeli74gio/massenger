#!/usr/bin/env python3
import requests
import json
import time

base_url = "http://127.0.0.1:8001"

def test_server_connection():
    """Проверяем подключение к серверу"""
    try:
        response = requests.get(f"{base_url}/")
        print(f"✅ Server connection OK: {response.json()}")
        return True
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on port 8001")
        return False

def create_user(username, password, first_name, last_name, email):
    """Создает нового пользователя"""
    print(f"\n📝 Creating user: {username}")
    
    user_data = {
        "username": username,
        "password": password,
        "first_name": first_name,
        "last_name": last_name,
        "email": email
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/auth/register",
            json=user_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ User {username} created successfully!")
            print(f"   User ID: {data['user_id']}")
            print(f"   Token: {data['access_token'][:20]}...")
            return data
        elif response.status_code == 400:
            print(f"⚠️  User {username} might already exist: {response.json()}")
            return None
        else:
            print(f"❌ Failed to create {username}: {response.status_code}")
            print(f"   Response: {response.json()}")
            return None
    except Exception as e:
        print(f"❌ Error creating user {username}: {e}")
        return None

def login_user(username, password):
    """Пробует залогиниться"""
    print(f"\n🔐 Logging in as: {username}")
    
    login_data = {
        "username": username,
        "password": password
    }
    
    try:
        response = requests.post(
            f"{base_url}/api/auth/login",
            json=login_data,
            headers={"Content-Type": "application/json"}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Login successful for {username}!")
            return data
        else:
            print(f"❌ Login failed for {username}: {response.json()}")
            return None
    except Exception as e:
        print(f"❌ Error logging in {username}: {e}")
        return None

def get_user_profile(token):
    """Получает профиль пользователя"""
    try:
        response = requests.get(
            f"{base_url}/api/users/me",
            params={"token": token}
        )
        
        if response.status_code == 200:
            data = response.json()
            print(f"✅ Got profile for {data['username']}")
            return data
        else:
            print(f"❌ Failed to get profile: {response.json()}")
            return None
    except Exception as e:
        print(f"❌ Error getting profile: {e}")
        return None

def main():
    print("=" * 50)
    print("🚀 TEST USER CREATION SCRIPT")
    print("=" * 50)
    
    # Проверяем подключение к серверу
    if not test_server_connection():
        return
    
    # Создаем тестовых пользователей
    users = [
        {
            "username": "alice_smith",
            "password": "password123",
            "first_name": "Alice",
            "last_name": "Smith",
            "email": "alice@example.com"
        },
        {
            "username": "bob_johnson",
            "password": "password123",
            "first_name": "Bob",
            "last_name": "Johnson",
            "email": "bob@example.com"
        },
        {
            "username": "charlie_brown",
            "password": "password123",
            "first_name": "Charlie",
            "last_name": "Brown",
            "email": "charlie@example.com"
        }
    ]
    
    created_users = []
    
    for user_data in users:
        result = create_user(**user_data)
        if result:
            created_users.append({
                "username": user_data["username"],
                "user_id": result["user_id"],
                "token": result["access_token"]
            })
        time.sleep(1)  # Небольшая пауза между запросами
    
    print("\n" + "=" * 50)
    print("📊 SUMMARY")
    print("=" * 50)
    
    if created_users:
        print(f"✅ Created {len(created_users)} users:")
        for user in created_users:
            print(f"   - {user['username']} (ID: {user['user_id']})")
        
        # Пробуем залогиниться под первым пользователем
        print("\n" + "=" * 50)
        print("🔐 TESTING LOGIN")
        print("=" * 50)
        
        test_user = users[0]
        login_result = login_user(test_user["username"], test_user["password"])
        
        if login_result:
            # Получаем профиль
            profile = get_user_profile(login_result["access_token"])
            if profile:
                print(f"\n✅ All tests passed!")
                print(f"   User {profile['username']} is ready to use!")
    else:
        print("❌ No users were created")
    
    print("\n" + "=" * 50)
    print("🎉 Next steps:")
    print("=" * 50)
    print("1. Open http://127.0.0.1:8001/docs in your browser")
    print("2. Try the /api/users/me endpoint with one of the tokens above")
    print("3. Start building the frontend to connect to this API")
    print("4. Test WebSocket connection on ws://127.0.0.1:8765")

if __name__ == "__main__":
    main()