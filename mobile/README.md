# FORMA Mobile

Мобильный клиент ИС фитнес-центра. Жалгасов Искандер, Ис24А1. Запуск, тесты и сборка APK описаны в [основном README](../README.md).

Flutter 3.50.1 / Dart 3.14. Семь Unit и два Widget tests прошли; браузерная сборка проверена. Android APK собран 09.12.2026 локально и в [GitHub Actions](https://github.com/iska07/applied-is-project-2026/actions/runs/48242526617), установлен на эмулятор Pixel 8. [Артефакт APK](https://github.com/iska07/applied-is-project-2026/actions/runs/48242526617/artifacts/16255332282).

`lib/api.dart` — HTTP-клиент, авторизация и валидаторы; `lib/main.dart` — приложение, вход и навигация; `lib/screens.dart` — обзор и списки; `lib/editor.dart` — формы CRUD. Токен хранится только в памяти, URL сервера — в SharedPreferences. Данные сохраняются в общей серверной SQLite.
