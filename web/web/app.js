// Глобальные переменные
let ws = null;
let currentUser = null;
let currentChat = null;
let friends = [];
let messages = {};
let activeCall = null;
let localStream = null;

// WebSocket подключение
function connectWebSocket() {
    return new Promise((resolve, reject) => {
        ws = new WebSocket('ws://localhost:8765');
        
        ws.onopen = () => {
            console.log('✅ WebSocket подключен');
            resolve();
        };
        
        ws.onmessage = (event) => {
            handleMessage(JSON.parse(event.data));
        };
        
        ws.onerror = (error) => {
            console.error('❌ WebSocket ошибка:', error);
            showNotification('Ошибка подключения к серверу', 'error');
            reject(error);
        };
        
        ws.onclose = () => {
            console.log('⚠️ WebSocket отключен');
            showNotification('Соединение с сервером потеряно', 'error');
            setTimeout(() => {
                if (currentUser) {
                    connectWebSocket();
                }
            }, 3000);
        };
    });
}

// Обработка входящих сообщений
function handleMessage(data) {
    console.log('📨 Получено:', data.type);
    
    switch(data.type) {
        case 'login_success':
            currentUser = data.username;
            friends = data.friends || [];
            showMainScreen();
            loadFriends();
            showNotification('Вход выполнен успешно!', 'success');
            break;
        
        case 'register_success':
            showNotification('Регистрация успешна! Теперь войдите.', 'success');
            showLogin();
            break;
        
        case 'friend_added':
            if (!friends.includes(data.friend)) {
                friends.push(data.friend);
                addChatItem(data.friend);
            }
            showNotification(data.message, 'success');
            break;
        
        case 'new_message':
            handleNewMessage(data);
            break;
        
        case 'message_history':
            displayMessages(data.messages);
            break;
        
        case 'user_status':
            updateUserStatus(data.username, data.status);
            break;
        
        case 'incoming_call':
            showIncomingCall(data.from, data.call_type, data.call_id);
            break;
        
        case 'call_accepted':
            onCallAccepted(data.call_id);
            break;
        
        case 'call_rejected':
            showNotification('Звонок отклонен', 'info');
            closeModal('callModal');
            break;
        
        case 'call_ended':
            endCall();
            break;
        
        case 'video_frame':
            displayRemoteVideo(data.frame_data, data.source_type);
            break;
        
        case 'bot_list':
            showNotification(`Ваши боты: ${data.bots.join(', ') || 'нет'}`, 'info');
            break;
        
        case 'bot_created':
            showNotification(`Бот ${data.bot_name} создан!`, 'success');
            break;
        
        case 'error':
            showNotification(data.message, 'error');
            break;
    }
}

// Отправка сообщения на сервер
function sendToServer(data) {
    if (ws && ws.readyState === WebSocket.OPEN) {
        ws.send(JSON.stringify(data));
    } else {
        showNotification('Нет подключения к серверу', 'error');
    }
}

// === ЭКРАНЫ ===

function showLogin() {
    document.getElementById('registerScreen').classList.remove('active');
    document.getElementById('mainScreen').classList.remove('active');
    document.getElementById('loginScreen').classList.add('active');
}

function showRegister() {
    document.getElementById('loginScreen').classList.remove('active');
    document.getElementById('registerScreen').classList.add('active');
}

function showMainScreen() {
    document.getElementById('loginScreen').classList.remove('active');
    document.getElementById('registerScreen').classList.remove('active');
    document.getElementById('mainScreen').classList.add('active');
    
    document.getElementById('currentUsername').textContent = currentUser;
    document.getElementById('userAvatarText').textContent = currentUser[0].toUpperCase();
}

// === АУТЕНТИФИКАЦИЯ ===

async function login() {
    const username = document.getElementById('loginUsername').value.trim();
    const password = document.getElementById('loginPassword').value.trim();
    
    if (!username || !password) {
        showNotification('Заполните все поля!', 'error');
        return;
    }
    
    try {
        await connectWebSocket();
        
        sendToServer({
            action: 'login',
            username: username,
            password: password
        });
    } catch (error) {
        showNotification('Не удалось подключиться к серверу', 'error');
    }
}

async function register() {
    const username = document.getElementById('registerUsername').value.trim();
    const password = document.getElementById('registerPassword').value.trim();
    
    if (!username || !password) {
        showNotification('Заполните все поля!', 'error');
        return;
    }
    
    if (username.length < 3) {
        showNotification('Имя пользователя должно быть не менее 3 символов!', 'error');
        return;
    }
    
    if (password.length < 4) {
        showNotification('Пароль должен быть не менее 4 символов!', 'error');
        return;
    }
    
    try {
        await connectWebSocket();
        
        sendToServer({
            action: 'register',
            username: username,
            password: password
        });
    } catch (error) {
        showNotification('Не удалось подключиться к серверу', 'error');
    }
}

function logout() {
    currentUser = null;
    friends = [];
    messages = {};
    if (ws) {
        ws.close();
    }
    showLogin();
    showNotification('Вы вышли из системы', 'info');
}

// === ДРУЗЬЯ И ЧАТЫ ===

function loadFriends() {
    const chatsList = document.getElementById('chatsList');
    chatsList.innerHTML = '';
    
    friends.forEach(friend => {
        addChatItem(friend);
    });
}

function addChatItem(friendName) {
    const chatsList = document.getElementById('chatsList');
    
    const chatItem = document.createElement('div');
    chatItem.className = 'chat-item';
    chatItem.onclick = () => openChat(friendName);
    
    chatItem.innerHTML = `
        <div class="avatar">
            <span>${friendName[0].toUpperCase()}</span>
        </div>
        <div class="chat-item-info">
            <div class="chat-item-name">${friendName}</div>
            <div class="chat-item-message">Нажмите для открытия чата</div>
        </div>
        <div class="chat-item-meta">
            <div class="chat-item-time"></div>
        </div>
    `;
    
    chatsList.appendChild(chatItem);
}

function openChat(friendName) {
    currentChat = friendName;
    
    document.querySelectorAll('.chat-item').forEach(item => {
        item.classList.remove('active');
    });
    
    event.currentTarget.classList.add('active');
    
    document.getElementById('emptyChat').style.display = 'none';
    document.getElementById('activeChat').style.display = 'flex';
    
    document.getElementById('chatName').textContent = friendName;
    document.getElementById('chatAvatarText').textContent = friendName[0].toUpperCase();
    
    sendToServer({
        action: 'get_messages',
        username: currentUser,
        friend: friendName
    });
}

function searchChats() {
    const searchText = document.getElementById('searchInput').value.toLowerCase();
    const chatItems = document.querySelectorAll('.chat-item');
    
    chatItems.forEach(item => {
        const name = item.querySelector('.chat-item-name').textContent.toLowerCase();
        if (name.includes(searchText)) {
            item.style.display = 'flex';
        } else {
            item.style.display = 'none';
        }
    });
}

// === СООБЩЕНИЯ ===

function sendMessage() {
    const input = document.getElementById('messageInput');
    const message = input.value.trim();
    
    if (!message || !currentChat) return;
    
    sendToServer({
        action: 'send_message',
        from: currentUser,
        to: currentChat,
        message: message,
        message_type: 'text'
    });
    
    addMessageToChat(currentUser, message, 'text', true);
    
    input.value = '';
    autoResizeTextarea(input);
}

function handleNewMessage(data) {
    if (data.from === currentChat) {
        addMessageToChat(data.from, data.message, data.message_type, false);
    }
    
    updateChatPreview(data.from, data.message);
}

function addMessageToChat(from, text, type, isOutgoing) {
    const container = document.getElementById('messagesContainer');
    
    const messageDiv = document.createElement('div');
    messageDiv.className = `message ${isOutgoing ? 'outgoing' : 'incoming'}`;
    
    const avatar = document.createElement('div');
    avatar.className = 'avatar';
    avatar.innerHTML = `<span>${from[0].toUpperCase()}</span>`;
    
    const content = document.createElement('div');
    content.className = 'message-content';
    
    const messageText = document.createElement('div');
    messageText.className = 'message-text';
    messageText.textContent = text;
    
    const messageTime = document.createElement('div');
    messageTime.className = 'message-time';
    messageTime.textContent = new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
    
    content.appendChild(messageText);
    content.appendChild(messageTime);
    
    messageDiv.appendChild(avatar);
    messageDiv.appendChild(content);
    
    container.appendChild(messageDiv);
    container.scrollTop = container.scrollHeight;
}

function displayMessages(messageList) {
    const container = document.getElementById('messagesContainer');
    container.innerHTML = '';
    
    messageList.forEach(msg => {
        const isOutgoing = msg.from === currentUser;
        addMessageToChat(msg.from, msg.message, msg.type, isOutgoing);
    });
}

function updateChatPreview(friendName, message) {
    const chatItems = document.querySelectorAll('.chat-item');
    chatItems.forEach(item => {
        const name = item.querySelector('.chat-item-name').textContent;
        if (name === friendName) {
            item.querySelector('.chat-item-message').textContent = message.substring(0, 30) + '...';
            item.querySelector('.chat-item-time').textContent = new Date().toLocaleTimeString('ru-RU', { hour: '2-digit', minute: '2-digit' });
        }
    });
}

function handleMessageKeydown(event) {
    if (event.key === 'Enter' && !event.shiftKey) {
        event.preventDefault();
        sendMessage();
    }
}

function autoResizeTextarea(textarea) {
    textarea.style.height = 'auto';
    textarea.style.height = Math.min(textarea.scrollHeight, 150) + 'px';
}

// === ФАЙЛЫ ===

function attachFile() {
    document.getElementById('fileInput').click();
}

function handleFileSelect(event) {
    const file = event.target.files[0];
    if (!file) return;
    
    if (file.size > 5 * 1024 * 1024) {
        showNotification('Файл слишком большой! Максимум 5MB', 'error');
        return;
    }
    
    const reader = new FileReader();
    reader.onload = (e) => {
        const base64Data = e.target.result.split(',')[1];
        
        sendToServer({
            action: 'upload_file',
            from: currentUser,
            filename: file.name,
            file_data: base64Data
        });
        
        showNotification('Файл отправляется...', 'info');
    };
    
    reader.readAsDataURL(file);
}

// === ЗВОНКИ ===

function startCall() {
    if (!currentChat) {
        showNotification('Выберите контакт!', 'error');
        return;
    }
    
    const callId = `${currentUser}_${currentChat}_call`;
    
    sendToServer({
        action: 'initiate_call',
        from: currentUser,
        to: currentChat,
        call_type: 'audio'
    });
    
    showCallModal(currentChat, 'audio', callId, true);
}

function startVideoCall() {
    if (!currentChat) {
        showNotification('Выберите контакт!', 'error');
        return;
    }
    
    const callId = `${currentUser}_${currentChat}_video`;
    
    sendToServer({
        action: 'initiate_call',
        from: currentUser,
        to: currentChat,
        call_type: 'video'
    });
    
    showCallModal(currentChat, 'video', callId, true);
}

function showCallModal(userName, callType, callId, isCaller) {
    activeCall = { userName, callType, callId, isCaller };
    
    document.getElementById('callTitle').textContent = isCaller ? 'Исходящий звонок...' : 'Входящий звонок';
    document.getElementById('callUserName').textContent = userName;
    document.getElementById('callUserAvatar').textContent = userName[0].toUpperCase();
    document.getElementById('callStatus').textContent = isCaller ? 'Ожидание ответа...' : 'Звонит...';
    
    if (callType === 'video') {
        document.getElementById('camBtn').style.display = 'inline-block';
        document.getElementById('screenBtn').style.display = 'inline-block';
    }
    
    openModal('callModal');
}

function showIncomingCall(from, callType, callId) {
    const accept = confirm(`${from} звонит вам. Принять?`);
    
    if (accept) {
        sendToServer({
            action: 'answer_call',
            call_id: callId,
            username: currentUser
        });
        
        showCallModal(from, callType, callId, false);
    } else {
        sendToServer({
            action: 'reject_call',
            call_id: callId
        });
    }
}

function onCallAccepted(callId) {
    document.getElementById('callStatus').textContent = 'Соединено';
    document.getElementById('videoContainer').style.display = 'block';
    showNotification('Звонок принят!', 'success');
}

function toggleMic() {
    const btn = document.getElementById('micBtn');
    btn.classList.toggle('active');
    showNotification(btn.classList.contains('active') ? 'Микрофон включен' : 'Микрофон выключен', 'info');
}

function toggleCamera() {
    const btn = document.getElementById('camBtn');
    btn.classList.toggle('active');
    
    if (btn.classList.contains('active')) {
        startCameraStream();
    } else {
        stopCameraStream();
    }
}

function toggleScreen() {
    const btn = document.getElementById('screenBtn');
    btn.classList.toggle('active');
    
    if (btn.classList.contains('active')) {
        startScreenShare();
    } else {
        stopScreenShare();
    }
}

async function startCameraStream() {
    try {
        localStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
        
        document.getElementById('videoContainer').style.display = 'block';
        
        const localVideo = document.createElement('video');
        localVideo.srcObject = localStream;
        localVideo.autoplay = true;
        localVideo.muted = true;
        localVideo.style.display = 'none';
        document.body.appendChild(localVideo);
        
        // Отправка кадров каждые 100ms
        setInterval(() => {
            if (localStream && activeCall) {
                captureAndSendFrame(localVideo, 'camera');
            }
        }, 100);
        
        showNotification('Камера включена', 'success');
    } catch (error) {
        console.error('Ошибка камеры:', error);
        showNotification('Не удалось получить доступ к камере', 'error');
    }
}

function stopCameraStream() {
    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
        localStream = null;
    }
    showNotification('Камера выключена', 'info');
}

async function startScreenShare() {
    try {
        localStream = await navigator.mediaDevices.getDisplayMedia({ video: true });
        
        document.getElementById('videoContainer').style.display = 'block';
        
        const localVideo = document.createElement('video');
        localVideo.srcObject = localStream;
        localVideo.autoplay = true;
        localVideo.muted = true;
        localVideo.style.display = 'none';
        document.body.appendChild(localVideo);
        
        setInterval(() => {
            if (localStream && activeCall) {
                captureAndSendFrame(localVideo, 'screen');
            }
        }, 100);
        
        showNotification('Демонстрация экрана включена', 'success');
    } catch (error) {
        console.error('Ошибка демонстрации экрана:', error);
        showNotification('Не удалось начать демонстрацию экрана', 'error');
    }
}

function stopScreenShare() {
    if (localStream) {
        localStream.getTracks().forEach(track => track.stop());
        localStream = null;
    }
    showNotification('Демонстрация экрана выключена', 'info');
}

function captureAndSendFrame(video, sourceType) {
    const localCanvas = document.getElementById('localCanvas');
    const ctx = localCanvas.getContext('2d');
    
    localCanvas.width = video.videoWidth || 640;
    localCanvas.height = video.videoHeight || 480;
    ctx.drawImage(video, 0, 0, localCanvas.width, localCanvas.height);
    
    localCanvas.toBlob((blob) => {
        if (blob) {
            const reader = new FileReader();
            reader.onload = () => {
                const base64Data = reader.result.split(',')[1];
                
                sendToServer({
                    action: 'send_video_frame',
                    call_id: activeCall.callId,
                    from: currentUser,
                    frame_data: base64Data,
                    source_type: sourceType
                });
            };
            reader.readAsDataURL(blob);
        }
    }, 'image/jpeg', 0.6);
}

function displayRemoteVideo(frameData, sourceType) {
    const remoteCanvas = document.getElementById('remoteCanvas');
    const ctx = remoteCanvas.getContext('2d');
    
    const img = new Image();
    img.onload = () => {
        remoteCanvas.width = img.width;
        remoteCanvas.height = img.height;
        ctx.drawImage(img, 0, 0);
        
        console.log(`📹 Получен ${sourceType} кадр: ${img.width}x${img.height}`);
    };
    img.src = 'data:image/jpeg;base64,' + frameData;
}

function endCall() {
    if (activeCall) {
        sendToServer({
            action: 'end_call',
            call_id: activeCall.callId
        });
    }
    
    stopCameraStream();
    stopScreenShare();
    
    activeCall = null;
    document.getElementById('videoContainer').style.display = 'none';
    closeModal('callModal');
    showNotification('Звонок завершен', 'info');
}

// === МОДАЛЬНЫЕ ОКНА ===

function showAddFriendDialog() {
    openModal('addFriendModal');
}

function addFriend() {
    const friendName = document.getElementById('friendUsername').value.trim();
    
    if (!friendName) {
        showNotification('Введите имя пользователя!', 'error');
        return;
    }
    
    sendToServer({
        action: 'add_friend',
        username: currentUser,
        friend: friendName
    });
    
    closeModal('addFriendModal');
    document.getElementById('friendUsername').value = '';
}

function showCreateBotDialog() {
    openModal('createBotModal');
}

function createBot() {
    const botName = document.getElementById('botName').value.trim();
    const botCode = document.getElementById('botCode').value;
    
    if (!botName) {
        showNotification('Введите имя бота!', 'error');
        return;
    }
    
    sendToServer({
        action: 'create_bot',
        username: currentUser,
        bot_name: botName,
        code: botCode
    });
    
    closeModal('createBotModal');
}

function openModal(modalId) {
    document.getElementById(modalId).classList.add('active');
}

function closeModal(modalId) {
    document.getElementById(modalId).classList.remove('active');
}

// === УТИЛИТЫ ===

function showNotification(message, type = 'info') {
    const container = document.getElementById('notifications');
    
    const notification = document.createElement('div');
    notification.className = `notification ${type}`;
    notification.textContent = message;
    
    container.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

function toggleChatInfo() {
    const panel = document.getElementById('infoPanel');
    if (panel.style.display === 'none' || !panel.style.display) {
        panel.style.display = 'flex';
        
        document.getElementById('infoChatName').textContent = currentChat;
        document.getElementById('infoChatAvatar').textContent = currentChat[0].toUpperCase();
    } else {
        panel.style.display = 'none';
    }
}

function updateUserStatus(username, status) {
    console.log(`${username} is ${status}`);
}

function showSettings() {
    showNotification('Настройки в разработке', 'info');
}

// Инициализация
document.addEventListener('DOMContentLoaded', () => {
    console.log('✅ MyMessenger Web готов к работе!');
});