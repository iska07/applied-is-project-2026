# FORMA — информационная система фитнес-центра

**Жалгасов Искандер · Ис24А1**

Учебный проект по лабораторным 1–11: FastAPI + SQLite + Streamlit + Flutter.

![Обзор](docs/screenshots/web-overview.png)

Клиенты, тренеры, абонементы и персональные тренировки: CRUD, поиск, сортировка, роли admin/viewer, запрет пересечений расписания и проверка действующего абонемента. Все демонстрационные данные вымышлены. Стоимость в целых тенге; время интерфейса UTC+5, API возвращает UTC.

## Быстрый запуск

Требуется Python 3.13. В Windows дважды нажмите **START_FORMA.cmd**: серверы запустятся, приложение откроется в обычном браузере. Повторный запуск использует уже работающие процессы проекта.

Ручной запуск из корня репозитория:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -c requirements-lock.txt -r requirements-dev.txt
.\.venv\Scripts\python.exe scripts/bootstrap.py
.\.venv\Scripts\python.exe -m app.seed
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Во втором терминале:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app/frontend/ui.py --server.address 127.0.0.1
```

[Веб-приложение](http://localhost:8501) · [Swagger](http://localhost:8000/docs)

Логин `admin`, пароль — `ADMIN_PASSWORD` из локального `.env`. Для просмотра: `viewer` / `VIEWER_PASSWORD`. `bootstrap.py` создаёт случайные пароли и не перезаписывает существующий файл. `.env` не коммитить. Повторный `seed` не сбрасывает пароли и не дублирует данные. На Linux/macOS используйте `.venv/bin/python`.

Для запуска обоих серверов есть `scripts/start.ps1`. Журналы и PID сохраняются в `artifacts/`.

## Docker Compose

После создания `.env`, при установленном Docker Engine / Desktop с Compose v2:

```sh
docker compose up --build --wait
docker compose down
```

Те же порты 8000 и 8501. Frontend обращается к `http://backend:8000`. База сохраняется в томе `fitness-data`. Не используйте `down -v` для обычной остановки: это удалит базу. Контейнеры работают без root, порты опубликованы только на localhost.

## Flutter / Android

Flutter **3.50.1**, Dart **3.14**, JDK 21 и Android SDK. Версии пакетов зафиксированы в `mobile/pubspec.lock`; Material-компоненты этой версии Flutter поставляются пакетом `material_ui`.

```sh
cd mobile
flutter pub get
flutter analyze
flutter test
flutter run
flutter build apk --debug
```

APK: `mobile/build/app/outputs/flutter-apk/app-debug.apk`. На эмуляторе API: `http://10.0.2.2:8000`. Адрес меняется на экране входа. Для телефона через USB: `adb reverse tcp:8000 tcp:8000`, затем адрес `http://127.0.0.1:8000`. Debug допускает HTTP локального сервера; release требует HTTPS и собственную подпись. Сохраняется только URL сервера, токен находится в памяти.

Браузерный предпросмотр той же кодовой базы:

```sh
flutter build web --dart-define=API_URL=http://localhost:8000
python -m http.server 8080 --bind 127.0.0.1 --directory build/web
```

[Мобильный интерфейс](http://localhost:8080). `CORS_ORIGINS` по умолчанию разрешает localhost и 127.0.0.1 на порту 8080.

## Проверки и материалы

```powershell
New-Item -ItemType Directory -Force artifacts
.\.venv\Scripts\python.exe -m pytest -q --basetemp=artifacts/pytest --junitxml=artifacts/pytest.xml --cov=app
.\.venv\Scripts\python.exe -m bandit -r app
.\.venv\Scripts\python.exe scripts/run_load_tests.py
```

Нагрузка: 5 пользователей × 60 с, 20 × 120 с, 50 × 180 с и 100 × 180 с. Отдельная тестовая БД и порт 8001; результаты в `artifacts/load/`. Порт 8001 должен быть свободен.

**GitHub Actions успешно выполнен 09.12.2026:** [сервер, Docker и Android](https://github.com/iska07/applied-is-project-2026/actions/runs/48242526617). Контейнеры проверены на Ubuntu, включая сохранение данных после перезапуска. [Скачать APK из артефакта](https://github.com/iska07/applied-is-project-2026/actions/runs/48242526617/artifacts/16255332282) (требуется вход в GitHub). Для лабораторной 8 сохранены [красный запуск](https://github.com/iska07/applied-is-project-2026/actions/runs/48242759577) и [зелёный запуск после исправления](https://github.com/iska07/applied-is-project-2026/actions/runs/48242908167) в отдельной ветке `lab8/ci-red-green`.

Фактически выполнены: 36 pytest cases, 7 Unit + 2 Widget tests Flutter, `flutter analyze`, Bandit и четыре этапа Locust (25.11.2026, 0 ошибок). Flutter Web проверен в браузере. Android APK собран локально и в CI, установлен на эмулятор Pixel 8. Проверки Android и исходные результаты сохранены в `docs/evidence/`. В Figma готовы шесть экранов и 17 переходов.

- [Лабораторные 1–11 и архитектура](docs/labs.md)
- [Тестовые сценарии, результаты и дефекты](docs/testing.md)
- [Сценарий защиты на 5–7 минут](docs/defense.md)
- [PDF-отчёт с титульным листом и скриншотами](output/pdf/FORMA_report_Zhalgasov_IS24A1.pdf)
- [Редактируемый отчёт Word](output/docx/FORMA_report_Zhalgasov_IS24A1.docx)
- [Интерактивный прототип Figma](https://www.figma.com/proto/59mER2P5pfqkTTZyqqp8Lb?node-id=5-2631&starting-point-node-id=5%3A2631)
- [Исходные результаты проверок](docs/evidence/)

## API и ограничения

Для `/clients`, `/trainers`, `/memberships`, `/sessions`: GET списка/ID, POST, PUT, PATCH, DELETE. Параметры списков: `q`, `order`, `offset`, `limit`; связанные списки поддерживают `client_id` и `trainer_id`. Авторизация: POST `/auth/login`, затем Bearer-токен. Дополнительно: `/auth/me`, `/auth/logout`, `/auth/password`, `/stats`, `/health`.

В Swagger выполните `/auth/login`, скопируйте `access_token` в **Authorize**. Ошибки: 401 — вход, 403 — права, 404 — запись, 409 — конфликт, 422 — формат данных, 429 — блокировка входа.

SQLite включает внешние ключи и WAL; операции записи сериализуются через `BEGIN IMMEDIATE`. Поиск Unicode и сортировка выполняются в памяти — для больших объёмов нужны индексируемые запросы и PostgreSQL. Локальный тест чтения не доказывает промышленную производительность. Перед публичным размещением нужны HTTPS, сетевой rate limit, резервное копирование, миграции и управление пользователями. Сумма стоимости абонементов не является выручкой.

История коммитов сохраняет реальные даты. Требование методички о работе в разные недели нельзя выполнить задним числом без искажения истории.

## 1. Описание проекта

Информационная система фитнес-центра предназначена для автоматизации учета клиентов, абонементов, тренеров и тренировок.

Система позволяет хранить информацию о клиентах, регистрировать абонементы, вести учет тренеров и записывать клиентов на тренировки.

## 2. ER-диаграмма базы данных

![ER-диаграмма](Fitness_Center_ER.png)

### Основные таблицы

- Clients — информация о клиентах.
- Memberships — абонементы клиентов.
- Trainers — информация о тренерах.
- Sessions — записи на тренировки.

### Связи между таблицами

- Clients → Memberships (1:N)
- Clients → Sessions (1:N)
- Trainers → Sessions (1:N)

## 3. Используемые технологии

- Python
- FastAPI
- Uvicorn
- SQLModel
- Streamlit
- GitHub
- Mermaid / draw.io

## 4. Структура проекта

- app/database — работа с базой данных.
- app/routers — API-маршруты.
- app/frontend — пользовательский интерфейс.
- app/main.py — точка входа FastAPI.
- requirements.txt — зависимости Python.

Точные версии Python-зависимостей: `requirements-lock.txt`. Мобильный код: `mobile/lib`, Unit/Widget tests: `mobile/test`. Серверные тесты: `tests`.

## Пересборка отчёта

Установите `python-docx`, затем выполните `python scripts/build_report.py`. Скрипт формирует Word из `docs/evidence/completion.json`, JUnit XML и сохранённых снимков. Если LibreOffice доступен в PATH, он экспортирует тот же документ в PDF; иначе укажите `--libreoffice "путь/к/soffice.exe"`. Перед сдачей проверьте страницы экспортированного PDF. Проверки проекта запускаются отдельно: генератор отчёта сам их не выполняет.
