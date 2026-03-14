import asyncio
import json
import uuid
from typing import Dict, Set
from datetime import datetime, timedelta
import aiortc
from aiortc import RTCPeerConnection, RTCSessionDescription
from aiortc.contrib.media import MediaPlayer, MediaRelay

class SignalingServer:
    def __init__(self):
        self.pcs: Dict[str, RTCPeerConnection] = {}
        self.rooms: Dict[str, Set[str]] = {}
        self.sessions: Dict[str, dict] = {}
        self.relay = MediaRelay()
    
    async def handle_offer(self, room_id: str, user_id: str, offer: dict) -> dict:
        """Обрабатывает WebRTC offer"""
        # Создаем peer connection
        pc = RTCPeerConnection()
        self.pcs[user_id] = pc
        
        # Сохраняем в комнату
        if room_id not in self.rooms:
            self.rooms[room_id] = set()
        self.rooms[room_id].add(user_id)
        
        # Обработка ICE кандидатов
        @pc.on("icecandidate")
        async def on_icecandidate(candidate):
            if candidate:
                await self.broadcast_to_room(room_id, {
                    'type': 'ice_candidate',
                    'user_id': user_id,
                    'candidate': {
                        'candidate': candidate.candidate,
                        'sdpMid': candidate.sdpMid,
                        'sdpMLineIndex': candidate.sdpMLineIndex
                    }
                }, exclude=user_id)
        
        # Обработка соединения
        @pc.on("connectionstatechange")
        async def on_connectionstatechange():
            if pc.connectionState == "failed" or pc.connectionState == "closed":
                await self.cleanup_connection(user_id, room_id)
        
        # Устанавливаем удаленное описание
        await pc.setRemoteDescription(RTCSessionDescription(
            sdp=offer['sdp'],
            type=offer['type']
        ))
        
        # Создаем ответ
        answer = await pc.createAnswer()
        await pc.setLocalDescription(answer)
        
        return {
            'sdp': pc.localDescription.sdp,
            'type': pc.localDescription.type
        }
    
    async def handle_answer(self, user_id: str, answer: dict):
        """Обрабатывает WebRTC answer"""
        if user_id in self.pcs:
            pc = self.pcs[user_id]
            await pc.setRemoteDescription(RTCSessionDescription(
                sdp=answer['sdp'],
                type=answer['type']
            ))
    
    async def handle_ice_candidate(self, user_id: str, candidate: dict):
        """Обрабатывает ICE candidate"""
        if user_id in self.pcs:
            pc = self.pcs[user_id]
            await pc.addIceCandidate(aiortc.RTCIceCandidate(
                candidate=candidate['candidate'],
                sdpMid=candidate['sdpMid'],
                sdpMLineIndex=candidate['sdpMLineIndex']
            ))
    
    async def start_call(self, caller_id: str, callee_id: str, call_type: str) -> dict:
        """Начинает звонок"""
        call_id = str(uuid.uuid4())
        
        self.sessions[call_id] = {
            'id': call_id,
            'caller_id': caller_id,
            'callee_id': callee_id,
            'type': call_type,
            'status': 'ringing',
            'started_at': datetime.utcnow().isoformat(),
            'participants': {caller_id, callee_id}
        }
        
        return self.sessions[call_id]
    
    async def end_call(self, call_id: str) -> dict:
        """Завершает звонок"""
        if call_id in self.sessions:
            call = self.sessions[call_id]
            call['status'] = 'ended'
            call['ended_at'] = datetime.utcnow().isoformat()
            
            # Вычисляем длительность
            start = datetime.fromisoformat(call['started_at'])
            duration = (datetime.utcnow() - start).seconds
            call['duration'] = duration
            
            # Очищаем peer connections
            for user_id in call['participants']:
                if user_id in self.pcs:
                    await self.pcs[user_id].close()
                    del self.pcs[user_id]
            
            return call
        
        return None
    
    async def broadcast_to_room(self, room_id: str, message: dict, exclude: str = None):
        """Отправляет сообщение всем в комнате"""
        if room_id in self.rooms:
            for user_id in self.rooms[room_id]:
                if user_id != exclude:
                    # Здесь должна быть отправка через WebSocket
                    pass
    
    async def cleanup_connection(self, user_id: str, room_id: str):
        """Очищает соединение"""
        if user_id in self.pcs:
            del self.pcs[user_id]
        
        if room_id in self.rooms and user_id in self.rooms[room_id]:
            self.rooms[room_id].remove(user_id)
            if not self.rooms[room_id]:
                del self.rooms[room_id]
    
    def get_active_calls(self, user_id: str) -> list:
        """Возвращает активные звонки пользователя"""
        active_calls = []
        for call_id, call in self.sessions.items():
            if user_id in call['participants'] and call['status'] == 'ongoing':
                active_calls.append(call)
        return active_calls

class TURNServer:
    def __init__(self, realm='messenger', listening_port=3478):
        self.realm = realm
        self.port = listening_port
        self.users = {}  # username -> password
        
    def add_user(self, username: str, password: str):
        """Добавляет пользователя TURN"""
        self.users[username] = password
    
    def get_turn_config(self, username: str) -> dict:
        """Возвращает конфигурацию TURN для клиента"""
        if username not in self.users:
            return None
        
        return {
            'urls': [
                f'turn:localhost:{self.port}',
                f'turns:localhost:{self.port}?transport=tcp'
            ],
            'username': username,
            'credential': self.users[username],
            'credentialType': 'password'
        }
