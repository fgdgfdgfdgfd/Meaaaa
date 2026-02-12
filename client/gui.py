import tkinter as tk
from tkinter import ttk, scrolledtext, messagebox, filedialog
import asyncio
import websockets
import json
import threading
import cv2
import pyaudio
import base64
import os
from PIL import Image, ImageTk, ImageDraw, ImageGrab
import numpy as np
from queue import Queue
import io

# Для захвата экрана
try:
    from mss import mss
    HAS_MSS = True
    print("✅ mss установлена - используется быстрый захват экрана")
except ImportError:
    HAS_MSS = False
    print("⚠️ mss не установлена - используется PIL (медленнее)")

class MessengerGUI:
    def __init__(self):
        self.root = tk.Tk()
        self.root.title("🚀 MyMessenger")
        self.root.geometry("1000x700")
        self.root.configure(bg="#ECF0F1")
        
        self.websocket = None
        self.username = None
        self.current_chat = None
        self.avatar_path = None
        
        # Очередь для сообщений
        self.message_queue = Queue()
        
        # Очередь для отправки видео
        self.video_send_queue = Queue()
        
        # Звонки
        self.active_call = None
        self.call_window = None
        self.camera = None
        self.audio = None
        self.video_running = False
        self.audio_running = False
        self.screen_sharing = False
        self.screen_capture = None
        
        # Для отправки видео
        self.sending_video = False
        
        # Event loop для asyncio
        self.loop = None
        
        self.create_login_screen()
    
    def create_login_screen(self):
        """Экран входа"""
        for widget in self.root.winfo_children():
            widget.destroy()
            
        login_frame = tk.Frame(self.root, bg="#ECF0F1")
        login_frame.pack(expand=True)
        
        tk.Label(login_frame, text="MyMessenger", 
                font=("Arial", 32, "bold"), bg="#ECF0F1", fg="#2C3E50").pack(pady=30)
        
        tk.Label(login_frame, text="Username:", 
                font=("Arial", 12), bg="#ECF0F1").pack()
        self.username_entry = tk.Entry(login_frame, width=30, font=("Arial", 12))
        self.username_entry.pack(pady=5)
        
        tk.Label(login_frame, text="Password:", 
                font=("Arial", 12), bg="#ECF0F1").pack()
        self.password_entry = tk.Entry(login_frame, width=30, show="*", font=("Arial", 12))
        self.password_entry.pack(pady=5)
        self.password_entry.bind('<Return>', lambda e: self.login())
        
        btn_frame = tk.Frame(login_frame, bg="#ECF0F1")
        btn_frame.pack(pady=20)
        
        tk.Button(btn_frame, text="Войти", command=self.login, 
                 width=12, font=("Arial", 12), bg="#3498DB", fg="white").pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Регистрация", command=self.register, 
                 width=12, font=("Arial", 12), bg="#2ECC71", fg="white").pack(side=tk.LEFT, padx=5)
    
    def create_main_screen(self):
        """Главный экран мессенджера"""
        for widget in self.root.winfo_children():
            widget.destroy()
        
        # Левая панель
        left_frame = tk.Frame(self.root, width=280, bg="#34495E")
        left_frame.pack(side=tk.LEFT, fill=tk.BOTH)
        left_frame.pack_propagate(False)
        
        # Профиль пользователя
        profile_frame = tk.Frame(left_frame, bg="#2C3E50", height=140)
        profile_frame.pack(fill=tk.X)
        profile_frame.pack_propagate(False)
        
        # Аватар
        avatar_frame = tk.Frame(profile_frame, bg="#2C3E50")
        avatar_frame.pack(pady=10)
        
        self.avatar_label = tk.Label(avatar_frame, bg="#2C3E50", cursor="hand2")
        self.avatar_label.pack()
        self.load_avatar()
        self.avatar_label.bind('<Button-1>', lambda e: self.change_avatar())
        
        tk.Label(avatar_frame, text="Нажмите для смены", 
                font=("Arial", 8), bg="#2C3E50", fg="#95A5A6").pack()
        
        tk.Label(profile_frame, text=f"{self.username}", 
                font=("Arial", 14, "bold"), bg="#2C3E50", fg="white").pack()
        
        # Кнопки управления
        btn_frame = tk.Frame(left_frame, bg="#34495E")
        btn_frame.pack(fill=tk.X, pady=10)
        
        tk.Button(btn_frame, text="➕ Добавить друга", 
                 command=self.add_friend_dialog, bg="#16A085", fg="white",
                 font=("Arial", 10), relief=tk.FLAT, cursor="hand2").pack(fill=tk.X, padx=10, pady=2)
        tk.Button(btn_frame, text="🤖 Мои боты", 
                 command=self.show_bots, bg="#8E44AD", fg="white",
                 font=("Arial", 10), relief=tk.FLAT, cursor="hand2").pack(fill=tk.X, padx=10, pady=2)
        tk.Button(btn_frame, text="➕ Создать бота", 
                 command=self.create_bot_dialog, bg="#9B59B6", fg="white",
                 font=("Arial", 10), relief=tk.FLAT, cursor="hand2").pack(fill=tk.X, padx=10, pady=2)
        
        # Список друзей
        friends_header = tk.Frame(left_frame, bg="#34495E")
        friends_header.pack(fill=tk.X, pady=5)
        
        tk.Label(friends_header, text="Друзья:", bg="#34495E", fg="white",
                font=("Arial", 12, "bold")).pack(side=tk.LEFT, padx=10)
        
        self.friends_count_label = tk.Label(friends_header, text="(0)", bg="#34495E", fg="#95A5A6",
                                            font=("Arial", 10))
        self.friends_count_label.pack(side=tk.LEFT)
        
        self.friends_listbox = tk.Listbox(left_frame, bg="#2C3E50", fg="white",
                                         font=("Arial", 11), selectbackground="#3498DB",
                                         relief=tk.FLAT, highlightthickness=0)
        self.friends_listbox.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        self.friends_listbox.bind('<<ListboxSelect>>', self.on_friend_select)
        
        # Правая панель - чат
        right_frame = tk.Frame(self.root, bg="#ECF0F1")
        right_frame.pack(side=tk.RIGHT, fill=tk.BOTH, expand=True)
        
        # Заголовок
        header_frame = tk.Frame(right_frame, bg="#3498DB", height=60)
        header_frame.pack(fill=tk.X)
        header_frame.pack_propagate(False)
        
        self.chat_header = tk.Label(header_frame, text="Выберите чат", 
                                    bg="#3498DB", fg="white", font=("Arial", 16, "bold"))
        self.chat_header.pack(side=tk.LEFT, padx=20)
        
        # Кнопки звонков и файлов
        call_btn_frame = tk.Frame(header_frame, bg="#3498DB")
        call_btn_frame.pack(side=tk.RIGHT, padx=20)
        
        tk.Button(call_btn_frame, text="📞", font=("Arial", 18), 
                 command=self.start_call, bg="#27AE60", fg="white", 
                 width=3, relief=tk.FLAT, cursor="hand2").pack(side=tk.LEFT, padx=5)
        tk.Button(call_btn_frame, text="📎", font=("Arial", 18), 
                 command=self.send_file, bg="#E67E22", fg="white", 
                 width=3, relief=tk.FLAT, cursor="hand2").pack(side=tk.LEFT, padx=5)
        
        # Область сообщений
        chat_container = tk.Frame(right_frame, bg="white")
        chat_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.chat_area = scrolledtext.ScrolledText(chat_container, state='disabled', 
                                                   wrap=tk.WORD, font=("Arial", 11),
                                                   bg="white", relief=tk.FLAT)
        self.chat_area.pack(fill=tk.BOTH, expand=True)
        
        # Поле ввода
        input_frame = tk.Frame(right_frame, bg="#ECF0F1")
        input_frame.pack(fill=tk.X, padx=10, pady=10)
        
        self.message_entry = tk.Entry(input_frame, font=("Arial", 13), 
                                      bg="white", relief=tk.SOLID, bd=1)
        self.message_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10), ipady=8)
        self.message_entry.bind('<Return>', lambda e: self.send_message())
        
        tk.Button(input_frame, text="Отправить", command=self.send_message,
                 font=("Arial", 12, "bold"), bg="#3498DB", fg="white", 
                 width=12, relief=tk.FLAT, cursor="hand2").pack(side=tk.RIGHT)
        
        print(f"✅ Главный экран создан для {self.username}")
    
    def login(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showerror("Ошибка", "Заполните все поля!")
            return
        
        self.username = username
        print(f"🔐 Попытка входа: {username}")
        threading.Thread(target=self.connect_websocket, 
                        args=(username, password, 'login'), daemon=True).start()
    
    def register(self):
        username = self.username_entry.get().strip()
        password = self.password_entry.get().strip()
        
        if not username or not password:
            messagebox.showerror("Ошибка", "Заполните все поля!")
            return
        
        if len(username) < 3:
            messagebox.showerror("Ошибка", "Имя пользователя должно быть не менее 3 символов!")
            return
        
        if len(password) < 4:
            messagebox.showerror("Ошибка", "Пароль должен быть не менее 4 символов!")
            return
        
        print(f"📝 Попытка регистрации: {username}")
        threading.Thread(target=self.connect_websocket, 
                        args=(username, password, 'register'), daemon=True).start()
    
    def connect_websocket(self, username, password, action):
        async def connect():
            try:
                print(f"🔌 Подключение к серверу...")
                self.websocket = await websockets.connect('ws://localhost:8765', 
                                                          max_size=20*1024*1024,
                                                          ping_interval=20,
                                                          ping_timeout=20)
                print(f"✅ Подключено к серверу")
                
                await self.websocket.send(json.dumps({
                    'action': action,
                    'username': username,
                    'password': password
                }))
                
                print(f"📤 Отправлен запрос: {action}")
                
                response = await self.websocket.recv()
                data = json.loads(response)
                
                print(f"📥 Получен ответ: {data['type']}")
                
                if data['type'] == 'login_success':
                    self.avatar_path = data.get('avatar', None)
                    self.root.after(0, self.create_main_screen)
                    
                    if 'friends' in data and data['friends']:
                        print(f"👥 Друзья: {data['friends']}")
                        for friend in data['friends']:
                            self.root.after(0, self.add_friend_to_list, friend)
                    else:
                        print(f"👥 Нет друзей")
                    
                    # Сохраняем event loop
                    self.loop = asyncio.get_event_loop()
                    
                    asyncio.create_task(self.listen_messages())
                    asyncio.create_task(self.video_sender_loop())
                    self.root.after(100, self.process_message_queue)
                    
                    await asyncio.Future()
                    
                elif data['type'] == 'register_success':
                    self.root.after(0, lambda: messagebox.showinfo("Успех", 
                        "Регистрация успешна! Теперь войдите в систему."))
                    print(f"✅ Регистрация успешна")
                    
                else:
                    self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                        data.get('message', 'Ошибка')))
                    print(f"❌ Ошибка: {data.get('message')}")
            
            except ConnectionRefusedError:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                    "Не удалось подключиться к серверу. Убедитесь, что сервер запущен."))
                print(f"❌ Сервер не доступен")
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                    f"Не удалось подключиться: {e}"))
                print(f"❌ Ошибка подключения: {e}")
        
        asyncio.run(connect())
    
    async def listen_messages(self):
        """Прослушивание входящих сообщений"""
        try:
            async for message in self.websocket:
                data = json.loads(message)
                print(f"📨 Получено: {data['type']}")
                self.message_queue.put(data)
        
        except websockets.exceptions.ConnectionClosed:
            print(f"⚠️ Соединение с сервером закрыто")
        except Exception as e:
            print(f"❌ Ошибка прослушивания: {e}")
    
    async def video_sender_loop(self):
        """Асинхронный цикл отправки видео кадров"""
        print("🎥 Запущен цикл отправки видео")
        try:
            while True:
                try:
                    if not self.video_send_queue.empty():
                        frame_data = self.video_send_queue.get_nowait()
                        await self.websocket.send(json.dumps(frame_data))
                    
                    await asyncio.sleep(0.01)
                    
                except Exception as e:
                    print(f"❌ Ошибка отправки видео: {e}")
                    await asyncio.sleep(0.1)
        except asyncio.CancelledError:
            print("🎥 Цикл отправки видео остановлен")
    
    def process_message_queue(self):
        """Обработка очереди сообщений в главном потоке"""
        try:
            while not self.message_queue.empty():
                data = self.message_queue.get_nowait()
                
                if data['type'] == 'new_message':
                    self.display_message(data['from'], data['message'], 
                                       data.get('message_type', 'text'),
                                       data.get('file_path'))
                
                elif data['type'] == 'friend_added':
                    friend = data['friend']
                    self.add_friend_to_list(friend)
                    messagebox.showinfo("Друг добавлен", 
                        data.get('message', f'{friend} добавлен в друзья'))
                
                elif data['type'] == 'incoming_call':
                    self.show_incoming_call(data['from'], data['call_type'], data['call_id'])
                
                elif data['type'] == 'call_accepted':
                    self.on_call_accepted(data['call_id'])
                
                elif data['type'] == 'call_rejected':
                    self.on_call_rejected()
                
                elif data['type'] == 'call_ended':
                    self.on_call_ended()
                
                elif data['type'] == 'message_history':
                    self.load_message_history(data['messages'])
                
                elif data['type'] == 'video_frame':
                    self.display_remote_video(data['frame_data'], data.get('source_type', 'camera'))
                
                elif data['type'] == 'user_status':
                    print(f"👤 {data['username']} is {data['status']}")
                
                elif data['type'] == 'error':
                    messagebox.showerror("Ошибка", data.get('message', 'Произошла ошибка'))
                
                elif data['type'] == 'bot_list':
                    bots = data.get('bots', [])
                    bot_list = "\n".join(bots) if bots else "Нет ботов"
                    messagebox.showinfo("Мои боты", bot_list)
        
        except Exception as e:
            print(f"❌ Ошибка обработки очереди: {e}")
        
        self.root.after(100, self.process_message_queue)
    
    def add_friend_to_list(self, friend):
        current_friends = self.friends_listbox.get(0, tk.END)
        if friend not in current_friends:
            self.friends_listbox.insert(tk.END, friend)
            count = self.friends_listbox.size()
            self.friends_count_label.config(text=f"({count})")
            print(f"✅ Друг добавлен в список: {friend}")
    
    def on_friend_select(self, event):
        selection = self.friends_listbox.curselection()
        if selection:
            self.current_chat = self.friends_listbox.get(selection[0])
            self.chat_header.config(text=f"💬 {self.current_chat}")
            print(f"💬 Открыт чат с: {self.current_chat}")
            self.load_messages()
    
    def load_messages(self):
        if not self.current_chat or not self.websocket:
            return
        
        async def load():
            try:
                await self.websocket.send(json.dumps({
                    'action': 'get_messages',
                    'username': self.username,
                    'friend': self.current_chat
                }))
            except Exception as e:
                print(f"❌ Ошибка загрузки сообщений: {e}")
        
        threading.Thread(target=lambda: asyncio.run(load()), daemon=True).start()
    
    def load_message_history(self, messages):
        self.chat_area.config(state='normal')
        self.chat_area.delete(1.0, tk.END)
        
        for msg in messages:
            sender = "Вы" if msg['from'] == self.username else msg['from']
            
            if msg['type'] == 'text':
                self.chat_area.insert(tk.END, f"{sender}: {msg['message']}\n")
            elif msg['type'] == 'image':
                self.chat_area.insert(tk.END, f"{sender}: [Фото] {msg['message']}\n")
            elif msg['type'] == 'file':
                self.chat_area.insert(tk.END, f"{sender}: [Файл] {msg['message']}\n")
        
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)
        print(f"📜 Загружено {len(messages)} сообщений")
    
    def send_message(self):
        if not self.current_chat:
            messagebox.showwarning("Предупреждение", "Выберите контакт!")
            return
        
        message = self.message_entry.get().strip()
        if not message:
            return
        
        async def send():
            try:
                await self.websocket.send(json.dumps({
                    'action': 'send_message',
                    'from': self.username,
                    'to': self.current_chat,
                    'message': message,
                    'message_type': 'text'
                }))
            except Exception as e:
                print(f"❌ Ошибка отправки: {e}")
        
        threading.Thread(target=lambda: asyncio.run(send()), daemon=True).start()
        
        self.display_message(self.username, message, 'text')
        self.message_entry.delete(0, tk.END)
    
    def display_message(self, sender, message, msg_type='text', file_path=None):
        self.chat_area.config(state='normal')
        sender_name = "Вы" if sender == self.username else sender
        
        if msg_type == 'text':
            self.chat_area.insert(tk.END, f"{sender_name}: {message}\n")
        elif msg_type == 'image':
            self.chat_area.insert(tk.END, f"{sender_name}: [Фото] {message}\n")
        elif msg_type == 'file':
            self.chat_area.insert(tk.END, f"{sender_name}: [Файл] {message}\n")
        
        self.chat_area.see(tk.END)
        self.chat_area.config(state='disabled')
    
    def send_file(self):
        if not self.current_chat:
            messagebox.showwarning("Предупреждение", "Выберите контакт!")
            return
        
        file_path = filedialog.askopenfilename(
            title="Выберите файл",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg *.gif"), 
                      ("Все файлы", "*.*")]
        )
        
        if file_path:
            print(f"📎 Выбран файл: {file_path}")
            
            async def upload():
                try:
                    filename = os.path.basename(file_path)
                    is_image = filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif'))
                    
                    if is_image:
                        img = Image.open(file_path)
                        max_size = 1024
                        if img.width > max_size or img.height > max_size:
                            img.thumbnail((max_size, max_size), Image.Resampling.LANCZOS)
                        
                        buffer = io.BytesIO()
                        img.save(buffer, format='JPEG', quality=70, optimize=True)
                        file_data = base64.b64encode(buffer.getvalue()).decode()
                    else:
                        with open(file_path, 'rb') as f:
                            file_content = f.read()
                            if len(file_content) > 5*1024*1024:
                                self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                                    "Файл слишком большой! Максимум 5MB"))
                                return
                            file_data = base64.b64encode(file_content).decode()
                    
                    await self.websocket.send(json.dumps({
                        'action': 'upload_file',
                        'from': self.username,
                        'filename': filename,
                        'file_data': file_data
                    }))
                    
                except Exception as e:
                    error_msg = str(e)
                    print(f"❌ Ошибка отправки файла: {error_msg}")
                    self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                        f"Не удалось отправить файл: {error_msg}"))
            
            threading.Thread(target=lambda: asyncio.run(upload()), daemon=True).start()
    
    def load_avatar(self):
        try:
            if self.avatar_path and os.path.exists(self.avatar_path):
                img = Image.open(self.avatar_path)
            else:
                img = Image.new('RGB', (100, 100), color='#3498DB')
                draw = ImageDraw.Draw(img)
                
                if self.username:
                    from PIL import ImageFont
                    try:
                        font = ImageFont.truetype("arial.ttf", 50)
                    except:
                        font = ImageFont.load_default()
                    
                    letter = self.username[0].upper()
                    bbox = draw.textbbox((0, 0), letter, font=font)
                    text_width = bbox[2] - bbox[0]
                    text_height = bbox[3] - bbox[1]
                    
                    x = (100 - text_width) // 2
                    y = (100 - text_height) // 2 - 10
                    
                    draw.text((x, y), letter, fill='white', font=font)
            
            img = img.resize((80, 80), Image.Resampling.LANCZOS)
            
            mask = Image.new('L', (80, 80), 0)
            mask_draw = ImageDraw.Draw(mask)
            mask_draw.ellipse((0, 0, 80, 80), fill=255)
            
            output = Image.new('RGBA', (80, 80), (0, 0, 0, 0))
            output.paste(img, (0, 0))
            output.putalpha(mask)
            
            photo = ImageTk.PhotoImage(output)
            self.avatar_label.config(image=photo)
            self.avatar_label.image = photo
            
        except Exception as e:
            print(f"❌ Ошибка загрузки аватара: {e}")
            self.avatar_label.config(text="👤", font=("Arial", 40), bg="#2C3E50", fg="white")
    
    def change_avatar(self):
        file_path = filedialog.askopenfilename(
            title="Выберите аватар",
            filetypes=[("Изображения", "*.png *.jpg *.jpeg")]
        )
        
        if file_path:
            async def upload():
                try:
                    img = Image.open(file_path)
                    img.thumbnail((200, 200), Image.Resampling.LANCZOS)
                    
                    buffer = io.BytesIO()
                    img.save(buffer, format='PNG', optimize=True)
                    avatar_data = base64.b64encode(buffer.getvalue()).decode()
                    
                    await self.websocket.send(json.dumps({
                        'action': 'upload_avatar',
                        'username': self.username,
                        'avatar_data': avatar_data
                    }))
                    
                    self.root.after(0, lambda: messagebox.showinfo("Успех", "Аватар обновлен!"))
                        
                except Exception as e:
                    self.root.after(0, lambda: messagebox.showerror("Ошибка", 
                        f"Не удалось загрузить аватар: {e}"))
            
            threading.Thread(target=lambda: asyncio.run(upload()), daemon=True).start()
    
    def add_friend_dialog(self):
        add_window = tk.Toplevel(self.root)
        add_window.title("Добавить друга")
        add_window.geometry("400x200")
        add_window.configure(bg="#ECF0F1")
        add_window.transient(self.root)
        add_window.grab_set()
        
        tk.Label(add_window, text="Добавить друга", 
                font=("Arial", 16, "bold"), bg="#ECF0F1").pack(pady=20)
        
        tk.Label(add_window, text="Введите имя пользователя:", 
                bg="#ECF0F1", font=("Arial", 11)).pack()
        
        friend_entry = tk.Entry(add_window, width=30, font=("Arial", 12))
        friend_entry.pack(pady=10)
        friend_entry.focus()
        
        def add():
            friend = friend_entry.get().strip()
            if not friend:
                messagebox.showerror("Ошибка", "Введите имя пользователя!")
                return
            
            if friend == self.username:
                messagebox.showerror("Ошибка", "Нельзя добавить себя в друзья!")
                return
            
            async def send():
                try:
                    await self.websocket.send(json.dumps({
                        'action': 'add_friend',
                        'username': self.username,
                        'friend': friend
                    }))
                except Exception as e:
                    print(f"❌ Ошибка добавления друга: {e}")
            
            threading.Thread(target=lambda: asyncio.run(send()), daemon=True).start()
            add_window.destroy()
        
        friend_entry.bind('<Return>', lambda e: add())
        
        btn_frame = tk.Frame(add_window, bg="#ECF0F1")
        btn_frame.pack(pady=15)
        
        tk.Button(btn_frame, text="Добавить", command=add,
                 bg="#3498DB", fg="white", font=("Arial", 11), width=12).pack(side=tk.LEFT, padx=5)
        tk.Button(btn_frame, text="Отмена", command=add_window.destroy,
                 bg="#95A5A6", fg="white", font=("Arial", 11), width=12).pack(side=tk.LEFT, padx=5)
    
    def create_bot_dialog(self):
        bot_window = tk.Toplevel(self.root)
        bot_window.title("Создать бота")
        bot_window.geometry("700x550")
        bot_window.configure(bg="#ECF0F1")
        
        tk.Label(bot_window, text="Создание бота", 
                font=("Arial", 18, "bold"), bg="#ECF0F1").pack(pady=15)
        
        tk.Label(bot_window, text="Имя бота:", bg="#ECF0F1").pack()
        bot_name_entry = tk.Entry(bot_window, width=50, font=("Arial", 11))
        bot_name_entry.pack(pady=5)
        
        tk.Label(bot_window, text="Код бота (Python):", bg="#ECF0F1").pack(pady=5)
        code_text = scrolledtext.ScrolledText(bot_window, width=80, height=20, 
                                              font=("Consolas", 10))
        code_text.pack(padx=15, pady=5)
        
        code_text.insert(tk.END, """def on_message(user, message):
    if message.startswith('/start'):
        return f'Привет, {user}! Я бот.'
    
    elif message.startswith('/help'):
        return 'Команды:\\n/start - начать\\n/help - помощь'
    
    else:
        return f'Эхо: {message}'
""")
        
        def create():
            bot_name = bot_name_entry.get().strip()
            code = code_text.get(1.0, tk.END)
            
            if not bot_name:
                messagebox.showerror("Ошибка", "Введите имя бота!")
                return
            
            async def send():
                try:
                    await self.websocket.send(json.dumps({
                        'action': 'create_bot',
                        'username': self.username,
                        'bot_name': bot_name,
                        'code': code
                    }))
                except Exception as e:
                    print(f"❌ Ошибка создания бота: {e}")
            
            threading.Thread(target=lambda: asyncio.run(send()), daemon=True).start()
            bot_window.destroy()
            messagebox.showinfo("Успех", f"Бот {bot_name} создан!")
        
        tk.Button(bot_window, text="Создать бота", command=create,
                 bg="#9B59B6", fg="white", font=("Arial", 12)).pack(pady=15)
    
    def show_bots(self):
        async def get_bots():
            try:
                await self.websocket.send(json.dumps({
                    'action': 'list_bots',
                    'username': self.username
                }))
            except Exception as e:
                print(f"❌ Ошибка получения ботов: {e}")
        
        threading.Thread(target=lambda: asyncio.run(get_bots()), daemon=True).start()
    
    def start_call(self):
        if not self.current_chat:
            messagebox.showwarning("Предупреждение", "Выберите контакт!")
            return
        
        call_id = f"{self.username}_{self.current_chat}_call"
        
        async def initiate():
            try:
                await self.websocket.send(json.dumps({
                    'action': 'initiate_call',
                    'from': self.username,
                    'to': self.current_chat,
                    'call_type': 'call'
                }))
            except Exception as e:
                print(f"❌ Ошибка начала звонка: {e}")
        
        threading.Thread(target=lambda: asyncio.run(initiate()), daemon=True).start()
        self.show_calling_screen(self.current_chat, call_id)
    
    def show_calling_screen(self, username, call_id):
        calling_window = tk.Toplevel(self.root)
        calling_window.title("Звонок...")
        calling_window.geometry("400x350")
        calling_window.configure(bg="#34495E")
        
        tk.Label(calling_window, text="📞", font=("Arial", 70), 
                bg="#34495E", fg="white").pack(pady=40)
        
        tk.Label(calling_window, text=f"Звоним {username}...", 
                font=("Arial", 20, "bold"), bg="#34495E", fg="white").pack()
        
        tk.Label(calling_window, text="Ожидание ответа", 
                font=("Arial", 13), bg="#34495E", fg="#BDC3C7").pack(pady=15)
        
        def cancel():
            async def end():
                try:
                    await self.websocket.send(json.dumps({
                        'action': 'end_call',
                        'call_id': call_id
                    }))
                except:
                    pass
            
            threading.Thread(target=lambda: asyncio.run(end()), daemon=True).start()
            calling_window.destroy()
        
        tk.Button(calling_window, text="Отменить", font=("Arial", 14, "bold"), 
                 bg="#E74C3C", fg="white", width=15, command=cancel).pack(pady=25)
        
        self.calling_window = calling_window
    
    def show_incoming_call(self, caller, call_type, call_id):
        incoming_window = tk.Toplevel(self.root)
        incoming_window.title("Входящий звонок")
        incoming_window.geometry("450x400")
        incoming_window.configure(bg="#27AE60")
        
        tk.Label(incoming_window, text="📞", font=("Arial", 70), 
                bg="#27AE60", fg="white").pack(pady=40)
        
        tk.Label(incoming_window, text=f"{caller} звонит...", 
                font=("Arial", 22, "bold"), bg="#27AE60", fg="white").pack()
        
        tk.Label(incoming_window, text="ВХОДЯЩИЙ ЗВОНОК", 
                font=("Arial", 14), bg="#27AE60", fg="white").pack(pady=15)
        
        btn_frame = tk.Frame(incoming_window, bg="#27AE60")
        btn_frame.pack(pady=35)
        
        def accept():
            async def answer():
                try:
                    await self.websocket.send(json.dumps({
                        'action': 'answer_call',
                        'call_id': call_id,
                        'username': self.username
                    }))
                except Exception as e:
                    print(f"❌ Ошибка ответа на звонок: {e}")
            
            threading.Thread(target=lambda: asyncio.run(answer()), daemon=True).start()
            incoming_window.destroy()
            self.open_call_window(caller, call_id)
        
        def reject():
            async def reject_call():
                try:
                    await self.websocket.send(json.dumps({
                        'action': 'reject_call',
                        'call_id': call_id
                    }))
                except:
                    pass
            
            threading.Thread(target=lambda: asyncio.run(reject_call()), daemon=True).start()
            incoming_window.destroy()
        
        tk.Button(btn_frame, text="✅ Принять", font=("Arial", 14, "bold"), 
                 bg="white", fg="#27AE60", width=12, command=accept).pack(side=tk.LEFT, padx=10)
        tk.Button(btn_frame, text="❌ Отклонить", font=("Arial", 14, "bold"), 
                 bg="#E74C3C", fg="white", width=12, command=reject).pack(side=tk.LEFT, padx=10)
    
    def on_call_accepted(self, call_id):
        if hasattr(self, 'calling_window') and self.calling_window:
            self.calling_window.destroy()
        
        receiver = call_id.split('_')[1]
        self.open_call_window(receiver, call_id)
    
    def on_call_rejected(self):
        if hasattr(self, 'calling_window') and self.calling_window:
            self.calling_window.destroy()
        
        messagebox.showinfo("Звонок отклонен", "Пользователь отклонил звонок")
    
    def on_call_ended(self):
        if self.call_window:
            self.stop_call()
    
    def open_call_window(self, username, call_id):
        """Окно звонка"""
        self.call_window = tk.Toplevel(self.root)
        self.call_window.title(f"📞 Звонок - {username}")
        self.call_window.geometry("900x650")
        self.call_window.configure(bg="#2C3E50")
        
        header = tk.Frame(self.call_window, bg="#34495E", height=60)
        header.pack(fill=tk.X)
        
        tk.Label(header, text=f"Звонок с {username}", 
                font=("Arial", 18, "bold"), bg="#34495E", fg="white").pack(pady=15)
        
        # Видео область
        video_frame = tk.Frame(self.call_window, bg="#2C3E50")
        video_frame.pack(fill=tk.BOTH, expand=True, padx=15, pady=15)
        
        # Удаленное видео (большое)
        self.remote_video_label = tk.Label(video_frame, bg="black", 
                                           text="Ожидание видео от собеседника...",
                                           fg="white", font=("Arial", 16))
        self.remote_video_label.pack(fill=tk.BOTH, expand=True)
        
        # Локальное видео (маленькое)
        self.local_video_label = tk.Label(video_frame, bg="#34495E", text="")
        self.local_video_label.place(x=15, y=15, width=220, height=165)
        
        # Панель управления
        controls = tk.Frame(self.call_window, bg="#34495E", height=100)
        controls.pack(fill=tk.X)
        
        btn_frame = tk.Frame(controls, bg="#34495E")
        btn_frame.pack(pady=25)
        
        # Кнопки
        self.mic_btn = tk.Button(btn_frame, text="🎤", font=("Arial", 22), 
                              width=4, command=self.toggle_mic, bg="#95A5A6", 
                              fg="white", relief=tk.FLAT, cursor="hand2")
        self.mic_btn.pack(side=tk.LEFT, padx=12)
        
        self.cam_btn = tk.Button(btn_frame, text="📹", font=("Arial", 22), 
                              width=4, command=self.toggle_camera, bg="#95A5A6", 
                              fg="white", relief=tk.FLAT, cursor="hand2")
        self.cam_btn.pack(side=tk.LEFT, padx=12)
        
        self.screen_btn = tk.Button(btn_frame, text="🖥️", font=("Arial", 22), 
                                  width=4, command=self.toggle_screen, bg="#95A5A6", 
                                  fg="white", relief=tk.FLAT, cursor="hand2")
        self.screen_btn.pack(side=tk.LEFT, padx=12)
        
        tk.Button(btn_frame, text="📞", font=("Arial", 22), 
                 width=4, command=self.end_call, bg="#E74C3C", 
                 fg="white", relief=tk.FLAT, cursor="hand2").pack(side=tk.LEFT, padx=12)
        
        self.call_window.protocol("WM_DELETE_WINDOW", self.end_call)
        
        self.active_call = call_id
        self.video_running = False
        self.audio_running = False
        self.screen_sharing = False
        self.sending_video = False
        
        print(f"✅ Окно звонка открыто")
    
    def toggle_mic(self):
        self.audio_running = not self.audio_running
        
        if self.audio_running:
            self.mic_btn.configure(bg="#27AE60")
            self.start_audio()
            print("🎤 Микрофон включен")
        else:
            self.mic_btn.configure(bg="#95A5A6")
            self.stop_audio()
            print("🎤 Микрофон выключен")
    
    def toggle_camera(self):
        self.video_running = not self.video_running
        
        if self.video_running:
            self.cam_btn.configure(bg="#27AE60")
            if self.screen_sharing:
                self.screen_sharing = False
                self.screen_btn.configure(bg="#95A5A6")
                self.stop_screen_sharing()
            
            self.start_camera()
            print("📹 Камера включена")
        else:
            self.cam_btn.configure(bg="#95A5A6")
            self.stop_camera()
            print("📹 Камера выключена")
    
    def toggle_screen(self):
        self.screen_sharing = not self.screen_sharing
        
        if self.screen_sharing:
            self.screen_btn.configure(bg="#27AE60")
            if self.video_running:
                self.video_running = False
                self.cam_btn.configure(bg="#95A5A6")
                self.stop_camera()
            
            self.start_screen_sharing()
            print("🖥️ Демонстрация экрана включена")
        else:
            self.screen_btn.configure(bg="#95A5A6")
            self.stop_screen_sharing()
            print("🖥️ Демонстрация экрана выключена")
    
    def start_camera(self):
        try:
            self.camera = cv2.VideoCapture(0)
            if not self.camera.isOpened():
                print("❌ Не удалось открыть камеру")
                self.video_running = False
                self.cam_btn.configure(bg="#95A5A6")
                messagebox.showerror("Ошибка", "Не удалось открыть камеру!")
                return
            
            self.camera.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
            self.camera.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
            self.sending_video = True
            threading.Thread(target=self.video_loop, daemon=True).start()
            print("✅ Камера запущена")
        except Exception as e:
            print(f"❌ Ошибка камеры: {e}")
            self.video_running = False
            self.cam_btn.configure(bg="#95A5A6")
    
    def stop_camera(self):
        self.video_running = False
        self.sending_video = False
        if self.camera:
            self.camera.release()
            self.camera = None
        
        if self.local_video_label and self.local_video_label.winfo_exists():
            self.local_video_label.configure(image='', text='')
        
        print("✅ Камера остановлена")
    
    def video_loop(self):
        """Цикл обработки видео с камеры"""
        frame_count = 0
        print("📹 Запущен цикл захвата видео с камеры")
        
        while self.video_running and self.sending_video:
            if self.camera and self.camera.isOpened():
                ret, frame = self.camera.read()
                if ret:
                    try:
                        frame = cv2.flip(frame, 1)
                        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                        img = Image.fromarray(frame_rgb)
                        
                        # Отображаем локально
                        small_img = img.copy()
                        small_img.thumbnail((220, 165), Image.Resampling.LANCZOS)
                        small_imgtk = ImageTk.PhotoImage(image=small_img)
                        
                        if self.local_video_label and self.local_video_label.winfo_exists():
                            self.local_video_label.imgtk = small_imgtk
                            self.local_video_label.configure(image=small_imgtk)
                        
                        # Отправляем каждый 3-й кадр
                        frame_count += 1
                        if frame_count % 3 == 0:
                            self.send_video_frame_sync(img, 'camera')
                        
                    except Exception as e:
                        print(f"❌ Ошибка отображения видео: {e}")
                        break
            
            import time
            time.sleep(0.033)
        
        print("📹 Цикл видео с камеры остановлен")
    
    def start_screen_sharing(self):
        self.sending_video = True
        threading.Thread(target=self.screen_share_loop, daemon=True).start()
        print("✅ Демонстрация экрана запущена")
    
    def stop_screen_sharing(self):
        self.screen_sharing = False
        self.sending_video = False
        
        if self.local_video_label and self.local_video_label.winfo_exists():
            self.local_video_label.configure(image='', text='')
        
        print("✅ Демонстрация экрана остановлена")
    
    def screen_share_loop(self):
        """Цикл захвата экрана"""
        frame_count = 0
        print("🖥️ Запущен цикл захвата экрана")
        
        # Создаем новый экземпляр MSS для этого потока
        local_screen_capture = None
        if HAS_MSS:
            try:
                local_screen_capture = mss()
                print("✅ MSS инициализирована в потоке")
            except Exception as e:
                print(f"⚠️ Ошибка MSS: {e}, используется PIL")
                local_screen_capture = None
        
        while self.screen_sharing and self.sending_video:
            try:
                if local_screen_capture:
                    monitor = local_screen_capture.monitors[1]
                    screenshot = local_screen_capture.grab(monitor)
                    img = Image.frombytes('RGB', screenshot.size, screenshot.bgra, 'raw', 'BGRX')
                else:
                    img = ImageGrab.grab()
                
                # Отображаем локально
                small_img = img.copy()
                small_img.thumbnail((220, 165), Image.Resampling.LANCZOS)
                small_imgtk = ImageTk.PhotoImage(image=small_img)
                
                if self.local_video_label and self.local_video_label.winfo_exists():
                    self.local_video_label.imgtk = small_imgtk
                    self.local_video_label.configure(image=small_imgtk)
                
                # Отправляем каждый 2-й кадр
                frame_count += 1
                if frame_count % 2 == 0:
                    self.send_video_frame_sync(img, 'screen')
                
            except Exception as e:
                print(f"❌ Ошибка захвата экрана: {e}")
                break
            
            import time
            time.sleep(0.15)
        
        # Закрываем MSS
        if local_screen_capture:
            try:
                local_screen_capture.close()
            except:
                pass
        
        print("🖥️ Цикл захвата экрана остановлен")
    
    def send_video_frame_sync(self, img, source_type):
        """Синхронная отправка видео кадра"""
        if not self.active_call:
            return
        
        try:
            # Сжимаем изображение
            img_resized = img.copy()
            img_resized.thumbnail((640, 480), Image.Resampling.LANCZOS)
            
            # Конвертируем в JPEG
            buffer = io.BytesIO()
            img_resized.save(buffer, format='JPEG', quality=50, optimize=True)
            frame_data = base64.b64encode(buffer.getvalue()).decode()
            
            # Добавляем в очередь отправки
            message = {
                'action': 'send_video_frame',
                'call_id': self.active_call,
                'from': self.username,
                'frame_data': frame_data,
                'source_type': source_type
            }
            
            try:
                self.video_send_queue.put_nowait(message)
            except:
                pass
            
        except Exception as e:
            print(f"❌ Ошибка подготовки кадра: {e}")
    
    def display_remote_video(self, frame_data, source_type):
        """Отображение полученного видео"""
        try:
            # Декодируем изображение
            img_bytes = base64.b64decode(frame_data)
            img = Image.open(io.BytesIO(img_bytes))
            
            # Отображаем в большом окне
            if self.remote_video_label and self.remote_video_label.winfo_exists():
                label_width = self.remote_video_label.winfo_width()
                label_height = self.remote_video_label.winfo_height()
                
                if label_width > 1 and label_height > 1:
                    display_img = img.copy()
                    display_img.thumbnail((label_width, label_height), Image.Resampling.LANCZOS)
                    imgtk = ImageTk.PhotoImage(image=display_img)
                    
                    self.remote_video_label.imgtk_remote = imgtk
                    self.remote_video_label.configure(image=imgtk, text="")
        
        except Exception as e:
            print(f"❌ Ошибка отображения удаленного видео: {e}")
    
    def start_audio(self):
        try:
            self.audio = pyaudio.PyAudio()
            print("🎤 Аудио инициализировано")
        except Exception as e:
            print(f"❌ Ошибка аудио: {e}")
    
    def stop_audio(self):
        if self.audio:
            try:
                self.audio.terminate()
                self.audio = None
            except:
                pass
    
    def end_call(self):
        self.stop_call()
        
        async def send():
            try:
                await self.websocket.send(json.dumps({
                    'action': 'end_call',
                    'call_id': self.active_call
                }))
            except:
                pass
        
        threading.Thread(target=lambda: asyncio.run(send()), daemon=True).start()
    
    def stop_call(self):
        self.video_running = False
        self.audio_running = False
        self.screen_sharing = False
        self.sending_video = False
        
        if self.camera:
            self.camera.release()
            self.camera = None
        
        if self.audio:
            try:
                self.audio.terminate()
            except:
                pass
            self.audio = None
        
        if self.call_window and self.call_window.winfo_exists():
            self.call_window.destroy()
            self.call_window = None
        
        self.active_call = None
        print("📞 Звонок завершен")
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    import tkinter.simpledialog
    app = MessengerGUI()
    app.run()