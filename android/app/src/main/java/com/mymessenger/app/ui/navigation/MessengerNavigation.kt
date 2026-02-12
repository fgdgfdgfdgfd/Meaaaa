package com.mymessenger.app.ui.navigation

import androidx.compose.runtime.Composable
import androidx.navigation.compose.NavHost
import androidx.navigation.compose.composable
import androidx.navigation.compose.rememberNavController
import com.mymessenger.app.ui.screens.LoginScreen
import com.mymessenger.app.ui.screens.ChatsScreen

@Composable
fun MessengerNavigation() {
    val navController = rememberNavController()
    
    NavHost(
        navController = navController,
        startDestination = "login"
    ) {
        composable("login") {
            LoginScreen(
                onLoginSuccess = {
                    navController.navigate("chats") {
                        popUpTo("login") { inclusive = true }
                    }
                }
            )
        }
        
        composable("chats") {
            ChatsScreen(
                onLogout = {
                    navController.navigate("login") {
                        popUpTo("chats") { inclusive = true }
                    }
                }
            )
        }
    }
}

