package com.mymessenger.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mymessenger.app.network.MessengerWebSocketClient

@Composable
fun ChatsScreen(
    onLogout: () -> Unit,
    webSocketClient: MessengerWebSocketClient = remember { MessengerWebSocketClient() }
) {
    val friends by webSocketClient.friends.collectAsState()
    
    Column(
        modifier = Modifier.fillMaxSize()
    ) {
        TopAppBar(
            title = { Text("MyMessenger") },
            actions = {
                TextButton(onClick = onLogout) {
                    Text("Выход")
                }
            }
        )
        
        if (friends.isEmpty()) {
            Box(
                modifier = Modifier.fillMaxSize(),
                contentAlignment = Alignment.Center
            ) {
                Text("Нет чатов. Добавьте друга!")
            }
        } else {
            LazyColumn(
                modifier = Modifier.fillMaxSize(),
                contentPadding = PaddingValues(16.dp),
                verticalArrangement = Arrangement.spacedBy(8.dp)
            ) {
                items(friends) { friend ->
                    Card(
                        modifier = Modifier.fillMaxWidth(),
                        onClick = { /* Открыть чат */ }
                    ) {
                        Text(
                            text = friend,
                            modifier = Modifier.padding(16.dp)
                        )
                    }
                }
            }
        }
    }
}

