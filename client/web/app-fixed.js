class MessengerClient {
    constructor() {
        this.apiUrl = 'http://127.0.0.1:8001/api';
        this.token = localStorage.getItem('token');
        this.userId = localStorage.getItem('userId');
        this.currentChat = null;
        
        this.init();
    }
    
    async init() {
        // Добавляем обработчики событий
        document.getElementById('login-form')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.login();
        });
        
        document.getElementById('register-form')?.addEventListener('submit', (e) => {
            e.preventDefault();
            this.register();
        });
        
        // Показываем нужный экран
        if (this.token) {
            document.getElementById('login-screen').style.display = 'none';
            document.getElementById('main-screen').style.display = 'block';
            await this.loadUserData();
        } else {
            document.getElementById('login-screen').style.display = 'block';
            document.getElementById('main-screen').style.display = 'none';
        }
    }
    
    async login() {
        const username = document.getElementById('login-username')?.value;
        const password = document.getElementById('login-password')?.value;
        
        if (!username || !password) {
            alert('Введите логин и пароль');
            return;
        }
        
        try {
            const response = await fetch(`${this.apiUrl}/auth/login`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ username, password })
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.token = data.access_token;
                this.userId = data.user_id;
                localStorage.setItem('token', this.token);
                localStorage.setItem('userId', this.userId);
                
                document.getElementById('login-screen').style.display = 'none';
                document.getElementById('main-screen').style.display = 'block';
                
                await this.loadUserData();
                alert('Вход выполнен успешно!');
            } else {
                alert('Ошибка: ' + (data.detail || JSON.stringify(data)));
            }
        } catch (error) {
            console.error('Login error:', error);
            alert('Ошибка подключения: ' + error.message);
        }
    }
    
    async register() {
        const userData = {
            username: document.getElementById('register-username')?.value,
            password: document.getElementById('register-password')?.value,
            first_name: document.getElementById('register-firstname')?.value,
            last_name: document.getElementById('register-lastname')?.value,
            email: document.getElementById('register-email')?.value
        };
        
        if (!userData.username || !userData.password) {
            alert('Заполните обязательные поля');
            return;
        }
        
        try {
            const response = await fetch(`${this.apiUrl}/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(userData)
            });
            
            const data = await response.json();
            
            if (response.ok) {
                alert('Регистрация успешна! Теперь войдите в систему.');
                this.showLoginTab();
            } else {
                alert('Ошибка: ' + (data.detail || JSON.stringify(data)));
            }
        } catch (error) {
            console.error('Register error:', error);
            alert('Ошибка подключения: ' + error.message);
        }
    }
    
    async loadUserData() {
        try {
            const response = await fetch(`${this.apiUrl}/users/me?token=${this.token}`);
            const user = await response.json();
            
            if (response.ok) {
                document.getElementById('user-name').textContent = 
                    `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username;
            }
        } catch (error) {
            console.error('Error loading user:', error);
        }
    }
    
    showLoginTab() {
        document.querySelector('[data-tab="login"]')?.click();
    }
    
    logout() {
        localStorage.removeItem('token');
        localStorage.removeItem('userId');
        this.token = null;
        this.userId = null;
        
        document.getElementById('login-screen').style.display = 'block';
        document.getElementById('main-screen').style.display = 'none';
    }
}

// Создаем глобальный экземпляр
const client = new MessengerClient();

// Добавляем функцию logout в глобальную область
window.logout = () => client.logout();
