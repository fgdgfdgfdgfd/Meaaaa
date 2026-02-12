# Инструкция по настройке Android приложения

## ✅ Что сделано

1. **Сервер обновлен**: 
   - `/web` - показывает меню выбора (скачать или веб-версия)
   - `/web/web/` - открывает веб-мессенджер

2. **Android проект создан**:
   - Полная структура Kotlin + Jetpack Compose
   - WebSocket клиент для подключения к серверу
   - Экран входа и список чатов
   - Навигация между экранами

3. **GitHub Actions настроен**:
   - Автоматическая сборка APK при пуше в main/master
   - APK будет доступен в Releases или как артефакт

## 🚀 Как использовать

### Локальная сборка APK

1. Откройте папку `android` в Android Studio
2. Дождитесь синхронизации Gradle
3. Выполните: `Build → Build Bundle(s) / APK(s) → Build APK(s)`
4. Или через терминал:
   ```bash
   cd android
   ./gradlew assembleRelease
   ```
5. APK будет в `android/app/build/outputs/apk/release/app-release-unsigned.apk`

### Автоматическая сборка через GitHub Actions

1. Загрузите код на GitHub
2. При пуше в `main` или `master` автоматически запустится сборка
3. APK будет доступен:
   - В разделе **Releases** (если настроен)
   - В разделе **Actions** → выберите workflow → **Artifacts**

### Подпись APK (опционально)

Для подписи APK добавьте секреты в GitHub:

1. Создайте keystore:
   ```bash
   keytool -genkey -v -keystore mymessenger.keystore -alias mymessenger -keyalg RSA -keysize 2048 -validity 10000
   ```

2. Конвертируйте в base64:
   ```bash
   # Windows PowerShell
   [Convert]::ToBase64String([IO.File]::ReadAllBytes("mymessenger.keystore"))
   
   # Linux/Mac
   base64 -i mymessenger.keystore
   ```

3. Добавьте секреты в GitHub: Settings → Secrets and variables → Actions:
   - `KEYSTORE_BASE64` - результат base64
   - `KEYSTORE_PASSWORD` - пароль keystore
   - `KEY_PASSWORD` - пароль ключа (обычно тот же)
   - `KEY_ALIAS` - `mymessenger`

## 📱 Настройка для реального устройства

В файле `android/app/src/main/java/com/mymessenger/app/network/WebSocketClient.kt` измените:

```kotlin
private val serverUrl: String = "ws://ВАШ_IP:8765"
```

Где `ВАШ_IP` - IP адрес вашего сервера (не localhost!).

## 📂 Структура файлов

```
messenger/
├── server/
│   └── server.py (обновлен - правильная маршрутизация)
├── web/
│   ├── index.html (меню выбора)
│   └── web/ (веб-мессенджер)
├── android/ (новый Android проект)
│   ├── app/
│   │   └── src/main/java/com/mymessenger/app/
│   │       ├── MainActivity.kt
│   │       ├── network/WebSocketClient.kt
│   │       └── ui/ (экраны и навигация)
│   └── build.gradle.kts
└── .github/workflows/
    └── android-build.yml (автоматическая сборка)
```

## 🎯 Следующие шаги

1. Протестируйте Android приложение на эмуляторе/устройстве
2. Настройте подпись APK (если нужно)
3. Загрузите код на GitHub
4. Проверьте, что GitHub Actions собирает APK
5. Распространяйте APK через Releases или прямую ссылку

## ⚠️ Важно

- Для эмулятора используйте `ws://10.0.2.2:8765`
- Для реального устройства используйте IP адрес сервера
- Убедитесь, что сервер доступен по сети
- Android требует разрешение INTERNET (уже добавлено в манифест)

