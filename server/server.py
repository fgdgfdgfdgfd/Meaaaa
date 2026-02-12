import asyncio
import websockets
import json
import bcrypt
import base64
import os
from datetime import datetime
from database import Database
from bot_manager import BotManager
from call_manager import CallManager
from http.server import HTTPServer, SimpleHTTPRequestHandler
import threading

class MessengerServer:
    def __init__(self):
        self.clients = {}
        self.db = Database()
        self.bot_manager = BotManager(self)
        self.call_manager = CallManager(self)
        
        os.makedirs('uploads', exist_ok=True)
        os.makedirs('avatars', exist_ok=True)
        
        print("🚀 Сервер инициализирован")
        
    async def register(self, websocket, data):
        """Регистрация нового пользователя"""
        username = data['username']
        password = data['password']
        
        print(f"📝 Попытка регистрации: {username}")
        
        hashed = bcrypt.hashpw(password.encode(), bcrypt.gensalt())
        
        if self.db.create_user(username, hashed):
            await websocket.send(json.dumps({
                'type': 'register_success',
                'message': 'Регистрация успешна!'
            }))
            print(f"✅ {username} зарегистрирован")
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Пользователь уже существует'
            }))
            print(f"❌ {username} уже существует")
    
    async def login(self, websocket, data):
        """Вход пользователя"""
        username = data['username']
        password = data['password']
        
        print(f"🔐 Попытка входа: {username}")
        
        user = self.db.get_user(username)
        
        if user and bcrypt.checkpw(password.encode(), user['password']):
            self.clients[username] = websocket
            self.db.update_status(username, 'online')
            
            friends = self.db.get_friends(username)
            
            await websocket.send(json.dumps({
                'type': 'login_success',
                'username': username,
                'avatar': user['avatar'],
                'friends': friends
            }))
            
            print(f"✅ {username} вошел в систему. Друзья: {friends}")
            
            await self.broadcast_status(username, 'online')
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Неверный логин или пароль'
            }))
            print(f"❌ Неверный логин/пароль для {username}")
    
    async def send_message(self, data):
        """Отправка сообщения"""
        sender = data['from']
        receiver = data['to']
        message = data['message']
        message_type = data.get('message_type', 'text')
        file_path = data.get('file_path', None)
        
        print(f"💬 Сообщение от {sender} к {receiver}: {message[:30]}...")
        
        self.db.save_message(sender, receiver, message, message_type, file_path)
        
        if receiver in self.clients:
            await self.clients[receiver].send(json.dumps({
                'type': 'new_message',
                'from': sender,
                'message': message,
                'message_type': message_type,
                'file_path': file_path,
                'timestamp': datetime.now().isoformat()
            }))
            print(f"✅ Сообщение доставлено {receiver}")
        else:
            print(f"⚠️ {receiver} оффлайн, сообщение сохранено")
        
        if receiver.startswith('bot_'):
            await self.bot_manager.handle_bot_message(sender, receiver, message)
    
    async def upload_file(self, websocket, data):
        """Загрузка файла на сервер"""
        filename = data['filename']
        file_data = data['file_data']
        sender = data['from']
        
        print(f"📎 Загрузка файла от {sender}: {filename}")
        
        try:
            file_bytes = base64.b64decode(file_data)
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            safe_filename = f"{sender}_{timestamp}_{filename}"
            file_path = os.path.join('uploads', safe_filename)
            
            with open(file_path, 'wb') as f:
                f.write(file_bytes)
            
            file_size = len(file_bytes)
            print(f"✅ Файл сохранен: {file_path} ({file_size} байт)")
            
            await websocket.send(json.dumps({
                'type': 'file_uploaded',
                'file_path': file_path,
                'filename': filename
            }))
            
        except Exception as e:
            print(f"❌ Ошибка загрузки файла: {e}")
            await websocket.send(json.dumps({
                'type': 'error',
                'message': f'Ошибка загрузки файла: {str(e)}'
            }))
    
    async def upload_avatar(self, websocket, data):
        """Загрузка аватара пользователя"""
        username = data['username']
        avatar_data = data['avatar_data']
        
        print(f"🖼️ Загрузка аватара для {username}")
        
        try:
            avatar_bytes = base64.b64decode(avatar_data)
            avatar_path = os.path.join('avatars', f"{username}.png")
            
            with open(avatar_path, 'wb') as f:
                f.write(avatar_bytes)
            
            self.db.update_avatar(username, avatar_path)
            
            await websocket.send(json.dumps({
                'type': 'avatar_updated',
                'avatar_path': avatar_path
            }))
            
            print(f"✅ Аватар обновлен: {avatar_path}")
            
        except Exception as e:
            print(f"❌ Ошибка загрузки аватара: {e}")
            await websocket.send(json.dumps({
                'type': 'error',
                'message': f'Ошибка загрузки аватара: {str(e)}'
            }))
    
    async def get_file(self, websocket, data):
        """Получить файл с сервера"""
        file_path = data['file_path']
        
        print(f"📥 Запрос файла: {file_path}")
        
        if os.path.exists(file_path):
            try:
                with open(file_path, 'rb') as f:
                    file_data = base64.b64encode(f.read()).decode()
                
                await websocket.send(json.dumps({
                    'type': 'file_data',
                    'file_path': file_path,
                    'file_data': file_data
                }))
                
                print(f"✅ Файл отправлен: {file_path}")
                
            except Exception as e:
                print(f"❌ Ошибка чтения файла: {e}")
        else:
            print(f"❌ Файл не найден: {file_path}")
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Файл не найден'
            }))
    
    async def add_friend(self, websocket, data):
        """Добавление друга"""
        username = data['username']
        friend = data['friend']
        
        print(f"👥 {username} добавляет друга: {friend}")
        
        if not self.db.user_exists(friend):
            await websocket.send(json.dumps({
                'type': 'error',
                'message': f'Пользователь {friend} не найден'
            }))
            print(f"❌ Пользователь {friend} не существует")
            return
        
        if username == friend:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Нельзя добавить себя в друзья'
            }))
            print(f"❌ {username} пытается добавить себя")
            return
        
        if self.db.add_friend(username, friend):
            await websocket.send(json.dumps({
                'type': 'friend_added',
                'friend': friend,
                'message': f'{friend} добавлен в друзья'
            }))
            
            if friend in self.clients:
                await self.clients[friend].send(json.dumps({
                    'type': 'friend_added',
                    'friend': username,
                    'message': f'{username} добавил вас в друзья'
                }))
            
            print(f"✅ {username} и {friend} теперь друзья")
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': f'{friend} уже в списке друзей'
            }))
            print(f"❌ {username} и {friend} уже друзья")
    
    async def remove_friend(self, websocket, data):
        """Удаление друга"""
        username = data['username']
        friend = data['friend']
        
        print(f"👥 {username} удаляет друга: {friend}")
        
        if self.db.remove_friend(username, friend):
            await websocket.send(json.dumps({
                'type': 'friend_removed',
                'friend': friend,
                'message': f'{friend} удален из друзей'
            }))
            
            if friend in self.clients:
                await self.clients[friend].send(json.dumps({
                    'type': 'friend_removed',
                    'friend': username,
                    'message': f'{username} удалил вас из друзей'
                }))
            
            print(f"✅ {username} и {friend} больше не друзья")
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Ошибка удаления друга'
            }))
    
    async def search_users(self, websocket, data):
        """Поиск пользователей"""
        query = data['query']
        current_user = data['username']
        
        print(f"🔍 {current_user} ищет: {query}")
        
        all_users = self.db.get_all_users()
        friends = self.db.get_friends(current_user)
        
        # Фильтруем пользователей
        results = []
        for user in all_users:
            if user != current_user and query.lower() in user.lower():
                results.append({
                    'username': user,
                    'is_friend': user in friends,
                    'status': self.db.get_user(user)['status']
                })
        
        await websocket.send(json.dumps({
            'type': 'search_results',
            'results': results
        }))
        
        print(f"✅ Найдено {len(results)} пользователей")
    
    async def get_messages(self, websocket, data):
        """Получить историю сообщений"""
        username = data['username']
        friend = data['friend']
        
        print(f"📜 Запрос истории: {username} ↔ {friend}")
        
        messages = self.db.get_messages(username, friend)
        
        await websocket.send(json.dumps({
            'type': 'message_history',
            'messages': messages
        }))
        
        print(f"✅ Отправлено {len(messages)} сообщений")
    
    async def delete_message(self, websocket, data):
        """Удаление сообщения"""
        message_id = data['message_id']
        username = data['username']
        
        print(f"🗑️ {username} удаляет сообщение {message_id}")
        
        if self.db.delete_message(message_id, username):
            await websocket.send(json.dumps({
                'type': 'message_deleted',
                'message_id': message_id
            }))
            print(f"✅ Сообщение {message_id} удалено")
        else:
            await websocket.send(json.dumps({
                'type': 'error',
                'message': 'Не удалось удалить сообщение'
            }))
    
    async def typing_status(self, data):
        """Статус печати"""
        sender = data['from']
        receiver = data['to']
        is_typing = data['is_typing']
        
        if receiver in self.clients:
            await self.clients[receiver].send(json.dumps({
                'type': 'typing_status',
                'from': sender,
                'is_typing': is_typing
            }))
    
    async def get_all_users(self, websocket, data):
        """Получить список всех пользователей"""
        current_user = data['username']
        all_users = self.db.get_all_users()
        
        users = [u for u in all_users if u != current_user]
        
        await websocket.send(json.dumps({
            'type': 'all_users',
            'users': users
        }))
        
        print(f"✅ Отправлен список пользователей ({len(users)} шт.)")
    
    async def get_online_users(self, websocket, data):
        """Получить список онлайн пользователей"""
        online = list(self.clients.keys())
        
        await websocket.send(json.dumps({
            'type': 'online_users',
            'users': online
        }))
        
        print(f"✅ Онлайн: {len(online)} пользователей")
    
    async def broadcast_status(self, username, status):
        """Рассылка статуса пользователя друзьям"""
        friends = self.db.get_friends(username)
        
        print(f"📡 Рассылка статуса {username}: {status} → {friends}")
        
        for friend in friends:
            if friend in self.clients:
                try:
                    await self.clients[friend].send(json.dumps({
                        'type': 'user_status',
                        'username': username,
                        'status': status
                    }))
                except Exception as e:
                    print(f"❌ Ошибка отправки статуса {friend}: {e}")
    
    async def handle_client(self, websocket, path):
        """Обработка клиентского подключения"""
        current_user = None
        
        try:
            async for message in websocket:
                try:
                    data = json.loads(message)
                    action = data.get('action', 'unknown')
                    
                    if action != 'send_video_frame' and action != 'typing_status':
                        print(f"📨 Получено: {action} от {data.get('username', data.get('from', 'unknown'))}")
                    
                    # АУТЕНТИФИКАЦИЯ
                    if action == 'register':
                        await self.register(websocket, data)
                    
                    elif action == 'login':
                        await self.login(websocket, data)
                        current_user = data['username']
                    
                    # СООБЩЕНИЯ
                    elif action == 'send_message':
                        await self.send_message(data)
                    
                    elif action == 'get_messages':
                        await self.get_messages(websocket, data)
                    
                    elif action == 'delete_message':
                        await self.delete_message(websocket, data)
                    
                    elif action == 'typing_status':
                        await self.typing_status(data)
                    
                    # ДРУЗЬЯ
                    elif action == 'add_friend':
                        await self.add_friend(websocket, data)
                    
                    elif action == 'remove_friend':
                        await self.remove_friend(websocket, data)
                    
                    elif action == 'search_users':
                        await self.search_users(websocket, data)
                    
                    elif action == 'get_all_users':
                        await self.get_all_users(websocket, data)
                    
                    elif action == 'get_online_users':
                        await self.get_online_users(websocket, data)
                    
                    # ФАЙЛЫ
                    elif action == 'upload_file':
                        await self.upload_file(websocket, data)
                    
                    elif action == 'upload_avatar':
                        await self.upload_avatar(websocket, data)
                    
                    elif action == 'get_file':
                        await self.get_file(websocket, data)
                    
                    # БОТЫ
                    elif action == 'create_bot':
                        await self.bot_manager.create_bot(websocket, data)
                    
                    elif action == 'list_bots':
                        await self.bot_manager.list_bots(websocket, data)
                    
                    # ЗВОНКИ
                    elif action == 'initiate_call':
                        await self.call_manager.initiate_call(data)
                    
                    elif action == 'answer_call':
                        await self.call_manager.answer_call(data)
                    
                    elif action == 'reject_call':
                        await self.call_manager.reject_call(data)
                    
                    elif action == 'end_call':
                        await self.call_manager.end_call(data)
                    
                    elif action == 'send_video_frame':
                        await self.call_manager.relay_video_frame(data)
                    
                    elif action == 'send_audio_data':
                        await self.call_manager.relay_audio_data(data)
                    
                    else:
                        print(f"⚠️ Неизвестное действие: {action}")
                        await websocket.send(json.dumps({
                            'type': 'error',
                            'message': f'Неизвестное действие: {action}'
                        }))
                
                except json.JSONDecodeError as e:
                    print(f"❌ Ошибка JSON: {e}")
                except Exception as e:
                    print(f"❌ Ошибка обработки сообщения: {e}")
                    import traceback
                    traceback.print_exc()
        
        except websockets.exceptions.ConnectionClosed:
            print(f"⚠️ Соединение закрыто: {current_user}")
        
        except Exception as e:
            print(f"❌ Ошибка соединения: {e}")
            import traceback
            traceback.print_exc()
        
        finally:
            if current_user:
                if current_user in self.clients:
                    del self.clients[current_user]
                
                self.db.update_status(current_user, 'offline')
                await self.call_manager.cleanup_user_calls(current_user)
                await self.broadcast_status(current_user, 'offline')
                
                print(f"👋 {current_user} отключился")
    
    async def start(self):
        """Запуск сервера"""
        print("=" * 60)
        print("🚀 MyMessenger Server")
        print("=" * 60)
        print(f"📡 WebSocket: ws://localhost:8765")
        print(f"🌐 HTTP Server: http://localhost:8000")
        print(f"📁 Uploads: {os.path.abspath('uploads')}")
        print(f"🖼️ Avatars: {os.path.abspath('avatars')}")
        print("=" * 60)
        
        async with websockets.serve(
            self.handle_client, 
            "0.0.0.0",
            8765,
            max_size=20*1024*1024,
            ping_interval=20,
            ping_timeout=20
        ):
            print("✅ WebSocket сервер запущен и ожидает подключений...")
            await asyncio.Future()


# HTTP сервер для веб-версии
class CORSHTTPRequestHandler(SimpleHTTPRequestHandler):
    """HTTP сервер с поддержкой CORS и правильной маршрутизацией"""
    
    def do_GET(self):
        """Обработка GET запросов с правильной маршрутизацией"""
        # Нормализуем путь
        path = self.path.split('?')[0]  # Убираем query параметры
        
        # Маршрутизация для /web
        if path == '/web' or path == '/web/':
            # Показываем меню выбора
            self.path = '/web/index.html'
        elif path.startswith('/web/web/'):
            # Веб-мессенджер - оставляем путь как есть
            pass
        elif path.startswith('/web/'):
            # Остальные файлы в /web/ - оставляем как есть
            pass
        
        # Вызываем стандартный обработчик
        return super().do_GET()
    
    def end_headers(self):
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate')
        super().end_headers()
    
    def do_OPTIONS(self):
        self.send_response(200)
        self.end_headers()
    
    def log_message(self, format, *args):
        pass


def start_http_server():
    """Запуск HTTP сервера"""
    server_dir = os.path.dirname(os.path.abspath(__file__))
    project_root = os.path.dirname(server_dir)
    os.chdir(project_root)
    
    print(f"📂 HTTP сервер работает из: {os.getcwd()}")
    
    httpd = HTTPServer(('0.0.0.0', 8000), CORSHTTPRequestHandler)
    print("✅ HTTP сервер запущен на порту 8000")
    print("🌐 Меню выбора: http://localhost:8000/web")
    print("💬 Веб-мессенджер: http://localhost:8000/web/web/")
    httpd.serve_forever()


if __name__ == "__main__":
    # HTTP сервер в отдельном потоке
    http_thread = threading.Thread(target=start_http_server, daemon=True)
    http_thread.start()
    
    import time
    time.sleep(1)
    
    # Запуск WebSocket сервера
    try:
        server = MessengerServer()
        asyncio.run(server.start())
    except KeyboardInterrupt:
        print("\n⚠️ Сервер остановлен (Ctrl+C)")
    except Exception as e:
        print(f"❌ Критическая ошибка сервера: {e}")
        import traceback
        traceback.print_exc()