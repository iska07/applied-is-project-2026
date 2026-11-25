"""Build the Russian lab report from real screenshots and saved test evidence.

Requires reportlab and Pillow. Run from any directory; fonts default to Windows Arial.
"""
from pathlib import Path
import json
import shutil
import os

from PIL import Image as PILImage, ImageDraw, ImageFont
from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, PageBreak, Table, TableStyle, Image

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/pdf'
EVIDENCE = ROOT / 'docs/evidence'
OUT.mkdir(parents=True, exist_ok=True)
EVIDENCE.mkdir(parents=True, exist_ok=True)
for source in [ROOT / 'artifacts/load/results.json', ROOT / 'artifacts/pytest.xml', ROOT / 'artifacts/bandit.json']:
    if source.exists():
        shutil.copy2(source, EVIDENCE / source.name)
for source in (ROOT / 'artifacts/load').glob('*_stats.csv'):
    lines = [line for line in source.read_text(encoding='utf-8-sig').splitlines() if line]
    (EVIDENCE / source.name).write_text('\n'.join(lines) + '\n', encoding='utf-8', newline='\n')

font_dir = Path(os.environ.get('FORMA_FONT_DIR', 'C:/Windows/Fonts'))
pdfmetrics.registerFont(TTFont('Arial', str(font_dir / 'arial.ttf')))
pdfmetrics.registerFont(TTFont('Arial-Bold', str(font_dir / 'arialbd.ttf')))
pdfmetrics.registerFontFamily('Arial', normal='Arial', bold='Arial-Bold')
GREEN, INK, PALE = '#176C54', '#17332C', '#F1F5F0'

# ER diagram: native drawing, not a screenshot or generated placeholder.
canvas = PILImage.new('RGB', (1400, 900), 'white')
draw = ImageDraw.Draw(canvas)
regular = ImageFont.truetype(str(font_dir / 'arial.ttf'), 23)
bold = ImageFont.truetype(str(font_dir / 'arialbd.ttf'), 26)
def entity(x, y, title, fields):
    h = 58 + len(fields) * 35
    draw.rounded_rectangle((x, y, x+370, y+h), radius=16, fill=PALE, outline=GREEN, width=3)
    draw.text((x+18,y+14), title, fill=GREEN, font=bold)
    draw.line((x,y+52,x+370,y+52), fill=GREEN, width=2)
    for i, field in enumerate(fields):
        draw.text((x+18,y+65+i*35), field, fill=INK, font=regular)
def edge(points, label, label_xy):
    draw.line(points, fill=GREEN, width=4)
    x,y = points[-1]; px,py = points[-2]
    if x > px: triangle = [(x,y),(x-13,y-8),(x-13,y+8)]
    elif x < px: triangle = [(x,y),(x+13,y-8),(x+13,y+8)]
    else: triangle = [(x,y),(x-8,y-13),(x+8,y-13)]
    draw.polygon(triangle,fill=GREEN)
    draw.text(label_xy,label,fill=GREEN,font=bold)
entity(35,45,'Client', ['PK id','name','email UNIQUE','phone'])
entity(515,45,'Membership', ['PK id','FK client_id → Client','plan','start_date, end_date','price ≥ 0 (KZT)'])
entity(995,45,'Trainer', ['PK id','name','specialty','email UNIQUE'])
entity(515,400,'TrainingSession', ['PK id','FK client_id → Client','FK trainer_id → Trainer','title','starts_at (UTC)','duration_minutes: 15–180'])
entity(35,590,'User', ['PK id, username UNIQUE','password_hash, role','failed_attempts, locked_until'])
entity(995,590,'AccessToken', ['PK digest (SHA-256)','FK user_id → User','expires_at'])
edge([(405,145),(515,145)],'1:N',(426,102))
edge([(220,243),(220,450),(515,450)],'1:N',(325,408))
edge([(1180,243),(1180,450),(885,450)],'1:N',(993,408))
edge([(405,700),(455,700),(455,788),(955,788),(955,700),(995,700)],'1:N',(646,798))
draw.text((35,855),'Domain FK: RESTRICT  |  User → AccessToken: CASCADE  |  PK = primary key; FK = foreign key',fill=INK,font=regular)
canvas.save(ROOT / 'Fitness_Center_ER.png')

styles = {
    'body': ParagraphStyle('body',fontName='Arial',fontSize=10.5,leading=15,textColor=INK,spaceAfter=9),
    'small': ParagraphStyle('small',fontName='Arial',fontSize=8.7,leading=12,textColor=INK,spaceAfter=6),
    'title': ParagraphStyle('title',fontName='Arial-Bold',fontSize=31,leading=37,textColor=GREEN,spaceAfter=18),
    'h': ParagraphStyle('h',fontName='Arial-Bold',fontSize=19,leading=25,textColor=GREEN,spaceAfter=16),
    'sub': ParagraphStyle('sub',fontName='Arial-Bold',fontSize=12,leading=17,textColor=INK,spaceAfter=8),
    'cap': ParagraphStyle('cap',fontName='Arial',fontSize=8.3,leading=11,textColor=INK,alignment=TA_CENTER,spaceAfter=9),
}
story=[]
def p(text, style='body'):
    return Paragraph(text, styles[style])
def add(text,style='body'):
    story.append(p(text,style))
def page(title):
    story.append(PageBreak()); add(title,'h')
def picture(name,max_width,max_height):
    path=ROOT/name
    with PILImage.open(path) as image:
        w,h=image.size
    scale=min(max_width/w,max_height/h)
    return Image(str(path),width=w*scale,height=h*scale)
def table(rows,widths):
    cells=[[p(str(cell),'small') for cell in row] for row in rows]
    t=Table(cells,colWidths=widths,hAlign='LEFT',repeatRows=1)
    t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#DDEBE2')),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#F5F7F4')]),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),6),('BOTTOMPADDING',(0,0),(-1,-1),5),('LINEBELOW',(0,0),(-1,0),1,colors.HexColor(GREEN))]))
    story.append(t); story.append(Spacer(1,12))
def mobile_row(names,labels):
    shots=[picture('docs/screenshots/'+name,151,331) for name in names]
    t=Table([shots,[p(x,'cap') for x in labels]],colWidths=[167,167,167])
    t.setStyle(TableStyle([('VALIGN',(0,0),(-1,-1),'TOP'),('ALIGN',(0,0),(-1,-1),'CENTER')]))
    story.append(t);story.append(Spacer(1,15))

add('ЛАБОРАТОРНЫЕ РАБОТЫ 1–11','sub')
story.append(Spacer(1,65))
add('FORMA','title')
add('Информационная система<br/>фитнес-центра','h')
add('Отчёт о реализации и фактических проверках')
story.append(Spacer(1,36))
table([['Выполнил','Группа'],['Жалгасов Искандер','Ис24А1']],[350,151])
add('Дата проверки: 25 ноября 2026 года')
story.append(Spacer(1,30))
add('FastAPI · SQLModel · SQLite · Streamlit · Flutter','sub')
add('Реализованы учёт клиентов, тренеров, абонементов и занятий, роли доступа, поиск, сортировка и проверка расписания. Веб-интерфейс и Flutter Web работают с одним API.')
add('<b>Подтверждено:</b> 36 серверных тестов, 7 Unit и 2 Widget tests Flutter; анализатор Flutter без замечаний; Bandit без находок; четыре этапа нагрузки без ошибок.')
add('<b>Открытые пункты:</b> APK не собран из-за неполного NDK; Docker и удалённый CI не выполнялись; интерактивные переходы Figma не завершены. Полная готовность всех требований не заявляется.','small')
story.append(Spacer(1,30));add('2026','sub')

page('01 / Архитектура и база данных')
add('Представление: Streamlit и Flutter. Логика: FastAPI, авторизация, валидаторы и правила записи. Данные: SQLModel и SQLite. Клиенты обращаются к серверу по HTTP/JSON и не открывают базу напрямую.')
story.append(picture('Fitness_Center_ER.png',501,340))
add('Рисунок 1. Четыре предметные и две служебные таблицы.','cap')
add('Целостность данных','sub')
add('У клиента может быть несколько абонементов и занятий; тренер ведёт несколько занятий. Внешние ключи включены. Удаление клиента или тренера со связанными записями возвращает 409. Email уникален, стоимость хранится в целых тенге.')
add('Запись на тренировку требует действующего абонемента и свободного интервала у клиента и тренера. Проверка и запись выполняются в транзакции BEGIN IMMEDIATE; конкурентный конфликт откатывается. Время хранится в UTC, отображается в UTC+5.')
add('REST и ошибки','sub')
add('Ресурсы /clients, /trainers, /memberships, /sessions поддерживают GET, POST, PUT, PATCH, DELETE. Доступны поиск q, сортировка order и пагинация. Swagger: http://localhost:8000/docs. Коды: 401 — вход, 403 — роль, 404 — запись, 409 — конфликт, 422 — валидация, 429 — блокировка входа.','small')

page('02 / Веб-приложение')
add('Администратор управляет четырьмя справочниками. Наблюдатель имеет доступ только на чтение. Все демонстрационные имена и контакты вымышлены.')
story.append(picture('docs/screenshots/web-overview.png',501,277))
add('Рисунок 2. Обзор клуба: показатели, ближайшие занятия и распределение абонементов.','cap')
story.append(picture('docs/screenshots/web-clients.png',501,277))
add('Рисунок 3. Клиенты: поиск, сортировка, таблица и форма. UI Test Client — временная запись браузерной проверки; после проверки удалена.','cap')
add('Через браузер проверены вход, создание и изменение клиента, поиск и отображение расписания. Удаление и ограничения внешних ключей проверены API-тестами.','small')

page('03 / Мобильный клиент: вход и обзор')
mobile_row(['mobile-login.png','mobile-overview.png','mobile-clients.png'],['Вход и URL сервера','Обзор и навигация','Список и поиск'])
add('Пользовательский сценарий','sub')
add('Вход → обзор → клиенты → новая запись → валидация → сохранение в API → обновлённый список. Из нижней навигации доступны обзор, клиенты, занятия и профиль; тренеры и абонементы открываются из обзора или профиля.')
add('Данные клиента хранятся на сервере. В SharedPreferences сохраняется адрес API; токен находится только в памяти. Перезапуск приложения требует повторного входа. Роль viewer скрывает изменение данных, а сервер независимо проверяет права.')
add('Макеты Figma','sub')
add('<link href="https://www.figma.com/design/59mER2P5pfqkTTZyqqp8Lb" color="#176C54">Figma: шесть редактируемых экранов FORMA</link>. Макет использует Material-компоненты и общие цвета. Это статический макет: интерактивные связи не завершены из-за лимита интеграции. Рабочая навигация реализована во Flutter.','small')
add('Скриншоты получены из настоящей Flutter Web-сборки при размере окна 390 × 844. Они не являются снимками Android-эмулятора.','small')

page('04 / Мобильный клиент: формы и профиль')
mobile_row(['mobile-validation.png','mobile-schedule.png','mobile-profile.png'],['Ошибки обязательных полей','Расписание занятий','Профиль и выход'])
add('Валидация и защита операций','sub')
add('Формы проверяют обязательность, длину имени, email, телефон, даты и числовые значения. При удалении запрашивается подтверждение. Сервер повторяет проверку независимо от клиента. Ошибки API отображаются пользователю без трассировки и внутренних данных.')
add('Исправление, найденное при проверке','sub')
add('Переход из клиентов в занятия ранее сохранял состояние другого списка и вызывал ошибку даты. Разным ResourceScreen назначены ValueKey. Регрессионный Widget test и повторная проверка в браузере подтвердили корректный переход.')
add('Пароли хешируются PBKDF2-SHA256 с солью; токены хранятся в БД только как SHA-256 digest и истекают через 8 часов. Пять неверных входов блокируют аккаунт на 60 секунд. Смена пароля отзывает активные сеансы.','small')

page('05 / Результаты проверок и нагрузка')
table([['Проверка','Фактический результат'],['pytest','36 passed; интеграционные, негативные, транзакционные и проверки авторизации'],['Flutter','7 Unit + 2 Widget tests passed; flutter analyze — замечаний нет'],['Bandit','0 находок. B105 для стандартного token_type=bearer подавлен точечно с пояснением'],['Покрытие Python','60% всего app; API/ORM/авторизация 93–100%. Streamlit и seed не покрыты API-тестами']],[122,379])
add('Locust: четыре последовательных этапа','sub')
results=json.loads((EVIDENCE/'results.json').read_text(encoding='utf-8-sig'))
rows=[['Польз. / с','Запросы','Ошибки','Сред., мс','p95, мс','RPS','CPU, %','RAM, МБ']]
for r in results:
    rows.append([f"{r['users']} / {r['seconds']}",r['requests'],r['failures'],r['average_ms'],r['p95_ms'],r['requests_per_second'],r['backend_cpu_average_percent'],r['backend_rss_peak_mb']])
table(rows,[66,63,51,63,59,56,65,78])
add('Методика: один процесс Uvicorn, отдельная SQLite, 6 клиентов, 3 тренера, 6 абонементов и 6 занятий. Авторизованные GET-запросы списков, поиска и сводки; пауза 0,5–1,5 с. CPU — средняя нагрузка дерева процессов сервера, RAM — пиковая сумма RSS. Генератор и сервер работают на одном компьютере.','small')
add('На этапе 100 пользователей получено 17 375 запросов без ошибок, p95 = 12 мс. Это результат небольшого локального набора и сценария чтения; он не доказывает масштабируемость при массовой записи. Во время части измерений параллельно выполнялась сборка Flutter.','small')
add('Проверенные негативные сценарии','sub')
add('Неверный пароль и блокировка входа; запрет записи viewer; SQL-инъекция как обычная строка; неверные/неизвестные поля; дубликат email; внешние ключи; пересечение занятий; отсутствие абонемента; откат транзакции; отзыв токенов. Полная таблица сценариев и дефекты: docs/testing.md.','small')

page('06 / Соответствие лабораторным')
table([['ЛР','Результат и границы проверки'],['1–2','Анализ фитнес-центра, ER, четыре связанные сущности, SQLModel, SQLite, воспроизводимое заполнение'],['3–4','Типизированный REST CRUD, OpenAPI, зависимости сессии, поиск, сортировка, обработка ошибок'],['5','Streamlit: обзор, CRUD, формы, поиск, роли. Браузерная проверка выполнена'],['6','Два Dockerfile и Compose: healthchecks, service DNS, постоянный том. Docker локально отсутствует; запуск не выполнен'],['7','README, автор, 36 серверных тестов, снимки интерфейса и сценарий защиты. История работ по неделям не подделывалась'],['8','Интеграционные и защитные тесты, четыре этапа Locust и измерения ресурсов. Workflow подготовлен; удалённый CI и демонстрация red → green не выполнены'],['9','Функциональные требования, три уровня архитектуры, сценарий пользователя и шесть экранов Figma. Интерактивные связи Figma не завершены'],['10','Flutter: навигация, CRUD, поиск, сортировка, формы и серверное хранение. Web-сборка проверена. APK не создан'],['11','9 мобильных тестов, браузерная проверка, сценарии и дефекты. Проверки на Android-эмуляторе и полного offline-режима нет']],[48,453])
add('Состав материалов','sub')
add('Исходники app/ и mobile/; tests/ и mobile/test/; Dockerfile, Dockerfile.frontend, docker-compose.yml; .github/workflows/; README.md; docs/labs.md; docs/testing.md; docs/defense.md; docs/screenshots/; docs/evidence/.','small')

page('07 / Запуск, защита и открытые пункты')
add('Быстрый запуск на Windows','sub')
add('1. Открыть каталог проекта. Установить Python 3.13.<br/>2. Выполнить powershell -ExecutionPolicy Bypass -File scripts/start.ps1.<br/>3. Открыть http://localhost:8501; Swagger — http://localhost:8000/docs.<br/>4. Войти как admin с ADMIN_PASSWORD из локального .env.<br/>5. Для Flutter выполнить flutter pub get, flutter test и flutter run. Полные команды приведены в README.')
add('bootstrap.py создаёт случайные пароли только при отсутствии .env. Seed не перезаписывает существующие пароли и не дублирует данные. Секреты, база, .venv и временные сборки не включены в архив исходников.','small')
add('План защиты на 5–7 минут','sub')
add('0:00–0:45 — задача и роли; 0:45–1:30 — ER и связи; 1:30–2:15 — API и Swagger; 2:15–3:15 — создание, изменение и поиск в вебе; 3:15–4:15 — Flutter и валидация; 4:15–5:15 — тесты и нагрузка; 5:15–6:30 — транзакции, безопасность, ограничения и дальнейшие шаги.')
add('Что осталось выполнить','sub')
table([['Пункт','Причина / следующий шаг'],['GitHub и CI','Push отклонён: у подключённых учётных записей нет записи в iska07/applied-is-project-2026. Предоставить доступ и отправить ветку codex/fitness-labs-1-11, затем проверить Actions'],['Android APK','NDK 28.2.13676358 не содержит source.properties (CXX1101). Установить NDK через SDK Manager и повторить flutter build apk --debug'],['Docker','Установить Docker, выполнить compose up и проверить сохранение данных после перезапуска'],['Figma','Доделать прототипные переходы при доступности записи через интеграцию']],[106,395])
add('Источники задания','sub')
add('Предоставленный DOCX «ЛАБОРАТОРНАЯ РАБОТинструкцияИС» (ЛР 1–7); <link href="https://chatgpt.com/s/t_6af4005ed7f88191a5fabf3cf1cedc50" color="#176C54">общая беседа с ЛР 8</link>; <link href="https://chatgpt.com/s/t_6afe829eb46c8191ac8ba6d49f799b74" color="#176C54">общая беседа с ЛР 9–11</link>. Результаты проверок относятся к локальной версии на 25.11.2026.','small')

def footer(c,doc):
    c.setStrokeColor(colors.HexColor('#DDE5DF'));c.line(47,39,548,39)
    c.setFont('Arial',8);c.setFillColor(colors.HexColor(INK))
    c.drawString(47,26,'FORMA · Жалгасов Искандер · Ис24А1')
    c.drawRightString(548,26,str(doc.page))
pdf=OUT/'FORMA_report_Zhalgasov_IS24A1.pdf'
doc=SimpleDocTemplate(str(pdf),pagesize=A4,leftMargin=47,rightMargin=47,topMargin=40,bottomMargin=53,title='FORMA — отчёт по лабораторным 1–11',author='Жалгасов Искандер, Ис24А1')
doc.build(story,onFirstPage=footer,onLaterPages=footer)
print(pdf)
