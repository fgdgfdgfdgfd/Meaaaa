package com.mymessenger.app.network

import android.util.Log
import kotlinx.coroutines.flow.MutableStateFlow
import kotlinx.coroutines.flow.StateFlow
import kotlinx.coroutines.flow.asStateFlow
import org.java_websocket.client.WebSocketClient
import org.java_websocket.handshake.ServerHandshake
import org.json.JSONObject
import java.net.URI

class MessengerWebSocketClient(
    private val serverUrl: String = "ws://10.0.2.2:8765" // Для эмулятора: 10.0.2.2 = localhost
) {
    private var webSocket: WebSocketClient? = null
    
    private val _connectionState = MutableStateFlow<ConnectionState>(ConnectionState.Disconnected)
    val connectionState: StateFlow<ConnectionState> = _connectionState.asStateFlow()
    
    private val _messages = MutableStateFlow<List<Message>>(emptyList())
    val messages: StateFlow<List<Message>> = _messages.asStateFlow()
    
    private val _friends = MutableStateFlow<List<String>>(emptyList())
    val friends: StateFlow<List<String>> = _friends.asStateFlow()
    
    fun connect() {
        if (webSocket?.isOpen == true) return
        
        try {
            val uri = URI(serverUrl)
            webSocket = object : WebSocketClient(uri) {
                override fun onOpen(handshakedata: ServerHandshake?) {
                    Log.d("WebSocket", "Подключено")
                    _connectionState.value = ConnectionState.Connected
                }
                
                override fun onMessage(message: String?) {
                    message?.let { handleMessage(it) }
                }
                
                override fun onClose(code: Int, reason: String?, remote: Boolean) {
                    Log.d("WebSocket", "Отключено: $reason")
                    _connectionState.value = ConnectionState.Disconnected
                }
                
                override fun onError(ex: Exception?) {
                    Log.e("WebSocket", "Ошибка", ex)
                    _connectionState.value = ConnectionState.Error(ex?.message ?: "Неизвестная ошибка")
                }
            }
            webSocket?.connect()
        } catch (e: Exception) {
            Log.e("WebSocket", "Ошибка подключения", e)
            _connectionState.value = ConnectionState.Error(e.message ?: "Ошибка подключения")
        }
    }
    
    fun disconnect() {
        webSocket?.close()
        webSocket = null
    }
    
    fun login(username: String, password: String) {
        sendMessage(JSONObject().apply {
            put("action", "login")
            put("username", username)
            put("password", password)
        }.toString())
    }
    
    fun register(username: String, password: String) {
        sendMessage(JSONObject().apply {
            put("action", "register")
            put("username", username)
            put("password", password)
        }.toString())
    }
    
    fun sendMessage(text: String, to: String) {
        sendMessage(JSONObject().apply {
            put("action", "send_message")
            put("from", getCurrentUsername())
            put("to", to)
            put("message", text)
            put("message_type", "text")
        }.toString())
    }
    
    fun getMessages(friend: String) {
        sendMessage(JSONObject().apply {
            put("action", "get_messages")
            put("username", getCurrentUsername())
            put("friend", friend)
        }.toString())
    }
    
    fun addFriend(friend: String) {
        sendMessage(JSONObject().apply {
            put("action", "add_friend")
            put("username", getCurrentUsername())
            put("friend", friend)
        }.toString())
    }
    
    private fun sendMessage(message: String) {
        if (webSocket?.isOpen == true) {
            webSocket?.send(message)
        } else {
            Log.e("WebSocket", "WebSocket не подключен")
        }
    }
    
    private fun handleMessage(message: String) {
        try {
            val json = JSONObject(message)
            val type = json.getString("type")
            
            when (type) {
                "login_success" -> {
                    val friends = json.getJSONArray("friends")
                    val friendsList = mutableListOf<String>()
                    for (i in 0 until friends.length()) {
                        friendsList.add(friends.getString(i))
                    }
                    _friends.value = friendsList
                    _connectionState.value = ConnectionState.LoggedIn(json.getString("username"))
                }
                "register_success" -> {
                    _connectionState.value = ConnectionState.Registered
                }
                "new_message" -> {
                    val msg = Message(
                        from = json.getString("from"),
                        text = json.getString("message"),
                        timestamp = json.optString("timestamp", "")
                    )
                    _messages.value = _messages.value + msg
                }
                "message_history" -> {
                    val messagesArray = json.getJSONArray("messages")
                    val messagesList = mutableListOf<Message>()
                    for (i in 0 until messagesArray.length()) {
                        val msg = messagesArray.getJSONObject(i)
                        messagesList.add(Message(
                            from = msg.getString("sender"),
                            text = msg.getString("message"),
                            timestamp = msg.optString("timestamp", "")
                        ))
                    }
                    _messages.value = messagesList
                }
                "error" -> {
                    Log.e("WebSocket", "Ошибка от сервера: ${json.getString("message")}")
                }
            }
        } catch (e: Exception) {
            Log.e("WebSocket", "Ошибка обработки сообщения", e)
        }
    }
    
    private var currentUsername: String? = null
    
    private fun getCurrentUsername(): String {
        return currentUsername ?: ""
    }
    
    fun setCurrentUsername(username: String) {
        currentUsername = username
    }
}

data class Message(
    val from: String,
    val text: String,
    val timestamp: String = ""
)

sealed class ConnectionState {
    object Disconnected : ConnectionState()
    object Connected : ConnectionState()
    object Registered : ConnectionState()
    data class LoggedIn(val username: String) : ConnectionState()
    data class Error(val message: String) : ConnectionState()
}

