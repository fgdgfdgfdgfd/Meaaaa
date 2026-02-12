import sqlite3
import json
from datetime import datetime
import os

class Database:
    def __init__(self):
        self.conn = sqlite3.connect('messenger.db', check_same_thread=False)
        self.create_tables()
    
    def create_tables(self):
        cursor = self.conn.cursor()
        
        # Таблица пользователей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT UNIQUE NOT NULL,
                password BLOB NOT NULL,
                avatar TEXT DEFAULT 'default.png',
                status TEXT DEFAULT 'offline',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица сообщений
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sender TEXT NOT NULL,
                receiver TEXT NOT NULL,
                message TEXT NOT NULL,
                message_type TEXT DEFAULT 'text',
                file_path TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Таблица друзей
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS friends (
                user1 TEXT NOT NULL,
                user2 TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (user1, user2)
            )
        ''')
        
        # Таблица ботов
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS bots (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bot_name TEXT UNIQUE NOT NULL,
                owner TEXT NOT NULL,
                code TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        self.conn.commit()
        print("✅ База данных инициализирована")
    
    def create_user(self, username, password):
        try:
            cursor = self.conn.cursor()
            cursor.execute('INSERT INTO users (username, password) VALUES (?, ?)',
                         (username, password))
            self.conn.commit()
            print(f"✅ Пользователь {username} создан")
            return True
        except sqlite3.IntegrityError:
            print(f"❌ Пользователь {username} уже существует")
            return False
    
    def get_user(self, username):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM users WHERE username = ?', (username,))
        row = cursor.fetchone()
        
        if row:
            return {
                'id': row[0],
                'username': row[1],
                'password': row[2],
                'avatar': row[3],
                'status': row[4]
            }
        return None
    
    def user_exists(self, username):
        """Проверка существования пользователя"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM users WHERE username = ?', (username,))
        count = cursor.fetchone()[0]
        return count > 0
    
    def update_avatar(self, username, avatar_path):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE users SET avatar = ? WHERE username = ?',
                      (avatar_path, username))
        self.conn.commit()
        print(f"✅ Аватар обновлен для {username}: {avatar_path}")
        return True
    
    def update_status(self, username, status):
        cursor = self.conn.cursor()
        cursor.execute('UPDATE users SET status = ? WHERE username = ?',
                      (status, username))
        self.conn.commit()
        print(f"✅ Статус {username}: {status}")
    
    def save_message(self, sender, receiver, message, message_type='text', file_path=None):
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO messages (sender, receiver, message, message_type, file_path) 
            VALUES (?, ?, ?, ?, ?)
        ''', (sender, receiver, message, message_type, file_path))
        self.conn.commit()
    
    def get_messages(self, user1, user2, limit=50):
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT sender, receiver, message, message_type, file_path, timestamp 
            FROM messages 
            WHERE (sender = ? AND receiver = ?) 
               OR (sender = ? AND receiver = ?)
            ORDER BY timestamp DESC LIMIT ?
        ''', (user1, user2, user2, user1, limit))
        
        messages = []
        for row in cursor.fetchall():
            messages.append({
                'from': row[0],
                'to': row[1],
                'message': row[2],
                'type': row[3],
                'file_path': row[4],
                'timestamp': row[5]
            })
        
        return messages[::-1]
    
    def add_friend(self, user1, user2):
        """Добавление друга"""
        # Проверяем существование пользователей
        if not self.user_exists(user1):
            print(f"❌ Пользователь {user1} не существует")
            return False
        
        if not self.user_exists(user2):
            print(f"❌ Пользователь {user2} не существует")
            return False
        
        # Проверяем, не друзья ли уже
        if self.are_friends(user1, user2):
            print(f"❌ {user1} и {user2} уже друзья")
            return False
        
        try:
            cursor = self.conn.cursor()
            # Добавляем в обе стороны
            cursor.execute('INSERT INTO friends (user1, user2) VALUES (?, ?)',
                         (user1, user2))
            cursor.execute('INSERT INTO friends (user1, user2) VALUES (?, ?)',
                         (user2, user1))
            self.conn.commit()
            print(f"✅ {user1} и {user2} теперь друзья")
            return True
        except Exception as e:
            print(f"❌ Ошибка добавления друга: {e}")
            return False
    
    def are_friends(self, user1, user2):
        """Проверка дружбы"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT COUNT(*) FROM friends WHERE user1 = ? AND user2 = ?',
                      (user1, user2))
        count = cursor.fetchone()[0]
        return count > 0
    
    def get_friends(self, username):
        """Получить список друзей"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT user2 FROM friends WHERE user1 = ?', (username,))
        friends = [row[0] for row in cursor.fetchall()]
        print(f"✅ Друзья {username}: {friends}")
        return friends
    
    def get_all_users(self):
        """Получить всех пользователей"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT username FROM users')
        return [row[0] for row in cursor.fetchall()]
    
    def create_bot(self, bot_name, owner, code):
        try:
            cursor = self.conn.cursor()
            cursor.execute('''
                INSERT INTO bots (bot_name, owner, code) 
                VALUES (?, ?, ?)
            ''', (bot_name, owner, code))
            self.conn.commit()
            print(f"✅ Бот {bot_name} создан")
            return True
        except Exception as e:
            print(f"❌ Ошибка создания бота: {e}")
            return False
    
    def get_bot(self, bot_name):
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM bots WHERE bot_name = ?', (bot_name,))
        row = cursor.fetchone()
        
        if row:
            return {
                'id': row[0],
                'bot_name': row[1],
                'owner': row[2],
                'code': row[3]
            }
        return None
    
    def get_user_bots(self, username):
        cursor = self.conn.cursor()
        cursor.execute('SELECT bot_name FROM bots WHERE owner = ?', (username,))
        return [row[0] for row in cursor.fetchall()]