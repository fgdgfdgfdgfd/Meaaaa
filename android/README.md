# MyMessenger Android App

Android приложение для MyMessenger, созданное с использованием Kotlin и Jetpack Compose.

## Требования

- Android Studio Hedgehog или новее
- JDK 17
- Android SDK 24+ (минимум), 34 (целевой)

## Настройка

1. Клонируйте репозиторий
2. Откройте папку `android` в Android Studio
3. Дождитесь синхронизации Gradle
4. Запустите приложение на эмуляторе или устройстве

## Настройка сервера

По умолчанию приложение подключается к `ws://10.0.2.2:8765` (для эмулятора).
Для реального устройства измените URL в `WebSocketClient.kt` на IP адрес вашего сервера.

## Сборка APK

### Локально

```bash
cd android
./gradlew assembleRelease
```

APK будет в `app/build/outputs/apk/release/app-release-unsigned.apk`

### Через GitHub Actions

При пуше в `main`/`master` автоматически запускается сборка APK через GitHub Actions.
APK будет доступен в разделе Releases или как артефакт workflow.

## Подпись APK

Для подписи APK создайте keystore и добавьте секреты в GitHub:

1. Создайте keystore:
```bash
keytool -genkey -v -keystore mymessenger.keystore -alias mymessenger -keyalg RSA -keysize 2048 -validity 10000
```

2. Добавьте секреты в GitHub Settings → Secrets:
   - `KEYSTORE_BASE64` - base64 содержимое keystore файла
   - `KEYSTORE_PASSWORD` - пароль keystore
   - `KEY_PASSWORD` - пароль ключа
   - `KEY_ALIAS` - алиас ключа (обычно `mymessenger`)

## Структура проекта

```
android/
├── app/
│   ├── src/main/
│   │   ├── java/com/mymessenger/app/
│   │   │   ├── MainActivity.kt
│   │   │   ├── network/
│   │   │   │   └── WebSocketClient.kt
│   │   │   └── ui/
│   │   │       ├── screens/
│   │   │       ├── navigation/
│   │   │       └── theme/
│   │   └── res/
│   └── build.gradle.kts
├── build.gradle.kts
└── settings.gradle.kts
```

## Функции

- ✅ Вход и регистрация
- ✅ Список друзей
- ✅ Отправка и получение сообщений
- ✅ WebSocket подключение
- 🔄 В разработке: чаты, файлы, звонки

