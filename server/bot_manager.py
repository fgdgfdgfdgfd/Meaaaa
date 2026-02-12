import json
import asyncio
from datetime import datetime

class BotManager:
    def __init__(self, server):
        self.server = server
        self.active_bots = {}
    
    async def create_bot(self, websocket, data):
        """Создание нового бота"""
        bot_name = 'bot_' + data['bot_name']
        owner = data['username']
        code = data.get('code', '')
        
        if not code:
            code = """def on_message(user, message):
    if message.startswith('/start'):
        return f'Привет, {user}! Я бот.'
    
    elif message.startswith('/help'):
        return 'Команды:\\n/start - начать\\n/help - помощь'
    
    else:
        return f'Вы сказали: {message}'
"""
        
        if self.server.db.create_bot(bot_name, owner, code):
            await websocket.send(json.dumps({
                'type': 'bot_created',
                'bot_name': bot_name,
                'code': code
            }))
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Бот уже существует'
            }))
    
    async def list_bots(self, websocket, data):
        """Список ботов пользователя"""
        username = data['username']
        bots = self.server.db.get_user_bots(username)
        
        await websocket.send(json.dumps({
            'type': 'bot_list',
            'bots': bots
        }))
    
    async def handle_bot_message(self, user, bot_name, message):
        """Обработка сообщения боту"""
        bot = self.server.db.get_bot(bot_name)
        
        if not bot:
            return
        
        try:
            local_vars = {
                'user': user,
                'message': message,
                'bot_name': bot_name
            }
            
            exec(bot['code'], {}, local_vars)
            
            if 'on_message' in local_vars:
                response = local_vars['on_message'](user, message)
                
                if user in self.server.clients:
                    await self.server.clients[user].send(json.dumps({
                        'type': 'new_message',
                        'from': bot_name,
                        'message': response,
                        'message_type': 'text',
                        'timestamp': datetime.now().isoformat()
                    }))
        
        except Exception as e:
            if user in self.server.clients:
                await self.server.clients[user].send(json.dumps({
                    'type': 'error',
                    'message': f'Ошибка бота: {str(e)}'
                }))