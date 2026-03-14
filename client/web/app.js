class MessengerClient {
    constructor() {
        this.apiUrl = 'http://127.0.0.1:8001/api';
        this.wsUrl = 'ws://localhost:8765';
        this.token = localStorage.getItem('token');
        this.userId = localStorage.getItem('userId');
        this.ws = null;
        this.currentChat = null;
        this.chats = [];
        this.messages = new Map();
        this.contacts = [];
        this.mediaRecorder = null;
        this.localStream = null;
        this.peerConnection = null;
        this.currentCall = null;
        
        this.init();
    }
    
    async init() {
        this.initEventListeners();
        
        if (this.token) {
            await this.loadUserData();
            this.connectWebSocket();
            this.showMainScreen();
        } else {
            this.showLoginScreen();
        }
    }
    
    initEventListeners() {
        // Login/Register tabs
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => {
                document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
                e.target.classList.add('active');
                
                const tab = e.target.dataset.tab;
                document.querySelectorAll('.auth-form').forEach(f => f.classList.remove('active'));
                document.getElementById(`${tab}-form`).classList.add('active');
            });
        });
        
        // Login form
        document.getElementById('login-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            await this.login();
        });
        
        // Register form
        document.getElementById('register-form').addEventListener('submit', async (e) => {
            e.preventDefault();
            await this.register();
        });
        
        // Logout
        document.getElementById('logout-btn').addEventListener('click', () => this.logout());
        
        // Send message
        document.getElementById('send-btn').addEventListener('click', () => this.sendMessage());
        document.getElementById('message-input').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') this.sendMessage();
        });
        
        // Search
        document.getElementById('search-input').addEventListener('input', (e) => {
            this.search(e.target.value);
        });
        
        // File attach
        document.getElementById('attach-btn').addEventListener('click', () => {
            const input = document.createElement('input');
            input.type = 'file';
            input.onchange = (e) => this.uploadFile(e.target.files[0]);
            input.click();
        });
        
        // Call controls
        document.getElementById('mute-btn').addEventListener('click', () => this.toggleMute());
        document.getElementById('video-btn').addEventListener('click', () => this.toggleVideo());
        document.getElementById('end-call-btn').addEventListener('click', () => this.endCall());
    }
    
    async login() {
        const username = document.getElementById('login-username').value;
        const password = document.getElementById('login-password').value;
        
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
                
                await this.loadUserData();
                this.connectWebSocket();
                this.showMainScreen();
            } else {
                alert(data.detail || 'Login failed');
            }
        } catch (error) {
            console.error('Login error:', error);
            alert('Connection error');
        }
    }
    
    async register() {
        const userData = {
            username: document.getElementById('register-username').value,
            password: document.getElementById('register-password').value,
            email: document.getElementById('register-email').value || undefined,
            phone_number: document.getElementById('register-phone').value || undefined,
            first_name: document.getElementById('register-firstname').value || undefined,
            last_name: document.getElementById('register-lastname').value || undefined
        };
        
        try {
            const response = await fetch(`${this.apiUrl}/auth/register`, {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(userData)
            });
            
            const data = await response.json();
            
            if (response.ok) {
                this.token = data.access_token;
                this.userId = data.user_id;
                localStorage.setItem('token', this.token);
                localStorage.setItem('userId', this.userId);
                
                await this.loadUserData();
                this.connectWebSocket();
                this.showMainScreen();
            } else {
                alert(data.detail || 'Registration failed');
            }
        } catch (error) {
            console.error('Register error:', error);
            alert('Connection error');
        }
    }
    
    async loadUserData() {
    try {
        console.log('Loading user data with token:', this.token);
        
        // Используем заголовок Authorization вместо query parameter
        const response = await fetch(`${this.apiUrl}/users/me`, {
            headers: {
                'Authorization': `Bearer ${this.token}`
            }
        });
        
        console.log('Profile response status:', response.status);
        
        if (response.status === 401) {
            console.error('Token expired or invalid');
            this.logout();
            return;
        }
        
        const user = await response.json();
        console.log('Profile data:', user);
        
        if (response.ok) {
            // Обновляем имя пользователя в интерфейсе
            const userNameElement = document.getElementById('user-name');
            if (userNameElement) {
                userNameElement.textContent = 
                    `${user.first_name || ''} ${user.last_name || ''}`.trim() || user.username;
            }
            
            // Обновляем аватар если есть
            const avatarElement = document.getElementById('user-avatar');
            if (avatarElement && user.avatar_url) {
                avatarElement.src = user.avatar_url;
            }
        } else {
            console.error('Failed to load profile:', user);
        }
    } catch (error) {
        console.error('Error loading user:', error);
    }
    }
    
    async loadChats() {
        try {
            const response = await fetch(`${this.apiUrl}/chats`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            
            this.chats = await response.json();
            this.renderChats();
        } catch (error) {
            console.error('Error loading chats:', error);
        }
    }
    
    async loadContacts() {
        try {
            const response = await fetch(`${this.apiUrl}/contacts`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            
            this.contacts = await response.json();
        } catch (error) {
            console.error('Error loading contacts:', error);
        }
    }
    
    async loadMessages(chatId) {
        try {
            const response = await fetch(`${this.apiUrl}/chats/${chatId}/messages?limit=50`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            
            const messages = await response.json();
            this.messages.set(chatId, messages);
            this.renderMessages(chatId);
        } catch (error) {
            console.error('Error loading messages:', error);
        }
    }
    
    connectWebSocket() {
        this.ws = new WebSocket(this.wsUrl);
        
        this.ws.onopen = () => {
            console.log('WebSocket connected');
            this.ws.send(JSON.stringify({
                type: 'auth',
                token: this.token
            }));
        };
        
        this.ws.onmessage = (event) => {
            const data = JSON.parse(event.data);
            this.handleWebSocketMessage(data);
        };
        
        this.ws.onclose = () => {
            console.log('WebSocket disconnected');
            setTimeout(() => this.connectWebSocket(), 5000);
        };
    }
    
    handleWebSocketMessage(data) {
        switch (data.type) {
            case 'new_message':
                this.handleNewMessage(data);
                break;
            case 'message_sent':
                console.log('Message sent:', data);
                break;
            case 'user_status':
                this.updateUserStatus(data.user_id, data.is_online);
                break;
            case 'incoming_call':
                this.handleIncomingCall(data);
                break;
            case 'call_accepted':
                this.handleCallAccepted(data);
                break;
            case 'ice_candidate':
                this.handleIceCandidate(data);
                break;
        }
    }
    
    handleNewMessage(message) {
        if (!this.messages.has(message.chat_id)) {
            this.messages.set(message.chat_id, []);
        }
        
        const messages = this.messages.get(message.chat_id);
        messages.unshift(message);
        
        if (this.currentChat === message.chat_id) {
            this.renderMessages(message.chat_id);
        }
        
        // Update last message in chat list
        this.updateChatLastMessage(message.chat_id, message);
        
        // Show notification
        this.showNotification(message);
    }
    
    showNotification(message) {
        if (Notification.permission === 'granted') {
            new Notification(message.sender_name, {
                body: message.content,
                icon: '/icon.png'
            });
        } else if (Notification.permission !== 'denied') {
            Notification.requestPermission();
        }
    }
    
    async sendMessage() {
        const input = document.getElementById('message-input');
        const content = input.value.trim();
        
        if (!content || !this.currentChat) return;
        
        input.value = '';
        
        try {
            const response = await fetch(`${this.apiUrl}/chats/${this.currentChat}/messages`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.token}`
                },
                body: JSON.stringify({
                    chat_id: this.currentChat,
                    content: content,
                    content_type: 'text'
                })
            });
            
            if (!response.ok) {
                throw new Error('Failed to send message');
            }
        } catch (error) {
            console.error('Error sending message:', error);
            alert('Failed to send message');
        }
    }
    
    async uploadFile(file) {
        const formData = new FormData();
        formData.append('file', file);
        
        try {
            const response = await fetch(`${this.apiUrl}/files/upload`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.token}` },
                body: formData
            });
            
            const data = await response.json();
            
            // Send file message
            await fetch(`${this.apiUrl}/chats/${this.currentChat}/messages`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.token}`
                },
                body: JSON.stringify({
                    chat_id: this.currentChat,
                    content: data.file_url,
                    content_type: file.type.startsWith('image/') ? 'image' : 'file'
                })
            });
        } catch (error) {
            console.error('Error uploading file:', error);
            alert('Failed to upload file');
        }
    }
    
    renderChats() {
        const chatsList = document.getElementById('chats-list');
        chatsList.innerHTML = '';
        
        this.chats.forEach(chat => {
            const chatElement = document.createElement('div');
            chatElement.className = 'chat-item';
            if (chat.id === this.currentChat) {
                chatElement.classList.add('active');
            }
            
            chatElement.innerHTML = `
                <img src="${chat.avatar_url || 'default-avatar.png'}" alt="Avatar">
                <div class="chat-info">
                    <div class="chat-name">${chat.name}</div>
                    <div class="last-message">${chat.last_message?.content || ''}</div>
                </div>
                ${chat.unread_count ? `<span class="unread-count">${chat.unread_count}</span>` : ''}
            `;
            
            chatElement.addEventListener('click', () => this.selectChat(chat.id));
            chatsList.appendChild(chatElement);
        });
    }
    
    selectChat(chatId) {
        this.currentChat = chatId;
        
        // Update active state
        document.querySelectorAll('.chat-item').forEach(el => el.classList.remove('active'));
        event.currentTarget.classList.add('active');
        
        // Load and render messages
        this.loadMessages(chatId);
        
        // Update chat header
        const chat = this.chats.find(c => c.id === chatId);
        document.getElementById('chat-header').innerHTML = `
            <img src="${chat.avatar_url || 'default-avatar.png'}" alt="Avatar">
            <div class="chat-info">
                <div class="chat-name">${chat.name}</div>
                <div class="chat-status">${chat.is_online ? 'online' : 'offline'}</div>
            </div>
        `;
    }
    
    renderMessages(chatId) {
        const messages = this.messages.get(chatId) || [];
        const container = document.getElementById('messages-container');
        
        container.innerHTML = '';
        
        messages.reverse().forEach(msg => {
            const isOwn = msg.sender_id === this.userId;
            const messageElement = document.createElement('div');
            messageElement.className = `message ${isOwn ? 'own' : 'other'}`;
            
            let content = msg.content;
            if (msg.content_type === 'image') {
                content = `<img src="${msg.content}" alt="Image" class="message-image">`;
            } else if (msg.content_type === 'file') {
                content = `<a href="${msg.content}" target="_blank">📎 Download file</a>`;
            }
            
            messageElement.innerHTML = `
                <div class="message-content">${content}</div>
                <div class="message-time">${new Date(msg.created_at).toLocaleTimeString()}</div>
            `;
            
            container.appendChild(messageElement);
        });
        
        // Scroll to bottom
        container.scrollTop = container.scrollHeight;
    }
    
    updateUserStatus(userId, isOnline) {
        // Update in chats list
        const chat = this.chats.find(c => c.id === userId);
        if (chat) {
            chat.is_online = isOnline;
            this.renderChats();
        }
    }
    
    updateChatLastMessage(chatId, message) {
        const chat = this.chats.find(c => c.id === chatId);
        if (chat) {
            chat.last_message = {
                content: message.content,
                created_at: message.created_at
            };
            this.renderChats();
        }
    }
    
    async search(query) {
        if (!query) {
            this.renderChats();
            return;
        }
        
        try {
            const response = await fetch(`${this.apiUrl}/users/search/${query}`, {
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            
            const users = await response.json();
            
            // Show search results
            const chatsList = document.getElementById('chats-list');
            chatsList.innerHTML = '';
            
            users.forEach(user => {
                const userElement = document.createElement('div');
                userElement.className = 'chat-item';
                userElement.innerHTML = `
                    <img src="${user.avatar_url || 'default-avatar.png'}" alt="Avatar">
                    <div class="chat-info">
                        <div class="chat-name">${user.first_name || user.username}</div>
                        <div class="last-message">Click to start chat</div>
                    </div>
                `;
                
                userElement.addEventListener('click', () => this.startPrivateChat(user.id));
                chatsList.appendChild(userElement);
            });
        } catch (error) {
            console.error('Error searching:', error);
        }
    }
    
    async startPrivateChat(userId) {
        try {
            const response = await fetch(`${this.apiUrl}/chats`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.token}`
                },
                body: JSON.stringify({
                    type: 'private',
                    member_ids: [userId]
                })
            });
            
            const chat = await response.json();
            
            await this.loadChats();
            this.selectChat(chat.id);
        } catch (error) {
            console.error('Error creating chat:', error);
        }
    }
    
    // WebRTC Calls
    async startCall(calleeId, callType = 'video') {
        try {
            // Get local media stream
            this.localStream = await navigator.mediaDevices.getUserMedia({
                video: callType === 'video',
                audio: true
            });
            
            document.getElementById('local-video').srcObject = this.localStream;
            
            // Create peer connection
            this.peerConnection = new RTCPeerConnection({
                iceServers: [
                    { urls: 'stun:stun.l.google.com:19302' },
                    { urls: 'turn:localhost:3478', username: 'user', credential: 'pass' }
                ]
            });
            
            // Add local stream
            this.localStream.getTracks().forEach(track => {
                this.peerConnection.addTrack(track, this.localStream);
            });
            
            // Handle remote stream
            this.peerConnection.ontrack = (event) => {
                document.getElementById('remote-video').srcObject = event.streams[0];
            };
            
            // Handle ICE candidates
            this.peerConnection.onicecandidate = (event) => {
                if (event.candidate) {
                    this.ws.send(JSON.stringify({
                        type: 'ice_candidate',
                        candidate: event.candidate,
                        call_id: this.currentCall.id
                    }));
                }
            };
            
            // Start call on server
            const response = await fetch(`${this.apiUrl}/calls/start`, {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'Authorization': `Bearer ${this.token}`
                },
                body: JSON.stringify({
                    callee_id: calleeId,
                    call_type: callType
                })
            });
            
            this.currentCall = await response.json();
            
            // Create and send offer
            const offer = await this.peerConnection.createOffer();
            await this.peerConnection.setLocalDescription(offer);
            
            this.ws.send(JSON.stringify({
                type: 'call_offer',
                call_id: this.currentCall.id,
                offer: offer
            }));
            
            // Show call modal
            document.getElementById('call-modal').classList.add('active');
            
        } catch (error) {
            console.error('Error starting call:', error);
        }
    }
    
    async handleIncomingCall(data) {
        if (confirm(`${data.caller_name} is calling. Answer?`)) {
            await this.answerCall(data.call_id);
        } else {
            this.ws.send(JSON.stringify({
                type: 'call_reject',
                call_id: data.call_id
            }));
        }
    }
    
    async answerCall(callId) {
        try {
            this.localStream = await navigator.mediaDevices.getUserMedia({
                video: true,
                audio: true
            });
            
            document.getElementById('local-video').srcObject = this.localStream;
            
            this.peerConnection = new RTCPeerConnection({
                iceServers: [
                    { urls: 'stun:stun.l.google.com:19302' },
                    { urls: 'turn:localhost:3478', username: 'user', credential: 'pass' }
                ]
            });
            
            this.localStream.getTracks().forEach(track => {
                this.peerConnection.addTrack(track, this.localStream);
            });
            
            this.peerConnection.ontrack = (event) => {
                document.getElementById('remote-video').srcObject = event.streams[0];
            };
            
            this.peerConnection.onicecandidate = (event) => {
                if (event.candidate) {
                    this.ws.send(JSON.stringify({
                        type: 'ice_candidate',
                        candidate: event.candidate,
                        call_id: callId
                    }));
                }
            };
            
            // Send answer
            this.ws.send(JSON.stringify({
                type: 'call_answer',
                call_id: callId,
                answer: await this.peerConnection.createAnswer()
            }));
            
            document.getElementById('call-modal').classList.add('active');
            
        } catch (error) {
            console.error('Error answering call:', error);
        }
    }
    
    async handleCallAccepted(data) {
        await this.peerConnection.setRemoteDescription(data.answer);
    }
    
    async handleIceCandidate(data) {
        if (this.peerConnection) {
            await this.peerConnection.addIceCandidate(data.candidate);
        }
    }
    
    toggleMute() {
        const audioTrack = this.localStream.getAudioTracks()[0];
        if (audioTrack) {
            audioTrack.enabled = !audioTrack.enabled;
            document.getElementById('mute-btn').style.opacity = audioTrack.enabled ? '1' : '0.5';
        }
    }
    
    toggleVideo() {
        const videoTrack = this.localStream.getVideoTracks()[0];
        if (videoTrack) {
            videoTrack.enabled = !videoTrack.enabled;
            document.getElementById('video-btn').style.opacity = videoTrack.enabled ? '1' : '0.5';
        }
    }
    
    async endCall() {
        if (this.peerConnection) {
            this.peerConnection.close();
            this.peerConnection = null;
        }
        
        if (this.localStream) {
            this.localStream.getTracks().forEach(track => track.stop());
            this.localStream = null;
        }
        
        if (this.currentCall) {
            await fetch(`${this.apiUrl}/calls/${this.currentCall.id}/end`, {
                method: 'POST',
                headers: { 'Authorization': `Bearer ${this.token}` }
            });
            this.currentCall = null;
        }
        
        document.getElementById('call-modal').classList.remove('active');
    }
    
    logout() {
        localStorage.removeItem('token');
        localStorage.removeItem('userId');
        this.token = null;
        this.userId = null;
        
        if (this.ws) {
            this.ws.close();
        }
        
        this.showLoginScreen();
    }
    
    showLoginScreen() {
        document.getElementById('login-screen').classList.add('active');
        document.getElementById('main-screen').classList.remove('active');
    }
    
    showMainScreen() {
        document.getElementById('login-screen').classList.remove('active');
        document.getElementById('main-screen').classList.add('active');
    }
}

// Initialize app
new MessengerClient();