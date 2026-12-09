"""Create an editable submission report from verified local evidence.

Use the bundled Python with python-docx. Render the DOCX separately with
the documents skill's render_docx.py before delivering the PDF and DOCX.
"""
from pathlib import Path
import json
import shutil
import xml.etree.ElementTree as ET

from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.opc.constants import RELATIONSHIP_TYPE as RT

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'output/docx'
OUT.mkdir(parents=True, exist_ok=True)
EVIDENCE = ROOT / 'docs/evidence'
state = json.loads((EVIDENCE/'completion.json').read_text(encoding='utf-8-sig'))
for name in ['pytest.xml', 'bandit.json', 'coverage.xml']:
    source = ROOT/'artifacts'/name
    if source.exists():
        shutil.copy2(source, EVIDENCE/name)
load = json.loads((EVIDENCE/'results.json').read_text(encoding='utf-8-sig'))
suite = ET.parse(EVIDENCE/'pytest.xml').find('testsuite')
assert suite is not None and suite.get('failures') == '0' and suite.get('errors') == '0'
tests = int(suite.get('tests'))
doc = Document()
section = doc.sections[0]
section.page_width = Inches(8.5)
section.page_height = Inches(11)
section.top_margin = section.bottom_margin = Inches(1)
section.left_margin = section.right_margin = Inches(1)
for name in ['Normal','Title','Heading 1','Heading 2','Caption','Footer','Header','List Bullet','List Number']:
    style = doc.styles[name]
    style.font.name = 'Times New Roman'
    style.font.color.rgb = RGBColor(0,0,0)
    style.font.size = Pt(12)
    fonts = style.element.get_or_add_rPr().get_or_add_rFonts()
    for attr in ['ascii','hAnsi','eastAsia','cs']:
        fonts.set(qn('w:'+attr), 'Times New Roman')
    for attr in ['asciiTheme','hAnsiTheme','eastAsiaTheme','csTheme']:
        fonts.attrib.pop(qn('w:'+attr),None)
    pf = style.paragraph_format
    pf.line_spacing = 1.1
    pf.space_after = Pt(6)
    pf.space_before = Pt(0)
doc.styles['Title'].font.size = Pt(18)
doc.styles['Heading 1'].font.size = Pt(15)
doc.styles['Heading 2'].font.size = Pt(13)
for name in ['Heading 1','Heading 2']:
    doc.styles[name].font.bold = True
    doc.styles[name].paragraph_format.keep_with_next = True
    doc.styles[name].paragraph_format.space_before = Pt(12)
doc.styles['Caption'].font.size = Pt(10)
for border in doc.styles['Title'].element.xpath('./w:pPr/w:pBdr/w:bottom'):
    border.set(qn('w:val'),'nil')
footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
field = OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
doc.core_properties.author = 'Жалгасов Искандер'
doc.core_properties.title = 'FORMA. Отчёт по лабораторным работам 1–11'
doc.core_properties.subject = 'Информационная система фитнес-центра. Ис24А1'

def p(text='',style=None):
    return doc.add_paragraph(text,style)
def heading(title,new_page=True):
    if new_page: doc.add_page_break()
    doc.add_heading(title,1)
def sub(title): doc.add_heading(title,2)
def bullet(text): p(text,'List Bullet')
def link(label,url):
    paragraph=p()
    relation=paragraph.part.relate_to(url,RT.HYPERLINK,is_external=True)
    a=OxmlElement('w:hyperlink');a.set(qn('r:id'),relation)
    run=OxmlElement('w:r');props=OxmlElement('w:rPr')
    underline=OxmlElement('w:u');underline.set(qn('w:val'),'single');props.append(underline)
    run.append(props);text=OxmlElement('w:t');text.text=label;run.append(text);a.append(run);paragraph._p.append(a)
def table(headers,rows,widths=None,size=10):
    t=doc.add_table(rows=1,cols=len(headers));t.autofit=False
    if widths:
        for column,width in zip(t.columns,widths):column.width=Inches(width)
    for c,h in zip(t.rows[0].cells,headers):c.text=str(h)
    repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        for cell,value in zip(t.add_row().cells,row):cell.text=str(value)
    for i,row in enumerate(t.rows):
        no_split=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no_split)
        for j,cell in enumerate(row.cells):
            if widths: cell.width=Inches(widths[j])
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.TOP
            shade=OxmlElement('w:shd');shade.set(qn('w:fill'),'E8E8E8' if i==0 else ('F7F7F7' if i%2==0 else 'FFFFFF'));cell._tc.get_or_add_tcPr().append(shade)
            borders=OxmlElement('w:tcBorders')
            for edge in ['top','left','bottom','right']:
                line=OxmlElement('w:'+edge);line.set(qn('w:val'),'single');line.set(qn('w:sz'),'4');line.set(qn('w:color'),'D9D9D9');borders.append(line)
            cell._tc.get_or_add_tcPr().append(borders)
            for para in cell.paragraphs:
                para.paragraph_format.space_after=Pt(4)
                para.paragraph_format.space_before=Pt(4)
                for run in para.runs:
                    run.font.name='Times New Roman';run.font.size=Pt(size);run.bold=i==0
    p()
def image(name,width,caption):
    path=ROOT/name
    if not path.exists():raise FileNotFoundError(path)
    para=p();para.alignment=WD_ALIGN_PARAGRAPH.CENTER
    para.paragraph_format.keep_with_next=True
    para.add_run().add_picture(str(path),width=Inches(width))
    cap=p(caption,'Caption');cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
def phones(names,captions):
    t=doc.add_table(rows=1,cols=len(names));t.autofit=False
    for cell,name,caption in zip(t.rows[0].cells,names,captions):
        cell.width=Inches(6.5/len(names))
        para=cell.paragraphs[0];para.alignment=WD_ALIGN_PARAGRAPH.CENTER
        para.add_run().add_picture(str(ROOT/'docs/screenshots'/name),width=Inches(1.9))
        cap=cell.add_paragraph(caption,'Caption');cap.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p()

p('ЛАБОРАТОРНЫЕ РАБОТЫ 1–11').alignment=WD_ALIGN_PARAGRAPH.CENTER
p('Разработка прикладной информационной системы').alignment=WD_ALIGN_PARAGRAPH.CENTER
p();p();p()
doc.add_heading('FORMA: информационная система фитнес-центра',0).alignment=WD_ALIGN_PARAGRAPH.CENTER
p('Отчёт о реализации, тестировании и подготовке к сдаче').alignment=WD_ALIGN_PARAGRAPH.CENTER
p();p();p('Выполнил: Жалгасов Искандер').alignment=WD_ALIGN_PARAGRAPH.RIGHT
p('Группа: Ис24А1').alignment=WD_ALIGN_PARAGRAPH.RIGHT
p('Дата: '+state['date']).alignment=WD_ALIGN_PARAGRAPH.RIGHT
p();p()
p('Разработаны сервер FastAPI, база SQLite, веб-интерфейс Streamlit и клиент Flutter. В отчёте приведены исходные требования, реализация, результаты проверок и материалы для воспроизведения.')
p('Статус проверок определяется сохранёнными результатами. Локальные тесты, проверка Android и удалённый CI учитываются отдельно; наличие конфигурации не считается доказательством её успешного запуска.')
p();p('2026').alignment=WD_ALIGN_PARAGRAPH.CENTER

heading('1. Предметная область и требования')
p('Цель проекта — автоматизировать учёт клиентов, тренеров, абонементов и персональных занятий фитнес-центра. Администратор изменяет данные, наблюдатель просматривает сведения без права записи. Все демонстрационные имена и контакты вымышлены.')
table(['Требование','Реализация'],[
('Вход и разграничение доступа','Роли admin/viewer, токен с ограниченным сроком, выход и смена пароля'),
('Ведение клиентов и тренеров','Создание, просмотр, изменение, удаление, уникальный email'),
('Учёт абонементов','Тариф, начало и окончание действия, стоимость в целых тенге'),
('Расписание','Связи с клиентом и тренером, длительность, проверка доступности'),
('Поиск и сортировка','Регистронезависимый поиск, порядок, лимит и смещение'),
('Сохранение данных','Общая SQLite для веба и Flutter; Docker named volume'),
('Понятные ошибки','Валидация формы и повторная проверка на сервере')],[2.05,4.45])
sub('Три уровня архитектуры')
p('Уровень представления — Streamlit и Flutter Widgets. Уровень логики — HTTP-клиент, валидаторы, авторизация и бизнес-правила FastAPI. Уровень данных — SQLModel, транзакции и SQLite. Пользовательские интерфейсы не обращаются к файлу базы напрямую.')
p('Поток запроса: форма → HTTP/JSON с Bearer-токеном → проверка прав и входных данных → транзакция → ответ API → обновление интерфейса.')
sub('Нефункциональные требования')
p('Предусмотрены сохранность связей, отсутствие открытых паролей в базе и репозитории, воспроизводимые тесты, обработка сетевых ошибок и единое время клуба UTC+5. Решение рассчитано на учебный объём данных.')

heading('2. Лабораторные 1–2: модель и база данных')
image('Fitness_Center_ER.png',6.5,'Рисунок 1. ER-диаграмма предметных и служебных таблиц.')
p('Client → Membership, Client → TrainingSession и Trainer → TrainingSession имеют связь 1:N. User → AccessToken также имеет связь 1:N. Включены внешние ключи SQLite; email клиента и тренера уникален.')
p('Стоимость неотрицательна, конец абонемента не раньше начала, длительность занятия от 15 до 180 минут. Удаление родителя со связанными предметными записями запрещено. Токены удаляются при удалении пользователя.')
p('ORM размещена в app/database/models.py. Подключение, WAL, внешние ключи и сессия — в app/database/db.py. Команда python -m app.seed создаёт демонстрационные записи один раз и сохраняет уже существующие пароли и данные.')

heading('3. Лабораторные 3–4: REST API')
p('FastAPI предоставляет типизированные методы для /clients, /trainers, /memberships и /sessions. SQLModel Session передаётся обработчикам через dependency injection. Интерактивная документация доступна по адресу http://localhost:8000/docs.')
table(['Метод','Назначение','Результат'],[
('GET /resource','Список, поиск q, order, offset, limit','200'),
('GET /resource/{id}','Получение одной записи','200 / 404'),
('POST /resource','Создание после проверки данных','201 / 409 / 422'),
('PUT /resource/{id}','Полная замена полей записи','200 / 404 / 422'),
('PATCH /resource/{id}','Частичное обновление с проверкой целого объекта','200 / 404 / 422'),
('DELETE /resource/{id}','Удаление, если связи допускают операцию','204 / 404 / 409')],[1.65,3.65,1.2])
sub('Бизнес-правила и транзакции')
p('Перед записью на занятие сервер проверяет действующий абонемент и отсутствие пересечения интервалов у клиента и тренера. Соседние занятия без пересечения допускаются. Изменение абонемента не должно оставить существующее занятие без покрытия.')
p('Проверка и изменение выполняются после BEGIN IMMEDIATE. Два конкурирующих запроса на один интервал дают одну успешную запись и один конфликт 409. При нарушении ограничения выполняется rollback; последующие операции остаются работоспособными.')
p('Основные ошибки: 401 — требуется вход, 403 — недостаточно прав, 404 — запись отсутствует, 409 — конфликт, 422 — неверные данные, 429 — временная блокировка входа.')

heading('4. Лабораторная 5: веб-интерфейс')
image('docs/screenshots/web-overview.png',5.9,'Рисунок 2. Обзор клуба в Streamlit.')
image('docs/screenshots/web-clients.png',5.9,'Рисунок 3. Клиенты, поиск и форма добавления.')
p('Разделы интерфейса: обзор, клиенты, тренеры, абонементы, расписание и профиль. Формы поддерживают создание, изменение и подтверждаемое удаление. Viewer видит данные без элементов изменения. Доступ к API выполняется через HTTP. Временная запись UI Test Client использовалась только при проверке и удалена.','Caption')

heading('5. Лабораторная 6: контейнеризация')
p('Dockerfile собирает backend, Dockerfile.frontend — Streamlit. Оба образа основаны на Python 3.13 slim и запускают приложение от непривилегированного пользователя. docker-compose.yml объединяет сервисы и задаёт проверки готовности.')
table(['Компонент','Настройка'],[
('backend','Uvicorn на 8000; /health; SQLite в /code/data'),
('frontend','Streamlit на 8501; BACKEND_URL=http://backend:8000'),
('Сеть','Имя backend разрешается внутри Compose; наружные порты привязаны к 127.0.0.1'),
('Хранение','Именованный том fitness-data сохраняется после compose down'),
('Секреты','Пароли берутся из локального .env, который не включён в Git'),
('Проверка сохранности','scripts/docker_smoke.py создаёт запись, затем проверяет её после down/up и удаляет тестовую запись')],[1.5,5])
sub('Команды воспроизведения')
p('python scripts/bootstrap.py\ndocker compose up --build --wait\npython scripts/docker_smoke.py create\ndocker compose down\ndocker compose up --wait\npython scripts/docker_smoke.py verify')
p('Обычная остановка выполняется без параметра -v: этот параметр удаляет том и данные. Порты 8000 и 8501 должны быть свободны перед запуском контейнеров.')
sub('Фактический статус')
p(state['docker_status'])

heading('6. Лабораторные 7–8: функциональные тесты')
p(f'Файл tests/test_api.py содержит {tests} параметризованных тестовых случаев pytest. В запуске от {state["date"]} ошибок и пропусков нет. Интеграционные проверки используют настоящий FastAPI TestClient, SQLModel и отдельную временную SQLite.')
table(['Сценарий','Проверяемое поведение'],[
('CRUD клиента','Создание → чтение → PATCH → PUT → удаление → 404'),
('Дубликат и откат','Повторный email даёт 409; корректная следующая запись проходит'),
('Поиск и пагинация','Unicode-поиск, сортировка, offset/limit и границы параметров'),
('Абонемент и связи','Проверки дат, цены, FK и запрета удаления родителя'),
('Жизненный цикл занятия','Создание, дата UTC+5, изменение и удаление'),
('Параллельное бронирование','Два запроса на один интервал: 201 и 409'),
('Аутентификация','Вход, выход, срок токена, смена пароля и отзыв сеансов'),
('Атомарность','Сбой второй записи приводит к откату первой')],[2.1,4.4])
sub('Запуск и доказательства')
p('.\\.venv\\Scripts\\python.exe -m pytest -v\n.\\.venv\\Scripts\\python.exe -m pytest --cov=app')
p('JUnit XML: docs/evidence/pytest.xml. Отчёт покрытия: docs/evidence/coverage.xml. Покрытие всего app около 60%: API/ORM/авторизация покрыты значительно лучше, а Streamlit и seed не входят в API-набор. Процент покрытия не заменяет проверку пользовательских сценариев.')
p('В README указаны зависимости, команды запуска, роли и ограничения. История Git отражает реальные даты работы; требование о работе в разные недели не имитировалось задним числом.')

heading('7. Лабораторная 8: безопасность')
table(['Негативная проверка','Ожидаемый и полученный результат'],[
('Нет токена / токен истёк','401; закрытые данные не выдаются'),
('Viewer изменяет данные','403 для записи, данные сохраняются без изменений'),
('SQL injection в поиске','Ввод обрабатывается как строка; таблицы остаются целы'),
('Пустые и неверные поля','422; неверная запись не попадает в базу'),
('Пять неверных входов','Блокировка на 60 секунд, ответ 429'),
('Смена пароля','Все старые токены отзываются'),
('Ошибка входных данных','Ответ не повторяет значение пароля'),
('Неизвестные поля PATCH','Отклоняются, состояние записи не повреждается')],[2.2,4.3])
p('Пароли хешируются PBKDF2-SHA256 с индивидуальной солью и 600 000 итераций. Используются случайные токены; в базе хранится их SHA-256 digest. Срок сеанса — 8 часов. При выходе токен отзывается. Сравнение хешей использует compare_digest.')
sub('Статический анализ Bandit')
p('Команда: .\\.venv\\Scripts\\python.exe -m bandit -r app. Результат сохранён в docs/evidence/bandit.json: находок нет. Ложное срабатывание B105 на стандартном значении token_type=bearer подавлено точечно с пояснением в коде.')
sub('Границы защиты')
p('Учебный локальный стенд не заменяет промышленную защиту. Для публикации необходимы HTTPS, управление пользователями, внешний rate limit, миграции и резервные копии. Debug Android допускает HTTP локального API; release следует выпускать с HTTPS и собственной подписью.')

heading('8. Лабораторная 8: нагрузочный эксперимент')
p('Locust имитирует авторизованное чтение списков клиентов и занятий, поиск и получение сводки. Пауза между действиями — 0,5–1,5 с. Токен выдаётся заранее, поэтому измерения не оценивают стоимость входа и массовой записи.')
rows=[]
for r in load:
    rows.append([f"{r['users']} / {r['seconds']}",r['requests'],r['failures'],r['average_ms'],r['p95_ms'],r['requests_per_second'],r['backend_cpu_average_percent'],r['backend_rss_peak_mb']])
table(['Польз. / с','Запросы','Сбои','Сред., мс','p95, мс','RPS','CPU, %','RAM, МБ'],rows,[.72,.9,.62,.8,.7,.75,.9,1.11],9)
p('Дата эксперимента: '+state['load_test_date']+'. Сервер и генератор работали на одном компьютере Windows. Один процесс Uvicorn, отдельная SQLite, 6 клиентов, 3 тренера, 6 абонементов и 6 занятий. CPU — среднее по дереву процессов backend, RAM — пиковая сумма RSS. Во время части измерений выполнялась сборка Flutter.')
p('На этапе 100 пользователей обработано 17 375 запросов без ошибок, p95 — 12 мс. Это означает, что 95% измеренных ответов укладывались примерно в этот порог. Максимальная производительность системы данным экспериментом не определялась.')
sub('Воспроизведение')
p('.\\.venv\\Scripts\\python.exe scripts/run_load_tests.py')
p('Сценарий запускает отдельный API на порту 8001, проходит этапы 5×60, 20×120, 50×180 и 100×180 секунд, сохраняет CSV, JSON и HTML в artifacts/load/. Общая длительность — около 9–10 минут. Итоговые CSV и JSON включены в docs/evidence/.')
sub('Вывод')
p('На учебном наборе выбранная модель чтения не вызвала ошибок. Для оценки роста следует увеличить объём базы, добавить конкурентную запись и вынести генератор на другую машину. Поиск и сортировку в памяти необходимо заменить индексируемыми запросами при переходе к большим данным.')

heading('9. Лабораторная 8: CI и исправления')
p('Workflow .github/workflows/test.yml предназначен для автоматических проверок при push и pull request. Он устанавливает фиксированные зависимости, запускает pytest и Bandit, собирает два контейнера, проверяет API/UI и сохранность тома, затем сохраняет артефакты. Отдельное задание проверяет Flutter и собирает APK.')
sub('Фактические запуски')
p(state['ci_status'])
for run in state.get('ci_runs',[]):link(run['label'],run['url'])
sub('Найденные и исправленные дефекты')
table(['ID','Дефект и исправление','Проверка'],[
('B01','Дата SQLModel требовала timezone-aware значение; задан DateTime для UTC-хранения','Тесты дат и занятий'),
('B02','Widget test использовал старый импорт Material; обновлён импорт','9 мобильных тестов'),
('B03','Состояние списка клиентов попадало в занятия; заданы разные ValueKey','Widget test и браузер'),
('B04','Общий lib/ в .gitignore скрывал Dart-код; добавлены исключения','Dart-файлы в Git'),
('B05','psutil измерял только Windows launcher; учтено дерево процессов','Повторены 4 нагрузки'),
('B06','Android NDK не содержал source.properties; установлен официальный NDK','Сборка Android'),
('B07','Повторный запуск создавал дополнительные процессы; проверены порты и принадлежность','Два запуска start.ps1')],[.5,4.65,1.35],9)
p('Демонстрация red → green выполнена в отдельной ветке lab8/ci-red-green: намеренно изменён ответ /health, тест обнаружил нарушение контракта (1 failed, 35 passed). После восстановления ответа все 36 тестов прошли. Учебная ошибка не включена в основную ветку проекта.')

heading('10. Лабораторная 9: проектирование Flutter')
p('Подготовлены шесть экранов: вход, обзор, клиенты, редактор клиента, расписание и профиль. Макет состоит из редактируемых слоёв и экземпляров компонентов, а не из вставленных снимков приложения.')
phones(['figma-1.png','figma-4.png','figma-6.png'],['Вход','Редактор','Профиль'])
p(state['figma_status'])
link('Макеты FORMA в Figma','https://www.figma.com/design/59mER2P5pfqkTTZyqqp8Lb')
link('Интерактивный прототип, старт с экрана входа','https://www.figma.com/proto/59mER2P5pfqkTTZyqqp8Lb?node-id=5-2631&starting-point-node-id=5%3A2631')
p('Основной сценарий: вход → обзор → клиенты → добавить → сохранить → список. Нижняя навигация связывает обзор, клиентов, занятия и профиль; выход возвращает к входу. Активный пункт не ссылается на собственный экран. Дополнительные функции тренеров и абонементов полностью реализованы в приложении.')

heading('11. Лабораторная 10: реализация Flutter')
phones(['android-overview.png','android-clients.png','android-validation.png'],['Android: обзор','Android: клиенты','Android: валидация'])
p('lib/main.dart задаёт приложение, вход и навигацию; lib/screens.dart — обзор, списки и профиль; lib/editor.dart — формы; lib/api.dart — HTTP-клиент и валидаторы. Реализованы CRUD, поиск, сортировка, выбор связанной записи и подтверждение удаления.')
p('URL API сохраняется в SharedPreferences, токен находится только в памяти. Данные сохраняются через API в SQLite, поэтому доступны и веб-клиенту. При недоступности сервера показывается понятная ошибка; полноценный offline-режим не заявляется.')
p('Использованы Flutter 3.50.1, Dart 3.14, Material-компоненты, http и shared_preferences. Android applicationId: kz.is24a1.forma_fitness. В эмуляторе сервер доступен через 10.0.2.2:8000; при adb reverse можно использовать 127.0.0.1:8000.')
p(state['android_status'])

heading('12. Лабораторная 11: мобильные проверки')
p('Пройдены 7 Unit и 2 Widget tests. flutter analyze не обнаружил замечаний. Unit tests проверяют валидацию, HTTP-методы, токен, время UTC+5, сетевые ошибки и очистку сеанса при неудачном выходе. Widget tests проверяют вход, навигацию, поиск, ошибки формы и выход.')
table(['№','Сценарий','Проверка'],[
('1','Вход с корректными данными','Widget и браузер'),('2','Пустые поля входа','Widget и браузер'),
('3','Клиенты → занятия → клиенты','Widget и браузер'),('4','Поиск клиента','Widget и браузер'),
('5','Пустая форма клиента','Widget и браузер'),('6','Неверные имя, email, телефон','Unit'),
('7','Отрицательная или дробная стоимость','Unit и API'),('8','Отказ API / сеть недоступна','Unit mock'),
('9','Выход при ошибке сети','Unit mock'),('10','Запись пользователем viewer','API'),
('11','Недействующий абонемент / пересечение','API'),('12','Перезапуск и сохранность данных','Серверная SQLite; контейнерный тест учитывается отдельно')],[.45,3.95,2.1],9)
p('Негативные сценарии: 2, 5–8, 10–11. Снимки Android включены в раздел 11. Браузерные снимки Flutter Web (390×844) сохранены в docs/screenshots/mobile-*.png. MockClient используется только в изолированных тестах.')
p('Android: '+state['android_status'])

heading('13. Запуск и комплект для сдачи')
p('На подготовленном компьютере достаточно дважды нажать START_FORMA.cmd. Он создаёт окружение при необходимости, запускает API и веб-приложение, открывает обычный браузер и повторно использует уже работающие процессы проекта.')
table(['Адрес / файл','Назначение'],[
('http://localhost:8501','Основное веб-приложение'),('http://localhost:8000/docs','Swagger API'),
('http://localhost:8080','Flutter Web, если локальная сборка доступна'),
('.env','Логин admin, пароль ADMIN_PASSWORD; viewer — VIEWER_PASSWORD'),
('docs/testing.md и docs/evidence/','Сценарии, исходные результаты и статусы проверок'),
('docs/defense.md','Сценарий защиты на 5–7 минут'),('output/docx/ и output/pdf/','Редактируемый отчёт и версия для печати')],[2.45,4.05],10)
p('В архив исходников не входят .env, рабочая база, виртуальное окружение, кэши и SDK. При запуске на другом компьютере необходимо установить Python 3.13 и выполнить инструкции README. Для сборки мобильного клиента дополнительно требуются Flutter, JDK и Android SDK.')
sub('План защиты')
p('Предметная область и роли — 45 с; ER и связи — 45 с; API и ошибки — 45 с; CRUD в вебе — 60 с; Flutter и валидация — 60 с; тесты, нагрузка и CI — 90 с; ограничения и вывод — 45 с.')
sub('Источники задания')
p('Предоставленный документ «ЛАБОРАТОРНАЯ РАБОТинструкцияИС.docx» содержит работы 1–7. Дополнительные задания получены из двух общих бесед:')
link('Лабораторная 8: тестирование и безопасность','https://chatgpt.com/s/t_6af4005ed7f88191a5fabf3cf1cedc50')
link('Лабораторные 9–11: мобильный клиент','https://chatgpt.com/s/t_6afe829eb46c8191ac8ba6d49f799b74')

path=OUT/'FORMA_report_Zhalgasov_IS24A1.docx'
doc.save(path)
print(path)
