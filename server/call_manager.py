import asyncio
import json

class CallManager:
    def __init__(self, server):
        self.server = server
        self.active_calls = {}  # {call_id: {caller, receiver, status}}
    
    async def initiate_call(self, data):
        """Начать звонок"""
        caller = data['from']
        receiver = data['to']
        call_type = data['call_type']
        
        call_id = f"{caller}_{receiver}_{call_type}"
        
        print(f"📞 Запрос звонка: {caller} → {receiver}")
        
        # Проверяем, онлайн ли получатель
        if receiver not in self.server.clients:
            await self.server.clients[caller].send(json.dumps({
                'type': 'call_failed',
                'message': 'Пользователь оффлайн'
            }))
            print(f"❌ {receiver} оффлайн")
            return
        
        # Отправляем уведомление получателю
        await self.server.clients[receiver].send(json.dumps({
            'type': 'incoming_call',
            'from': caller,
            'call_type': call_type,
            'call_id': call_id
        }))
        
        # Уведомляем звонящего
        await self.server.clients[caller].send(json.dumps({
            'type': 'call_initiated',
            'to': receiver,
            'call_id': call_id
        }))
        
        print(f"✅ Звонок инициирован: {call_id}")
    
    async def answer_call(self, data):
        """Принять звонок"""
        call_id = data['call_id']
        answerer = data['username']
        
        print(f"📞 Ответ на звонок: {call_id}")
        
        # Извлекаем информацию из call_id
        parts = call_id.split('_')
        if len(parts) >= 2:
            caller = parts[0]
        else:
            print(f"❌ Неверный формат call_id: {call_id}")
            return
        
        # Уведомляем звонящего
        if caller in self.server.clients:
            await self.server.clients[caller].send(json.dumps({
                'type': 'call_accepted',
                'call_id': call_id
            }))
            
            # Сохраняем активный звонок
            self.active_calls[call_id] = {
                'caller': caller,
                'receiver': answerer,
                'status': 'active'
            }
            
            print(f"✅ Звонок принят: {caller} ↔ {answerer}")
        else:
            print(f"❌ {caller} не найден в активных клиентах")
    
    async def reject_call(self, data):
        """Отклонить звонок"""
        call_id = data['call_id']
        
        print(f"❌ Звонок отклонен: {call_id}")
        
        # Извлекаем звонящего
        parts = call_id.split('_')
        if len(parts) >= 2:
            caller = parts[0]
        else:
            return
        
        # Уведомляем звонящего
        if caller in self.server.clients:
            await self.server.clients[caller].send(json.dumps({
                'type': 'call_rejected',
                'call_id': call_id
            }))
    
    async def end_call(self, data):
        """Завершить звонок"""
        call_id = data['call_id']
        
        print(f"📞 Завершение звонка: {call_id}")
        
        # Если звонок активен
        if call_id in self.active_calls:
            call = self.active_calls[call_id]
            
            # Уведомляем обоих участников
            for user in [call['caller'], call['receiver']]:
                if user in self.server.clients:
                    try:
                        await self.server.clients[user].send(json.dumps({
                            'type': 'call_ended',
                            'call_id': call_id
                        }))
                    except Exception as e:
                        print(f"❌ Ошибка уведомления {user}: {e}")
            
            # Удаляем из активных звонков
            del self.active_calls[call_id]
            print(f"✅ Звонок завершен: {call_id}")
        else:
            print(f"⚠️ Звонок не найден: {call_id}")
    
    async def relay_video_frame(self, data):
        """Пересылка видео кадра между пользователями"""
        call_id = data['call_id']
        sender = data['from']
        frame_data = data['frame_data']
        source_type = data.get('source_type', 'camera')
        
        # Проверяем, активен ли звонок
        if call_id not in self.active_calls:
            print(f"⚠️ Попытка отправки видео в неактивный звонок: {call_id}")
            return
        
        call = self.active_calls[call_id]
        
        # Определяем получателя
        if sender == call['caller']:
            receiver = call['receiver']
        elif sender == call['receiver']:
            receiver = call['caller']
        else:
            print(f"❌ Отправитель {sender} не является участником звонка {call_id}")
            return
        
        # Отправляем видео получателю
        if receiver in self.server.clients:
            try:
                await self.server.clients[receiver].send(json.dumps({
                    'type': 'video_frame',
                    'call_id': call_id,
                    'from': sender,
                    'frame_data': frame_data,
                    'source_type': source_type
                }))
                # Логируем только каждый 30-й кадр, чтобы не засорять консоль
                if not hasattr(self, 'frame_counter'):
                    self.frame_counter = {}
                
                if call_id not in self.frame_counter:
                    self.frame_counter[call_id] = 0
                
                self.frame_counter[call_id] += 1
                
                if self.frame_counter[call_id] % 30 == 0:
                    print(f"📹 Передано кадров ({source_type}): {self.frame_counter[call_id]} | {sender} → {receiver}")
                
            except Exception as e:
                print(f"❌ Ошибка пересылки видео {sender} → {receiver}: {e}")
        else:
            print(f"⚠️ Получатель {receiver} не в сети")
    
    async def relay_audio_data(self, data):
        """Пересылка аудио данных между пользователями"""
        call_id = data['call_id']
        sender = data['from']
        audio_data = data['audio_data']
        
        # Проверяем, активен ли звонок
        if call_id not in self.active_calls:
            return
        
        call = self.active_calls[call_id]
        
        # Определяем получателя
        if sender == call['caller']:
            receiver = call['receiver']
        elif sender == call['receiver']:
            receiver = call['caller']
        else:
            return
        
        # Отправляем аудио получателю
        if receiver in self.server.clients:
            try:
                await self.server.clients[receiver].send(json.dumps({
                    'type': 'audio_data',
                    'call_id': call_id,
                    'from': sender,
                    'audio_data': audio_data
                }))
            except Exception as e:
                print(f"❌ Ошибка пересылки аудио: {e}")
    
    def get_active_calls_count(self):
        """Получить количество активных звонков"""
        return len(self.active_calls)
    
    def get_user_call(self, username):
        """Получить активный звонок пользователя"""
        for call_id, call in self.active_calls.items():
            if username in [call['caller'], call['receiver']]:
                return call_id
        return None
    
    async def cleanup_user_calls(self, username):
        """Очистить звонки пользователя при отключении"""
        calls_to_end = []
        
        # Находим все звонки пользователя
        for call_id, call in self.active_calls.items():
            if username in [call['caller'], call['receiver']]:
                calls_to_end.append(call_id)
        
        # Завершаем найденные звонки
        for call_id in calls_to_end:
            await self.end_call({'call_id': call_id})