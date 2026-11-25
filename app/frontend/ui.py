"""Streamlit only talks to the API; it never opens the database."""
import os
from datetime import date, datetime, time, timedelta, timezone
from html import escape

import pandas as pd
import requests
import streamlit as st
from dotenv import load_dotenv

load_dotenv()
BASE_URL = os.getenv("BACKEND_URL", "http://127.0.0.1:8000").rstrip("/")
CLUB_TZ = timezone(timedelta(hours=5))
st.set_page_config(page_title="FORMA — Фитнес-центр", page_icon="◈", layout="wide")
st.markdown("""<style>
.block-container{padding-top:2.3rem;max-width:1400px}
h1,h2,h3{letter-spacing:-.045em;font-weight:650!important}
[data-testid="stSidebar"]{background:#142D29}
[data-testid="stSidebar"] *{color:#edf3eb!important}
[data-testid="stSidebar"] button{background:#25473e!important;border:0!important}
[data-testid="stMetric"]{background:white;border:1px solid #e1e7df;border-radius:18px;padding:22px}
[data-testid="stMetricValue"]{font-weight:600;font-size:2.4rem}
.eyebrow{font-size:12px;letter-spacing:.18em;color:#60786c;margin-bottom:12px}
.hero{border-radius:22px;background:#dfeade;padding:30px 34px;margin:18px 0 28px}
.hero h2{margin:0 0 8px;font-size:32px}.hero p{color:#46604f;margin:0}
.brand{font-size:34px;font-weight:750;letter-spacing:.15em;padding:15px 0 0}
.subtle{color:#6b7c72;font-size:14px}.session-card{background:white;border:1px solid #e1e7df;padding:18px 22px;border-radius:14px;margin:10px 0}
.session-card b{font-size:17px}.session-card span{color:#64776b}
div.stButton>button{border-radius:10px}div[data-testid="stForm"]{background:white;border-radius:16px}
</style>""", unsafe_allow_html=True)


def api(method, path, **kwargs):
    headers = {"Authorization": f"Bearer {st.session_state.get('token', '')}"}
    try:
        result = requests.request(method, BASE_URL + path, headers=headers, timeout=12, **kwargs)
    except requests.RequestException:
        st.error("Не удалось связаться с сервером. Проверьте подключение и повторите попытку.")
        return None
    if result.status_code == 401 and path != "/auth/login" and path != "/auth/password":
        st.session_state.pop("token", None)
        st.session_state.pop("user", None)
        st.rerun()
    if not result.ok:
        try:
            detail = result.json().get("detail", "Операция не выполнена")
        except ValueError:
            detail = "Сервер временно недоступен"
        st.error(detail if isinstance(detail, str) else "Проверьте введённые данные")
        return None
    return True if result.status_code == 204 else result.json()


def all_records(resource):
    records = []
    for offset in range(0, 10000, 500):
        page = api("GET", f"/{resource}", params={"offset": offset, "limit": 500})
        if page is None:
            st.stop()
        records.extend(page)
        if len(page) < 500:
            return records
    st.warning("Показаны первые 10 000 записей.")
    return records


def notice(text):
    st.session_state["notice"] = text
    st.rerun()


def login_screen():
    left, right = st.columns([1.2, 1], gap="large")
    with left:
        st.markdown('<div class="eyebrow">FITNESS CENTER / WORKSPACE</div>', unsafe_allow_html=True)
        st.title("Больше движения.\nМеньше рутины.")
        st.markdown('<div class="hero"><h2>FORMA</h2><p>Клиенты, команда и расписание.<br>Всё, что нужно для работы вашего клуба.</p></div>', unsafe_allow_html=True)
        st.caption("Учебная информационная система · Жалгасов Искандер · Ис24А1")
    with right:
        st.subheader("С возвращением")
        st.write("Войдите в рабочее пространство клуба.")
        with st.form("login"):
            username = st.text_input("Логин", placeholder="admin")
            password = st.text_input("Пароль", type="password")
            if st.form_submit_button("Войти", type="primary", use_container_width=True):
                if not username.strip() or not password:
                    st.error("Введите логин и пароль")
                else:
                    result = api("POST", "/auth/login", json={"username": username.strip(), "password": password})
                    if result:
                        st.session_state["token"] = result["access_token"]
                        st.session_state["user"] = result["user"]
                        st.rerun()
        st.caption("Доступ выдаёт администратор клуба. Пароль демостенда находится в локальном файле .env.")


def overview():
    st.markdown('<div class="eyebrow">ВАШ КЛУБ СЕГОДНЯ</div>', unsafe_allow_html=True)
    st.title("Рабочий день под контролем")
    st.markdown('<div class="hero"><h2>Пространство для роста</h2><p>Планируйте тренировки, знакомьтесь с клиентами и следите за абонементами.</p></div>', unsafe_allow_html=True)
    stats = api("GET", "/stats")
    if stats is None:
        st.stop()
    for column, (label, key) in zip(st.columns(4), [("Клиентов", "clients"), ("Активных абонементов", "active_memberships"), ("Тренеров", "trainers"), ("Предстоящих занятий", "upcoming_sessions")]):
        column.metric(label, stats[key])
    st.write("")
    left, right = st.columns([1.6, 1], gap="large")
    clients = {r["id"]: r["name"] for r in all_records("clients")}
    trainers = {r["id"]: r["name"] for r in all_records("trainers")}
    sessions = all_records("sessions")
    with left:
        st.subheader("Ближайшие тренировки")
        upcoming = [r for r in sessions if datetime.fromisoformat(r["starts_at"]) >= datetime.now(timezone.utc)]
        if not upcoming:
            st.info("Расписание свободно. Создайте первую тренировку в разделе «Расписание».")
        for row in upcoming[:5]:
            moment = datetime.fromisoformat(row["starts_at"]).astimezone(CLUB_TZ).strftime("%d.%m · %H:%M")
            st.markdown(f'<div class="session-card"><span>{moment} · {row["duration_minutes"]} мин</span><br><b>{escape(row["title"])}</b><br><span>{escape(clients.get(row["client_id"], ""))} · {escape(trainers.get(row["trainer_id"], ""))}</span></div>', unsafe_allow_html=True)
    with right:
        st.subheader("Абонементы клуба")
        memberships = all_records("memberships")
        if memberships:
            frame = pd.DataFrame(memberships)
            counts = frame.groupby("plan").size().rename("Количество")
            st.bar_chart(counts, color="#176C54", height=240)
        else:
            st.info("Здесь появится распределение по тарифам.")
        st.caption(f"Общая стоимость оформленных абонементов: {stats['total_membership_value']:,} ₸".replace(",", " "))
        st.caption("Время занятий: Казахстан, UTC+5. Все стартовые записи вымышлены.")


LABELS = {"clients": "Клиенты", "trainers": "Тренеры", "memberships": "Абонементы", "sessions": "Расписание"}
CAPTIONS = {"clients": "Люди, которые выбирают ваш клуб.", "trainers": "Команда, которая помогает двигаться вперёд.",
    "memberships": "Тарифы и сроки доступа к тренировкам.", "sessions": "Персональные занятия без пересечений."}


def record_label(row, resource, clients):
    value = row.get("name") or row.get("title") or f"{row.get('plan')} · {clients.get(row.get('client_id'), '')}"
    return f"#{row['id']} · {value}"


def editor(resource, row, clients, trainers):
    prefix = f"{resource}_{row.get('id', 'new')}"
    with st.form(prefix):
        if resource in ("clients", "trainers"):
            name = st.text_input("ФИО", value=row.get("name", ""), max_chars=100)
            email = st.text_input("Email", value=row.get("email", ""), max_chars=254)
            if resource == "clients":
                phone = st.text_input("Телефон", value=row.get("phone", ""), placeholder="+77001234567", max_chars=24)
                payload = {"name": name, "email": email, "phone": phone}
            else:
                specialty = st.text_input("Специализация", value=row.get("specialty", ""), max_chars=100)
                payload = {"name": name, "email": email, "specialty": specialty}
        else:
            if not clients or (resource == "sessions" and not trainers):
                st.info("Сначала добавьте клиентов и тренеров в соответствующих разделах.")
                st.form_submit_button("Сохранить", disabled=True)
                return
            ids = list(clients)
            client_id = st.selectbox("Клиент", ids, index=ids.index(row["client_id"]) if row.get("client_id") in ids else 0,
                                     format_func=lambda x: f"{clients[x]} · #{x}")
            if resource == "memberships":
                plan = st.text_input("Тариф", value=row.get("plan", "Полный доступ"), max_chars=80)
                c1, c2 = st.columns(2)
                start = c1.date_input("Начало", date.fromisoformat(row["start_date"]) if row else date.today())
                end = c2.date_input("Окончание", date.fromisoformat(row["end_date"]) if row else date.today() + timedelta(days=30))
                price = st.number_input("Стоимость, ₸", min_value=0, max_value=10000000, value=row.get("price", 25000), step=1000)
                payload = {"client_id": client_id, "plan": plan, "start_date": str(start), "end_date": str(end), "price": int(price)}
            else:
                trainer_ids = list(trainers)
                trainer_id = st.selectbox("Тренер", trainer_ids, index=trainer_ids.index(row["trainer_id"]) if row.get("trainer_id") in trainer_ids else 0,
                    format_func=lambda x: f"{trainers[x]} · #{x}")
                title = st.text_input("Название занятия", value=row.get("title", "Персональная тренировка"), max_chars=100)
                moment = datetime.fromisoformat(row["starts_at"]).astimezone(CLUB_TZ) if row else datetime.now(CLUB_TZ) + timedelta(days=1)
                c1, c2 = st.columns(2)
                day = c1.date_input("Дата", moment.date())
                clock = c2.time_input("Начало (UTC+5)", moment.time().replace(second=0, microsecond=0))
                duration = st.number_input("Длительность, мин", min_value=15, max_value=180, value=row.get("duration_minutes", 60), step=15)
                payload = {"client_id": client_id, "trainer_id": trainer_id, "title": title,
                    "starts_at": datetime.combine(day, clock, tzinfo=CLUB_TZ).isoformat(), "duration_minutes": int(duration)}
        if st.form_submit_button("Сохранить изменения" if row else "Добавить запись", type="primary", use_container_width=True):
            if any(isinstance(v, str) and not v.strip() for v in payload.values()):
                st.error("Заполните все обязательные поля")
            elif resource == "memberships" and end < start:
                st.error("Дата окончания не может быть раньше даты начала")
            elif api("PUT" if row else "POST", f"/{resource}/{row['id']}" if row else f"/{resource}", json=payload) is not None:
                notice("Изменения сохранены" if row else "Запись добавлена")


def resource_page(resource):
    st.markdown('<div class="eyebrow">УПРАВЛЕНИЕ КЛУБОМ</div>', unsafe_allow_html=True)
    st.title(LABELS[resource])
    st.write(CAPTIONS[resource])
    all_rows = all_records(resource)
    clients = {r["id"]: r["name"] for r in (all_rows if resource == "clients" else all_records("clients"))}
    trainers = {r["id"]: r["name"] for r in (all_rows if resource == "trainers" else all_records("trainers"))}
    c1, c2 = st.columns([3, 1])
    query = c1.text_input("Поиск", placeholder="Введите имя, тариф или название занятия", key=f"search_{resource}")
    reverse = c2.selectbox("Сортировка", ["По возрастанию", "По убыванию"], key=f"order_{resource}") == "По убыванию"
    rows = [r for r in all_rows if query.strip().casefold() in record_label(r, resource, clients).casefold()]
    rows.sort(key=lambda r: r.get("starts_at") or record_label(r, resource, clients).split(" · ", 1)[1].casefold(), reverse=reverse)
    if rows:
        display = []
        for row in rows:
            item = dict(row)
            if "client_id" in item:
                item["client_id"] = clients.get(item["client_id"], item["client_id"])
            if "trainer_id" in item:
                item["trainer_id"] = trainers.get(item["trainer_id"], item["trainer_id"])
            if "starts_at" in item:
                item["starts_at"] = datetime.fromisoformat(item["starts_at"]).astimezone(CLUB_TZ).strftime("%d.%m.%Y %H:%M")
            display.append(item)
        frame = pd.DataFrame(display).rename(columns={"id": "ID", "name": "ФИО", "phone": "Телефон", "email": "Email",
            "specialty": "Специализация", "plan": "Тариф", "client_id": "Клиент", "trainer_id": "Тренер", "price": "Стоимость, ₸",
            "start_date": "Начало", "end_date": "Окончание", "title": "Занятие", "starts_at": "Начало (UTC+5)", "duration_minutes": "Минут"})
        st.dataframe(frame, hide_index=True, use_container_width=True)
        st.caption(f"Найдено записей: {len(rows)}")
    else:
        st.info("Ничего не найдено. Измените запрос или добавьте первую запись.")
    if st.session_state["user"]["role"] != "admin":
        st.caption("У вас доступ только для просмотра.")
        return
    create_tab, change_tab = st.tabs(["＋ Добавить", "Редактировать / удалить"])
    with create_tab:
        editor(resource, {}, clients, trainers)
    with change_tab:
        if not rows:
            st.caption("Нет записей для редактирования.")
            return
        selected = st.selectbox("Запись", rows, format_func=lambda r: record_label(r, resource, clients), key=f"selected_{resource}")
        editor(resource, selected, clients, trainers)
        confirmed = st.checkbox("Подтверждаю удаление выбранной записи", key=f"confirm_{resource}_{selected['id']}")
        if st.button("Удалить запись", disabled=not confirmed, key=f"delete_{resource}_{selected['id']}"):
            if api("DELETE", f"/{resource}/{selected['id']}") is not None:
                notice("Запись удалена")


def profile():
    st.title("Мой профиль")
    user = st.session_state["user"]
    st.write(f"**Логин:** {user['username']}")
    st.write("**Роль:** " + ("Администратор" if user["role"] == "admin" else "Наблюдатель"))
    with st.form("password_change"):
        old = st.text_input("Текущий пароль", type="password")
        new = st.text_input("Новый пароль", type="password", help="Не менее 12 символов")
        repeat = st.text_input("Повторите новый пароль", type="password")
        if st.form_submit_button("Сменить пароль"):
            if new != repeat or len(new) < 12:
                st.error("Пароли должны совпадать и содержать не менее 12 символов")
            elif api("POST", "/auth/password", json={"current_password": old, "new_password": new}):
                st.session_state.clear()
                notice("Пароль изменён. Войдите заново.")


if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))
if "token" not in st.session_state:
    login_screen()
    st.stop()
with st.sidebar:
    st.markdown('<div class="brand">FORMA</div>', unsafe_allow_html=True)
    st.caption("FITNESS CENTER")
    st.divider()
    section = st.radio("Рабочее пространство", ["Обзор", *LABELS.values(), "Профиль"], label_visibility="collapsed")
    st.divider()
    st.caption(f"{st.session_state['user']['username']} · {st.session_state['user']['role']}")
    if st.button("Выйти", use_container_width=True):
        if api("POST", "/auth/logout") is not None:
            st.session_state.clear()
            st.rerun()
if section == "Обзор":
    overview()
elif section == "Профиль":
    profile()
else:
    resource_page(next(key for key, value in LABELS.items() if value == section))
