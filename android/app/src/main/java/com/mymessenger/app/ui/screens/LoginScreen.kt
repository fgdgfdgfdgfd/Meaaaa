package com.mymessenger.app.ui.screens

import androidx.compose.foundation.layout.*
import androidx.compose.material3.*
import androidx.compose.runtime.*
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.unit.dp
import com.mymessenger.app.network.MessengerWebSocketClient
import com.mymessenger.app.network.ConnectionState

@Composable
fun LoginScreen(
    onLoginSuccess: () -> Unit,
    webSocketClient: MessengerWebSocketClient = remember { MessengerWebSocketClient() }
) {
    var username by remember { mutableStateOf("") }
    var password by remember { mutableStateOf("") }
    var isRegistering by remember { mutableStateOf(false) }
    var errorMessage by remember { mutableStateOf<String?>(null) }
    
    val connectionState by webSocketClient.connectionState.collectAsState()
    
    LaunchedEffect(connectionState) {
        when (connectionState) {
            is ConnectionState.LoggedIn -> {
                webSocketClient.setCurrentUsername((connectionState as ConnectionState.LoggedIn).username)
                onLoginSuccess()
            }
            is ConnectionState.Error -> {
                errorMessage = (connectionState as ConnectionState.Error).message
            }
            else -> {}
        }
    }
    
    LaunchedEffect(Unit) {
        webSocketClient.connect()
    }
    
    Column(
        modifier = Modifier
            .fillMaxSize()
            .padding(24.dp),
        horizontalAlignment = Alignment.CenterHorizontally,
        verticalArrangement = Arrangement.Center
    ) {
        Text(
            text = "MyMessenger",
            style = MaterialTheme.typography.headlineLarge
        )
        
        Spacer(modifier = Modifier.height(32.dp))
        
        OutlinedTextField(
            value = username,
            onValueChange = { username = it },
            label = { Text("Имя пользователя") },
            modifier = Modifier.fillMaxWidth()
        )
        
        Spacer(modifier = Modifier.height(16.dp))
        
        OutlinedTextField(
            value = password,
            onValueChange = { password = it },
            label = { Text("Пароль") },
            modifier = Modifier.fillMaxWidth(),
            visualTransformation = PasswordVisualTransformation()
        )
        
        errorMessage?.let {
            Spacer(modifier = Modifier.height(16.dp))
            Text(
                text = it,
                color = MaterialTheme.colorScheme.error,
                style = MaterialTheme.typography.bodySmall
            )
        }
        
        Spacer(modifier = Modifier.height(24.dp))
        
        Button(
            onClick = {
                errorMessage = null
                if (isRegistering) {
                    webSocketClient.register(username, password)
                } else {
                    webSocketClient.login(username, password)
                }
            },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (isRegistering) "Зарегистрироваться" else "Войти")
        }
        
        TextButton(
            onClick = { isRegistering = !isRegistering },
            modifier = Modifier.fillMaxWidth()
        ) {
            Text(if (isRegistering) "Уже есть аккаунт? Войти" else "Нет аккаунта? Зарегистрироваться")
        }
    }
}

