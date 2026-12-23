import copy
import importlib
import hashlib
import json
import re
import os
import time
import uuid
import zlib
import random
import calendar
import traceback
import datetime as dt
from collections.abc import Mapping
from zoneinfo import ZoneInfo

import requests
import pandas as pd
import altair as alt
import streamlit as st
from streamlit import config as st_config

APP_VERSION = "13.1"

# ========================= Настройки интерфейса =========================

st.set_page_config(page_title="Путь к миллиону", page_icon="💰")
# Тема: системный шрифт, спокойный фон, один акцентный цвет. Светлая и тёмная переключаются вслед за устройством.
THEME = {
    "theme.font": '-apple-system, BlinkMacSystemFont, "SF Pro Text", "Segoe UI", Roboto, system-ui, sans-serif',
    "theme.baseRadius": "12px", "theme.showWidgetBorder": False,
    "theme.light.primaryColor": "#007aff", "theme.light.backgroundColor": "#f2f2f7", "theme.light.secondaryBackgroundColor": "#e5e5ea",
    "theme.light.textColor": "#1c1c1e", "theme.light.borderColor": "#e3e3e8",
    "theme.dark.primaryColor": "#0a84ff", "theme.dark.backgroundColor": "#000000", "theme.dark.secondaryBackgroundColor": "#2c2c2e",
    "theme.dark.textColor": "#f5f5f7", "theme.dark.borderColor": "#38383a",
}
for option, value in THEME.items():
    try:
        if st_config.get_option(option) != value:
            st_config.set_option(option, value)
    except Exception:                                        # в другой версии Streamlit такой настройки может не быть
        pass

try:
    DARK = st.context.theme.type == "dark"
except Exception:
    DARK = False
PAGE_BG, CARD, FILL, INK, SOFT, LINE, TINT = (
    ("#000000", "#1c1c1e", "#2c2c2e", "#f5f5f7", "#98989f", "#38383a", "#0a84ff") if DARK
    else ("#f2f2f7", "#ffffff", "#e5e5ea", "#1c1c1e", "#6e6e73", "#e3e3e8", "#007aff")
)
STYLE = """
.block-container{padding:2.1rem 1rem 4rem;max-width:720px}
[data-testid=stHeader]{height:1.8rem;min-height:1.8rem;background:PAGE}
[data-testid=stVerticalBlock]{gap:.7rem}
.stApp h2{font-size:2rem;font-weight:700;letter-spacing:-.02em;padding:.4rem 0 1rem;line-height:1.2}
.stApp h4{font-size:1.25rem;font-weight:700;letter-spacing:-.01em;padding:1rem 0 1rem;line-height:1.25}
.stApp h5{font-size:.95rem;font-weight:600;color:SOFT;padding:.8rem 0 1rem;line-height:1.25}
[data-testid=stCaptionContainer],[data-testid=stCaptionContainer] p{color:SOFT;font-size:.85rem;line-height:1.35;opacity:1}

.st-key-nav{position:sticky;top:1.8rem;z-index:99;background:PAGE;margin:0 -1rem;padding:.15rem .5rem .35rem;width:calc(100% + 2rem)!important;max-width:none!important;flex-shrink:0;border-bottom:1px solid LINE}
.st-key-nav [role=radiogroup]{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:0;width:100%}
.st-key-nav button{border:0!important;background:none!important;color:SOFT!important;padding:.25rem 0!important;min-height:3rem;width:100%;border-radius:10px}
.st-key-nav button [data-testid=stMarkdownContainer] p{display:flex;flex-direction:column;align-items:center;gap:1px;font-size:.59rem;letter-spacing:-.015em;font-weight:500;line-height:1.2;white-space:nowrap;color:inherit}
.st-key-nav>div,.st-key-nav [data-testid=stPills],.st-key-nav [data-testid=stPills]>div{width:100%!important;max-width:none!important}
.st-key-nav button div,.st-key-nav button span{overflow:visible}
.st-key-nav button span:has(>span>[data-testid=stIconMaterial]){flex-direction:column;gap:1px}
.st-key-nav button [data-testid=stIconMaterial]{font-size:1.5rem;line-height:1.1;color:inherit}
.st-key-nav button[aria-checked=true]{color:TINT!important}

.st-key-add_mode [role=radiogroup]{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:0;background:FILL;border-radius:11px;padding:2px;width:100%}
.st-key-add_mode,.st-key-add_mode>div,.st-key-add_mode [data-testid=stPills]>div{width:100%!important;max-width:none!important}
.st-key-add_mode button{border:0!important;background:none!important;color:INK!important;border-radius:9px!important;min-height:2.1rem;width:100%}
.st-key-add_mode button[aria-checked=true]{background:PICK!important;font-weight:600;box-shadow:0 1px 3px rgba(0,0,0,.12)}
.st-key-entry_kind [role=radiogroup]{gap:.4rem}
.st-key-entry_kind [role=radiogroup] label{background:CARD;border-radius:999px;padding:.4rem .85rem;margin:0}
.st-key-entry_kind [data-testid=stRadioOption]>div>div:not([data-testid=stMarkdownContainer]){display:none}
.st-key-entry_kind [role=radiogroup] label:has(input:checked){background:TINT}
.st-key-entry_kind [role=radiogroup] label:has(input:checked) p{color:#fff}

.stButton button,.stDownloadButton button,.stFormSubmitButton button,[data-testid=stFileUploader] button{border:0;border-radius:12px;font-weight:500;min-height:2.6rem}
.stButton button[kind=secondary],.stDownloadButton button,.stFormSubmitButton button[kind=secondaryFormSubmit]{background:FILL;color:TINT}
.stButton button[kind=primary],.stFormSubmitButton button[kind=primaryFormSubmit]{background:TINT;color:#fff;font-weight:600}
.stButton button:disabled{opacity:.45}
.stButton button:active{opacity:.7}
[data-testid=stPills] button{border:0;background:FILL;color:INK;min-height:2.3rem}
[data-testid=stPills] button[aria-checked=true],[data-testid=stPills] button[aria-pressed=true]{background:TINT;color:#fff}

[data-testid=stMetric]{background:CARD;border-radius:16px;padding:.8rem .95rem;height:100%}
[data-testid=stMetricLabel] p{color:SOFT;font-size:.85rem;white-space:normal}
[data-testid=stMetricValue]{font-size:1.55rem;font-weight:700;letter-spacing:-.02em}
[data-testid=stMetricDelta]{font-size:.8rem;background:none!important;padding:0;white-space:normal}
[data-testid=stMetricDelta] svg,[data-testid=stMetricDeltaIcon-Up],[data-testid=stMetricDeltaIcon-Down]{display:none}
[data-testid=stMetricDelta] *{white-space:normal!important;overflow:visible!important}
.st-key-goal_card [data-testid=stMetric]{padding:0;background:none}
.st-key-goal_card [data-testid=stMetricValue]{font-size:2.3rem}
[data-testid=stHorizontalBlock]:has([data-testid=stMetric]){flex-wrap:wrap;gap:.7rem}
[data-testid=stHorizontalBlock]:has([data-testid=stMetric])>[data-testid=stColumn]{flex:1 1 calc(50% - .35rem);min-width:calc(50% - .35rem);width:calc(50% - .35rem)}

[data-testid=stExpander] details{border:0;background:CARD;border-radius:14px}
[data-testid=stExpander] summary{padding:.7rem .95rem}
[data-testid=stForm],[class*=st-key-card_],[class*=st-key-shotcard_]{border:0;background:CARD;border-radius:16px;padding:1rem}
[class*=st-key-chart_]{background:CARD;border-radius:16px;padding:.9rem .7rem .3rem}
[data-testid=stDataFrame],[data-testid=stDataFrameResizable]{border-radius:14px;overflow:hidden}
[data-testid=stAlertContainer]{border-radius:14px;border:0}
[data-testid=stFileUploaderDropzone]{background:CARD;border-radius:16px;border:0}
[data-testid=stNumberInputContainer] button{background:none}

[class*=st-key-list_]{background:CARD;border-radius:16px;padding:.15rem .95rem;gap:0!important}
[class*=st-key-line_],[class*=st-key-shotline_] [data-testid=stHorizontalBlock],[class*=st-key-shotline_] [data-testid=stLayoutWrapper]>div{flex-wrap:nowrap!important}
[class*=st-key-line_],[class*=st-key-shotline_]{border-bottom:1px solid LINE;padding:.45rem 0}
[class*=st-key-list_]>*:last-child[class*=st-key-line_],[class*=st-key-list_]>*:last-child[class*=st-key-shotline_],[class*=st-key-list_]>*:last-child [class*=st-key-line_],[class*=st-key-list_]>*:last-child [class*=st-key-shotline_]{border-bottom:0}
[class*=st-key-del_] button,[class*=st-key-shot_del_] button,[class*=st-key-delete_exp_] button,[class*=st-key-delete_saving_] button{background:none!important;color:SOFT!important;min-height:2rem;padding:0 .4rem}
[class*=st-key-shot_edit_] button{min-height:2rem;padding:0 .7rem}
"""
for name, color in {"PAGE": PAGE_BG, "CARD": CARD, "FILL": FILL, "INK": INK, "SOFT": SOFT, "LINE": LINE, "TINT": TINT, "PICK": "#636366" if DARK else "#ffffff"}.items():
    STYLE = re.sub(rf"\b{name}\b", color, STYLE)
st.html(f"<style>{STYLE}</style>")

GREEN, RED, BLUE = ("#30d158", "#ff453a", "#0a84ff") if DARK else ("#34c759", "#ff3b30", "#007aff")

G0 = {
    "Обязательные": [
        "Ипотека", "Кварплата", "Связь", "Страховка",
        "Родителям долг за ремонт и квартиру", "Учеба в вузе",
    ],
    "Еда": ["Продукты", "Обед на работе", "Кафе", "Кофе", "Алкоголь"],
    "Транспорт": ["Проезд на работу", "Транспорт", "Такси"],
    "Здоровье и уход": ["Здоровье", "Гигиена", "Стрижка"],
    "Семья": ["Важное для любимой", "Подарки"],
    "Досуг и покупки": [
        "Развлечения", "Досуг", "Отпуск", "Подписка",
        "Одежда", "Гаджеты и техника",
    ],
    "Прочее": ["Дом", "Другое", "Образование"],
}
MANDATORY = "Обязательные"          # группа обязательных платежей: её ты задаёшь сам в разделе «Группы»
NEW_CATEGORY = "__new__"
NEW_GROUP = "➕ Новая группа…"
COLOR_EMOJI = {
    "Зелёный": "🟩", "Синий": "🟦", "Красный": "🟥", "Оранжевый": "🟧", "Жёлтый": "🟨",
    "Фиолетовый": "🟪", "Розовый": "🌸", "Бирюзовый": "💠", "Серый": "⬜", "Коричневый": "🟫",
}
AXIS = alt.Axis(labelExpr="replace(format(datum.value, ',.0f'), /,/g, ' ')", tickCount=4, domain=False, ticks=False)      # 10 000 вместо 10,000
MN = ["янв", "фев", "мар", "апр", "май", "июн", "июл", "авг", "сен", "окт", "ноя", "дек"]

ICONS = [
    "🛒", "🍽️", "🍕", "☕", "🍺", "🥦", "🚌", "🚇", "🚕", "🚗", "⛽", "🏠", "💡", "📱", "🛡️", "🎓",
    "📚", "💊", "🧴", "💇", "👗", "🎁", "❤️", "🎬", "🎮", "✈️", "🏖️", "📺", "💻", "🔧", "🐶", "👶",
    "💰", "🏦", "📦", "🧾", "🏋️", "🧹", "🤝", "🏷️",
]
COLORS = {
    "Зелёный": "#10b981", "Синий": "#3b82f6", "Красный": "#ef4444", "Оранжевый": "#f97316",
    "Жёлтый": "#eab308", "Фиолетовый": "#8b5cf6", "Розовый": "#ec4899", "Бирюзовый": "#14b8a6",
    "Серый": "#6b7280", "Коричневый": "#92400e",
}
DEFAULT_ICON = {
    "Продукты": "🛒", "Обед на работе": "🍽️", "Кафе": "🍕", "Кофе": "☕", "Алкоголь": "🍺",
    "Проезд на работу": "🚌", "Транспорт": "🚇", "Такси": "🚕", "Ипотека": "🏠", "Кварплата": "💡",
    "Связь": "📱", "Страховка": "🛡️", "Учеба в вузе": "🎓", "Здоровье": "💊", "Гигиена": "🧴",
    "Стрижка": "💇", "Одежда": "👗", "Подарки": "🎁", "Важное для любимой": "❤️", "Развлечения": "🎬",
    "Досуг": "🎮", "Отпуск": "✈️", "Подписка": "📺", "Гаджеты и техника": "💻", "Дом": "🔧",
    "Другое": "🏷️", "Образование": "📚", "Родителям долг за ремонт и квартиру": "🤝",
}
GROUP_COLOR = {
    "Обязательные": "Серый", "Еда": "Оранжевый", "Транспорт": "Синий", "Здоровье и уход": "Бирюзовый",
    "Семья": "Розовый", "Досуг и покупки": "Фиолетовый", "Прочее": "Зелёный",
}


def sec(key):
    try:
        return st.secrets[key]
    except Exception:
        return None


def money(value):
    try:
        return f"{float(value):,.0f} ₽".replace(",", " ")
    except (TypeError, ValueError):
        return "0 ₽"


def month_label(month):
    try:
        return f"{MN[int(month[5:7]) - 1]} {month[2:4]}"
    except Exception:
        return str(month)


def month_before(year, month):
    return (year - 1, 12) if month == 1 else (year, month - 1)


def month_range(start, end):
    y, m = start.year, start.month
    while (y, m) <= (end.year, end.month):
        yield f"{y}-{m:02d}"
        m += 1
        if m > 12:
            y, m = y + 1, 1


# ========================= Авторизация =========================

password = sec("password")
if password and not st.session_state.get("ok"):
    with st.form("login"):
        entered = st.text_input("Пароль", type="password", key="login_password")
        if st.form_submit_button("Войти", type="primary"):
            if entered.strip() == str(password).strip():
                st.session_state.ok = True
                st.rerun()
            else:
                st.error("Неверный пароль")
    st.stop()


# ========================= Хранилище: Яндекс.Диск или LOCAL_DEV =========================

LOCAL = os.environ.get("LOCAL_DEV")


def local_now():
    """Текущее время у пользователя. Сервер Streamlit живёт по UTC: без этого ночью «сегодня» было бы вчерашним днём."""
    if LOCAL:
        return dt.datetime.now()
    for zone in (getattr(st.context, "timezone", None), "Europe/Moscow"):
        try:
            return dt.datetime.now(ZoneInfo(zone)).replace(tzinfo=None)
        except Exception:
            continue
    return (dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)).replace(tzinfo=None)


def local_today():
    return local_now().date()


YANDEX_API = "https://cloud-api.yandex.net/v1/disk"


def yandex_token():
    token = sec("yandex_token")
    if token:
        return token
    try:  # токен мог случайно оказаться внутри какого-то блока [...] в Secrets
        for key in st.secrets.keys():
            sub = st.secrets[key]
            if isinstance(sub, Mapping) and sub.get("yandex_token"):
                return sub.get("yandex_token")
    except Exception:
        pass
    return None


def yandex_headers():
    token = yandex_token()
    if not token:
        raise RuntimeError("Не задан yandex_token в Secrets")
    return {"Authorization": "OAuth " + str(token)}


def local_path(path):
    full = os.path.join(LOCAL, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    return full


RETRY_STATUSES = (429, 500, 502, 503, 504)
RETRY_DELAYS = (1, 2, 4)      # паузы между повторами при временных сбоях Яндекс.Диска, сек.


def ycall(method, url, **kwargs):
    """Запрос к Яндекс.Диску с повторами при временных сбоях (503, 429, обрыв связи)."""
    response, last_error = None, None
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            response = getattr(requests, method)(url, **kwargs)
            if response.status_code not in RETRY_STATUSES:
                return response
        except (requests.ConnectionError, requests.Timeout) as error:
            last_error, response = error, None
        if attempt < len(RETRY_DELAYS):
            time.sleep(RETRY_DELAYS[attempt])
    if response is not None:
        return response
    raise last_error


def sget(path):
    if LOCAL:
        full = os.path.join(LOCAL, path)
        if not os.path.exists(full):
            return None
        with open(full, "r", encoding="utf-8") as file:
            return json.load(file)

    response = ycall(
        "get", YANDEX_API + "/resources/download",
        params={"path": "app:/" + path}, headers=yandex_headers(), timeout=20,
    )
    if response.status_code == 404:
        return None
    response.raise_for_status()

    download = ycall("get", response.json()["href"], timeout=30)
    download.raise_for_status()
    return download.json()


def sput(path, value):
    payload = json.dumps(value, ensure_ascii=False, indent=2).encode("utf-8")

    if LOCAL:
        with open(local_path(path), "wb") as file:
            file.write(payload)
        return

    folder = path.split("/")[0] if "/" in path else None
    ready = st.session_state.setdefault("yandex_dirs", set())
    if folder and folder not in ready:
        mkdir = ycall(
            "put", YANDEX_API + "/resources",
            params={"path": "app:/" + folder}, headers=yandex_headers(), timeout=20,
        )
        if mkdir.status_code not in (201, 202, 409):
            mkdir.raise_for_status()
        ready.add(folder)

    # Ссылка для загрузки одноразовая: при сбое запрашиваем новую и повторяем всю пару запросов.
    last_error = None
    for attempt in range(len(RETRY_DELAYS) + 1):
        try:
            response = requests.get(
                YANDEX_API + "/resources/upload",
                params={"path": "app:/" + path, "overwrite": "true"},
                headers=yandex_headers(), timeout=20,
            )
            response.raise_for_status()
            upload = requests.put(response.json()["href"], data=payload, timeout=60)
            upload.raise_for_status()
            return
        except Exception as error:
            last_error = error
            status = getattr(getattr(error, "response", None), "status_code", None)
            if status is not None and status not in RETRY_STATUSES:
                raise                       # например, 401/403 — повторять бессмысленно
            if attempt < len(RETRY_DELAYS):
                time.sleep(RETRY_DELAYS[attempt])
    raise last_error


def slist(folder="backups"):
    if LOCAL:
        full = os.path.join(LOCAL, folder)
        if not os.path.isdir(full):
            return []
        return sorted([name for name in os.listdir(full) if name.endswith(".json")], reverse=True)

    response = ycall(
        "get", YANDEX_API + "/resources",
        params={"path": "app:/" + folder, "limit": 1000, "sort": "-name"},
        headers=yandex_headers(), timeout=20,
    )
    if response.status_code == 404:
        return []
    response.raise_for_status()
    return [
        item["name"]
        for item in response.json().get("_embedded", {}).get("items", [])
        if item.get("type") == "file" and item.get("name", "").endswith(".json")
    ]


# ========================= Логи (папка logs на Яндекс.Диске) =========================

def log(event, **info):
    """Копит события сессии. Пароли и токены в логи не попадают."""
    entry = {"ts": local_now().isoformat(timespec="seconds"), "e": event, **info}
    events = st.session_state.setdefault("log_all", [])
    events.append(entry)
    del events[:-2000]
    st.session_state["log_dirty"] = True


def flush_logs():
    """Пишет лог сессии в logs/<дата>_<id>.json. Сбой логов никогда не ломает приложение."""
    if not st.session_state.get("log_dirty"):
        return True
    try:
        sid = st.session_state.setdefault("sid", uuid.uuid4().hex[:8])
        started = st.session_state.setdefault("sid_date", str(local_today()))
        sput(
            f"logs/{started}_{sid}.json",
            {"app": APP_VERSION, "sid": sid, "date": started, "events": st.session_state.get("log_all", [])},
        )
        st.session_state["log_dirty"] = False
        return True
    except Exception:
        return False


def uid():
    """Уникальный id: время в мс × 1000 + счётчик (раньше при пакетной загрузке id совпадали)."""
    now = int(time.time() * 1000) * 1000 + random.randint(0, 99)
    value = max(now, st.session_state.get("last_uid", 0) + 1)
    st.session_state["last_uid"] = value
    return value


def fix_ids(entries):
    """Убирает дубли и пустые id (в старых данных после импорта они могли повторяться)."""
    seen, top = set(), 0
    for entry in entries:
        try:
            top = max(top, int(entry.get("id")))
        except (TypeError, ValueError):
            pass
    for entry in entries:
        try:
            value = int(entry.get("id"))
        except (TypeError, ValueError):
            value = None
        if value is None or value in seen:
            top += 1
            value = top
        entry["id"] = value
        seen.add(value)


def default_data():
    return {
        "v": 2, "rev": 0, "cfg": {},
        "cats": {category: group for group, categories in G0.items() for category in categories},
        "bud": {}, "rec": [], "exp": [], "sav": [], "inc": {}, "trash": [], "style": {}, "rules": {}, "hidden": {},
    }


def migrate(data):
    """Дополняет старые версии структуры и исправляет безопасные значения."""
    if not isinstance(data, dict):
        data = default_data()

    result = dict(data)
    result.setdefault("cfg", {})
    cfg_local = result["cfg"] if isinstance(result["cfg"], dict) else {}
    result["cfg"] = cfg_local

    today_date = local_today()
    cfg_local.setdefault("goal", 1_000_000)
    cfg_local.setdefault("income", 149_600)
    cfg_local.setdefault("cap", 90_000)
    cfg_local.setdefault("pct", cfg_local.get("rate", 25))
    cfg_local.setdefault("srate", 0.0)
    cfg_local.setdefault("frm", str(today_date))
    cfg_local.setdefault("start", 0.0)
    cfg_local.setdefault("sdate", cfg_local["frm"])

    defaults = {
        "cats": {category: group for group, categories in G0.items() for category in categories},
        "bud": {}, "rec": [], "exp": [], "sav": [], "inc": {}, "trash": [], "style": {}, "rules": {}, "hidden": {}, "rev": 0,
    }
    for key, value in defaults.items():
        result.setdefault(key, value)

    for entry in result["exp"]:
        entry.setdefault("t", "e")
        entry.setdefault("n", "")
    for entry in result["sav"]:
        entry.setdefault("n", "")
    fix_ids(result["exp"])
    fix_ids(result["sav"])
    for index, item in enumerate(result["rec"]):
        if isinstance(item, dict):
            item.setdefault("id", int(time.time() * 1000) * 1000 + index)

    result["v"] = 2
    return result


def _merge_lists(base, local, remote):
    """Трёхстороннее слияние списков записей по id: что я не менял — беру из облака, что менял — оставляю моё."""
    key = lambda item: (str(item.get("k")) if "e" in item else "", str(item.get("id")))    # в корзине номер траты и накопления может совпасть
    base_map = {key(x): x for x in (base or []) if isinstance(x, dict)}
    local_map = {key(x): x for x in local if isinstance(x, dict)}
    remote_map = {key(x): x for x in remote if isinstance(x, dict)}
    out = {}
    for entry_id in list(local_map) + [k for k in remote_map if k not in local_map]:
        mine, theirs, was = local_map.get(entry_id), remote_map.get(entry_id), base_map.get(entry_id)
        if mine is not None and theirs is not None:
            out[entry_id] = theirs if (was is not None and mine == was) else mine
        elif mine is not None:                      # нет в облаке
            if was is None or mine != was:          # новая или изменённая мной — не теряем
                out[entry_id] = mine
        elif theirs is not None:                    # нет у меня
            if was is None:                         # новая из облака
                out[entry_id] = theirs
            elif theirs != was:                     # я удалил, но в облаке её правили — оставляем
                out[entry_id] = theirs
    return list(out.values())


def _merge_dicts(base, local, remote):
    base = base or {}
    out = {}
    for name in list(remote) + [k for k in local if k not in remote]:
        in_l, in_r = name in local, name in remote
        was = base.get(name, None)
        if in_l and in_r:
            out[name] = remote[name] if (name in base and local[name] == was) else local[name]
        elif in_l:
            if name not in base or local[name] != was:
                out[name] = local[name]
        elif name not in base or remote[name] != was:
            out[name] = remote[name]
    return out


def merge(local_data, remote_data, base_data=None):
    """Объединяет версии данных. С base_data (снимок на момент загрузки) слияние трёхстороннее:
    устаревшая вкладка больше не затирает чужие правки; свои изменения не теряются."""
    local_data = migrate(local_data)
    remote_data = migrate(remote_data)
    base_data = migrate(base_data) if isinstance(base_data, dict) else None
    out = dict(local_data)
    get_base = lambda key: base_data[key] if base_data is not None else None

    # без снимка (старый режим) удалённое из корзины исключаем только при совпадении id, суммы и даты
    trashed = {}
    for item in local_data["trash"] + remote_data["trash"]:
        if isinstance(item, dict) and "id" in item:
            trashed[(item.get("k"), str(item["id"]))] = (str(item.get("e", {}).get("d")), item.get("e", {}).get("a"))

    for key in ("exp", "sav"):
        if base_data is not None:
            merged = _merge_lists(get_base(key), local_data[key], remote_data[key])
            # автоплатёж, который на другом устройстве уже списан и удалён, не появляется снова
            gone = lambda data: {str(x.get("id")) for x in data["trash"] if isinstance(x, dict) and x.get("k") == key}
            dropped = gone(remote_data) - gone(base_data) - {str(x.get("id")) for x in base_data[key]}
            merged = [entry for entry in merged if str(entry.get("id")) not in dropped]
        else:
            combined = {str(entry.get("id")): entry for entry in local_data[key]}
            for entry in remote_data[key]:
                entry_id = str(entry.get("id"))
                if entry_id not in combined and trashed.get((key, entry_id)) != (str(entry.get("d")), entry.get("a")):
                    combined[entry_id] = entry
            merged = list(combined.values())
        out[key] = sorted(merged, key=lambda entry: (str(entry.get("d", "")), int(entry.get("id", 0))))

    if base_data is not None:
        out["trash"] = _merge_lists(get_base("trash"), local_data["trash"], remote_data["trash"])[-500:]
        out["rec"] = _merge_lists(get_base("rec"), local_data["rec"], remote_data["rec"])
        for key in ("inc", "cats", "bud", "style", "rules", "hidden", "cfg"):
            out[key] = _merge_dicts(get_base(key), local_data[key], remote_data[key])
    else:
        trash_by_id = {}
        for item in remote_data["trash"] + local_data["trash"]:
            if isinstance(item, dict) and "id" in item:
                trash_by_id[(item.get("k"), str(item["id"]))] = item
        out["trash"] = list(trash_by_id.values())[-500:]
        for key in ("inc", "cats", "bud", "style", "rules", "hidden", "cfg"):
            out[key] = {**remote_data[key], **local_data[key]}
        out["rec"] = local_data["rec"]
    out["rev"] = max(local_data.get("rev", 0), remote_data.get("rev", 0))
    return out


# ========================= Первичная загрузка =========================

if "D" not in st.session_state:
    load_started = time.time()
    st.session_state["sid"] = uuid.uuid4().hex[:8]
    st.session_state["sid_date"] = str(local_today())
    log("session_start", app=APP_VERSION, streamlit=st.__version__, storage="local" if LOCAL else "yandex")

    if not (LOCAL or yandex_token()):
        try:
            found_keys = ", ".join(st.secrets.keys())
        except Exception:
            found_keys = "секретов нет"
        st.error(
            "Не задан доступ к Яндекс.Диску: в Secrets нет `yandex_token`. "
            "Он должен стоять в самом верху, ДО любой строки вида `[...]`. "
            f"Сейчас видны ключи: {found_keys or '—'}"
        )
        st.stop()

    try:
        loaded = sget("data.json")
        if loaded is None:
            backup_names = slist()
            if backup_names:
                loaded = sget("backups/" + backup_names[0])
                st.session_state.note = "Основной файл не найден — загружена последняя резервная копия."
                log("load_from_backup", name=backup_names[0])
    except Exception as error:
        log("load_fail", error=str(error)[:300])
        flush_logs()
        st.error(f"Не удалось прочитать хранилище: {error}. Данные не изменены.")
        if st.button("Повторить загрузку", key="retry_load"):
            st.rerun()
        st.stop()

    st.session_state.D = migrate(loaded if loaded else default_data())
    st.session_state.base = (loaded or {}).get("rev", 0)
    st.session_state["snap"] = copy.deepcopy(st.session_state.D)
    _w = (loaded or {}).get("_w")
    if isinstance(_w, dict) and _w.get("rev") != (loaded or {}).get("rev"):
        log("foreign_write", file_rev=(loaded or {}).get("rev"), mark_rev=_w.get("rev"), mark_v=_w.get("v"), mark_ts=_w.get("ts"))
        st.session_state["note"] = (
            f"⚠️ Последнюю запись данных (версия {(loaded or {}).get('rev')}) сделала другая копия приложения без метки, "
            f"а не эта (последняя метка: версия {_w.get('v')}, {str(_w.get('ts', ''))[:16]}). "
            "Где-то запущена старая копия приложения — останови её на share.streamlit.io, иначе она может возвращать старые суммы."
        )
    log("load_ok", ms=int((time.time() - load_started) * 1000), exp=len(st.session_state.D["exp"]),
        sav=len(st.session_state.D["sav"]), rev=st.session_state.base)


D = st.session_state.D
cfg = D["cfg"]

if st.session_state.get("note"):
    st.warning(st.session_state.pop("note"))


def save():
    """Сохраняет данные, делает резервную копию предыдущей версии и пишет лог."""
    started = time.time()
    try:
        remote = sget("data.json")
        current = st.session_state.D

        if remote and remote.get("rev", 0) != st.session_state.get("base", 0):
            current = merge(current, remote, st.session_state.get("snap"))
            st.session_state.D = current
            log("merge_conflict", remote_rev=remote.get("rev"), base=st.session_state.get("base"),
                gap=remote.get("rev", 0) - st.session_state.get("base", 0))
            st.info("Данные изменились на другом устройстве — записи объединены.")

        if remote:
            backup_name = local_now().strftime("%Y%m%d_%H%M%S_%f") + ".json"
            sput("backups/" + backup_name, remote)

        current["rev"] = (remote or {}).get("rev", 0) + 1
        current["_w"] = {"v": APP_VERSION, "sid": st.session_state.get("sid", ""), "rev": current["rev"],
                         "ts": local_now().isoformat(timespec="seconds")}
        sput("data.json", current)
        st.session_state.base = current["rev"]
        st.session_state["snap"] = copy.deepcopy(current)
        st.session_state["unsaved"] = False
        log("save_ok", ms=int((time.time() - started) * 1000), rev=current["rev"], exp=len(current["exp"]), sav=len(current["sav"]))
        flush_logs()
        return True

    except Exception as error:
        st.session_state["unsaved"] = True
        log("save_fail", error=str(error)[:300])
        flush_logs()
        st.error(
            f"НЕ СОХРАНЕНО: {str(error)[:200]}. Приложение уже пробовало несколько раз. "
            "Изменения остались в приложении: не закрывай страницу и нажми «Повторить сохранение» "
            "(кнопка появится вверху после обновления экрана) или внеси любое другое изменение."
        )
        return False


def commit():
    if save():
        st.rerun()
    st.stop()


def add(kind, via="manual", entry_id=None, **values):
    new_entry = {"id": entry_id or uid(), **values}
    D[kind].append(new_entry)
    D[kind].sort(key=lambda item: (str(item.get("d", "")), int(item.get("id", 0))))
    try:
        days_back = (local_today() - dt.date.fromisoformat(str(values.get("d")))).days
    except ValueError:
        days_back = None
    log("entry_add", kind=kind, type=values.get("t") or values.get("k"), cat=values.get("c"),
        amount=values.get("a"), via=via, comment=bool(values.get("n")), days_back=days_back)
    return new_entry


def trash(kind, entry):
    if entry in D[kind]:
        D[kind].remove(entry)
        D["trash"].append({
            "id": entry["id"], "k": kind, "e": entry,
            "ts": local_now().isoformat(timespec="seconds"),
        })
        D["trash"] = D["trash"][-500:]
        log("entry_delete", kind=kind, cat=entry.get("c"), amount=entry.get("a"))


# ========================= Подготовка данных и расчёты =========================

today = local_today()
one_day = dt.timedelta(days=1)
current_month = today.strftime("%Y-%m")


def safe_date(value, fallback):
    try:
        return dt.date.fromisoformat(str(value))
    except (TypeError, ValueError):
        return fallback


def safe_float(value, fallback=0.0):
    try:
        number = float(value)
        return number if pd.notna(number) else fallback
    except (TypeError, ValueError):
        return fallback


cfg["goal"] = max(1.0, safe_float(cfg.get("goal"), 1_000_000))
cfg["income"] = max(0.0, safe_float(cfg.get("income"), 149_600))
cfg["cap"] = max(0.0, safe_float(cfg.get("cap"), 90_000))
cfg["pct"] = min(100.0, max(0.0, safe_float(cfg.get("pct"), 25)))
cfg["srate"] = max(0.0, safe_float(cfg.get("srate"), 0))
cfg["start"] = max(0.0, safe_float(cfg.get("start"), 0))

start_month_date = min(safe_date(cfg.get("frm"), today), today)
cfg["frm"] = str(start_month_date)
cfg["sdate"] = str(safe_date(cfg.get("sdate"), start_month_date))


def apply_recurring_payments():
    """Добавляет регулярные платежи в расходы в их день месяца (после наступления дня)."""
    changed = False

    for recurring in D["rec"]:
        try:
            last_text = recurring.get("last")
            if not isinstance(last_text, str) or not re.fullmatch(r"\d{4}-\d{2}", last_text):
                year, month = month_before(today.year, today.month)
            else:
                year, month = map(int, last_text.split("-"))

            day_number = min(31, max(1, int(recurring["day"])))
            amount = float(recurring["a"])
            if amount <= 0:
                continue

            while (year, month) < (today.year, today.month):
                year, month = (year + 1, 1) if month == 12 else (year, month + 1)
                payment_date = dt.date(year, month, min(day_number, calendar.monthrange(year, month)[1]))
                if payment_date > today:
                    break

                note = ("авто " + str(recurring.get("n", ""))).strip()
                duplicate = any(
                    entry.get("t", "e") == "e" and entry.get("n", "") == note
                    and entry.get("c") == recurring["c"] and entry.get("d") == str(payment_date)
                    and abs(safe_float(entry.get("a")) - amount) < 0.001
                    for entry in D["exp"]
                )
                # номер зависит только от платежа и месяца: два устройства создают одну и ту же запись, а не две
                auto_id = 4 * 10**15 + zlib.crc32(str(recurring.get("id")).encode()) % 10**8 * 10**6 + year * 100 + month
                if not duplicate and auto_id not in {entry["id"] for entry in D["exp"]}:
                    add("exp", via="recurring", entry_id=auto_id, d=str(payment_date), c=recurring["c"], a=amount, n=note, t="e")

                recurring["last"] = f"{year}-{month:02d}"
                changed = True

        except (KeyError, TypeError, ValueError):
            continue

    if changed:
        commit()


apply_recurring_payments()


def make_frame(rows, columns):
    frame = pd.DataFrame(rows, columns=columns)
    if frame.empty:
        frame["d"] = pd.Series(dtype="object")
        frame["a"] = pd.Series(dtype="float64")
        frame["m"] = pd.Series(dtype="object")
        return frame

    frame["d"] = pd.to_datetime(frame["d"], errors="coerce").dt.date
    frame["a"] = pd.to_numeric(frame["a"], errors="coerce").fillna(0.0)
    frame = frame.dropna(subset=["d"]).copy()
    frame["m"] = pd.to_datetime(frame["d"]).dt.strftime("%Y-%m")
    return frame


F = make_frame(D["exp"], ["id", "d", "c", "a", "n", "t"])
F["t"] = F["t"].fillna("e")
F["n"] = F["n"].fillna("")
F["g"] = F["c"].map(D["cats"]).fillna("Прочее")

S = make_frame(D["sav"], ["id", "d", "a", "k", "n"])
S["n"] = S["n"].fillna("")

E = F[F["t"] == "e"].copy()
C = F[F["t"] == "cb"].copy()
I = F[F["t"] == "in"].copy()

# Обязательные траты — это категории из группы «Обязательные» (ты сам отмечаешь их в разделе «Группы»).
# Регулярность платежа сама по себе обязательной его НЕ делает. Крупные обязательные платежи платятся раз в месяц,
# поэтому в прогнозы и темпы их не «размножаем».
if E.empty:
    E["reg"] = pd.Series(dtype=bool)
else:
    E["reg"] = E["g"] == MANDATORY
EV = E[~E["reg"]].copy()          # обычные (переменные) траты


def sum_between(frame, start, end):
    if frame.empty:
        return 0.0
    return float(frame.loc[(frame["d"] >= start) & (frame["d"] <= end), "a"].sum())


monthly = {}
carry = 0.0
for month in month_range(start_month_date, today):
    base_income = safe_float(D["inc"].get(month, cfg["income"]), cfg["income"])
    extra_income = float(I.loc[I["m"] == month, "a"].sum())
    income_total = base_income + extra_income
    planned_saving = income_total * cfg["pct"] / 100.0

    expenses = float(E.loc[E["m"] == month, "a"].sum())
    saved_percent = float(S.loc[(S["m"] == month) & (S["k"] == "p25"), "a"].sum())
    other_saving = float(S.loc[(S["m"] == month) & S["k"].isin(["rest", "bonus"]), "a"].sum())
    withdrawals = float(S.loc[(S["m"] == month) & (S["k"] == "wd"), "a"].sum())

    cash = carry + income_total - expenses - saved_percent - other_saving + withdrawals
    amount_to_save = max(0.0, planned_saving - saved_percent)

    monthly[month] = {
        "base": base_income, "ex": extra_income, "inc": income_total, "pl": planned_saving,
        "sp": expenses, "p25": saved_percent, "need": amount_to_save,
        "rest": cash - amount_to_save, "cin": carry,
    }
    carry = cash

mc = monthly.get(current_month, {
    "base": cfg["income"], "ex": 0.0, "inc": cfg["income"],
    "pl": cfg["income"] * cfg["pct"] / 100, "sp": 0.0,
    "p25": 0.0, "need": cfg["income"] * cfg["pct"] / 100,
    "rest": 0.0, "cin": 0.0,
})


def pending_mandatory():
    """Регулярные платежи из группы «Обязательные», которые в этом месяце ещё не списаны."""
    items = []
    for recurring in D["rec"]:
        try:
            if (
                D["cats"].get(str(recurring.get("c"))) == MANDATORY
                and str(recurring.get("last")) != current_month
                and float(recurring["a"]) > 0
            ):
                items.append(recurring)
        except (KeyError, TypeError, ValueError):
            continue
    return items


pending = pending_mandatory()
reserve = sum(safe_float(item.get("a")) for item in pending)
rest_net = mc["rest"] - reserve     # реальный остаток: уже вычтены обязательные платежи месяца


def savings_engine(until):
    flows = [(safe_date(cfg["sdate"], today), cfg["start"])]
    flows += [(row.d, -float(row.a) if row.k == "wd" else float(row.a)) for row in S.itertuples()]
    flows += [(row.d, float(row.a)) for row in C.itertuples()]
    flows = sorted((date, amount) for date, amount in flows if date <= until)

    if not flows:
        return 0.0, 0.0

    rate_per_day = cfg["srate"] / 100.0 / 365.0
    balance_value = principal_value = 0.0
    index = 0
    date = flows[0][0]

    while date <= until:
        balance_value *= 1.0 + rate_per_day
        while index < len(flows) and flows[index][0] == date:
            balance_value += flows[index][1]
            principal_value += flows[index][1]
            index += 1
        date += one_day

    return balance_value, principal_value


balance, principal = savings_engine(today)
interest = balance - principal
daily_rate = cfg["srate"] / 100.0 / 365.0
year_interest = balance * ((1.0 + daily_rate) ** 365 - 1.0)

first_expense = F["d"].min() if not F.empty else today
window_days = min(30, max(1, (today - first_expense).days + 1))
window_start = today - dt.timedelta(days=window_days - 1)
variable_daily = sum_between(EV, window_start, today) / window_days          # обычные траты в день
history_months = min(3.0, max(1.0, (today - first_expense).days / 30.4))
mandatory_rec = [item for item in D["rec"] if isinstance(item, dict) and D["cats"].get(str(item.get("c"))) == MANDATORY]
mandatory_rec_categories = {str(item.get("c")) for item in mandatory_rec}
regular_other = float(E.loc[
    E["reg"] & (E["d"] >= today - dt.timedelta(days=90)) & ~E["c"].isin(mandatory_rec_categories), "a"
].sum()) / history_months
regular_monthly = sum(safe_float(item.get("a")) for item in mandatory_rec) + regular_other   # обязательные: раз в месяц
cashback_monthly = sum_between(C, window_start, today) / window_days * 30.4
monthly_expenses_est = variable_daily * 30.4 + regular_monthly
monthly_addition = max(mc["inc"] - monthly_expenses_est, 0.0) + cashback_monthly

days_in_current = calendar.monthrange(today.year, today.month)[1]
regular_spent_month = float(E.loc[(E["m"] == current_month) & E["reg"], "a"].sum())
variable_limit_month = max(cfg["cap"] - regular_spent_month - reserve, 0.0)   # лимит на обычные траты месяца
daily_limit = variable_limit_month / days_in_current if cfg["cap"] else 0.0

# «Поощрение»: сколько обычных трат сэкономлено относительно плана на сегодня и какую сумму разумно отложить сверху.
variable_spent_month = float(EV.loc[EV["m"] == current_month, "a"].sum())
pace_plan_today = variable_limit_month * today.day / days_in_current
saved_vs_plan = max(pace_plan_today - variable_spent_month, 0.0)
bonus_done = float(S.loc[(S["m"] == current_month) & (S["k"] == "bonus"), "a"].sum())   # поощрения этого месяца уже отложены
bonus_suggestion = min(max(saved_vs_plan - bonus_done, 0.0), max(rest_net, 0.0))
bonus_suggestion = float(int(bonus_suggestion // 100 * 100)) if bonus_suggestion >= 100 else 0.0

projected_balance = balance
months_to_goal = 0
while (
    projected_balance < cfg["goal"]
    and months_to_goal < 240
    and (monthly_addition > 0 or daily_rate > 0)
):
    projected_balance = projected_balance * ((1.0 + daily_rate) ** 30.4) + monthly_addition
    months_to_goal += 1


# Прогноз на год вперёд: ежемесячно добавляем свободные деньги, на всё начисляются проценты.
year_balance, year_contributions = balance, 0.0
for _ in range(12):
    year_balance = year_balance * ((1.0 + daily_rate) ** 30.4) + monthly_addition
    year_contributions += monthly_addition
year_interest_total = year_balance - balance - year_contributions       # проценты за год с учётом будущих взносов


def set_amount(value):
    st.session_state["add_amount"] = value


def goto_bonus(amount):
    """Переход на «Внести» → «Поощрение» с подставленной суммой (вызывается как обработчик кнопки)."""
    st.session_state["nav"] = "➕ Внести"
    st.session_state["entry_kind"] = "Поощрение"
    st.session_state["add_amount"] = float(amount) if amount else None


def add_to_amount(step_value):
    st.session_state["add_amount"] = float(st.session_state.get("add_amount") or 0) + step_value


def typical_amounts(category, limit=4):
    """Самые частые суммы трат этой категории (для подстановки одним нажатием)."""
    rows = E[E["c"] == category]
    if rows.empty:
        return []
    recent = rows[rows["d"] >= today - dt.timedelta(days=180)]
    source = recent if len(recent) >= 3 else rows
    stats = source.assign(r=source["a"].round(2)).groupby("r").agg(n=("a", "size"), last=("d", "max")).sort_values(["n", "last"], ascending=False)
    return [float(value) for value in stats.index[:limit]]


def motivation_messages():
    messages = []
    today_spend = sum_between(EV, today, today)
    if today_spend > daily_limit:
        messages.append(("warning", f"Сегодня потрачено на {money(today_spend - daily_limit)} больше дневного ориентира."))
    elif today_spend > 0:
        messages.append(("info", f"Сегодня в рамках дневного ориентира. Запас {money(daily_limit - today_spend)}."))
    else:
        messages.append(("info", "Пока нет трат за сегодня. Не забудь внести расходы вечером."))

    week_start = today - dt.timedelta(days=today.weekday())
    previous_week_start = week_start - dt.timedelta(days=7)
    elapsed = (today - week_start).days
    current_week = sum_between(EV, week_start, today)
    previous_week = sum_between(EV, previous_week_start, previous_week_start + dt.timedelta(days=elapsed))

    if sum_between(EV, previous_week_start, week_start - one_day) > 0:
        difference = current_week - previous_week
        if difference > 0:
            messages.append(("warning", f"За неделю обычных трат (без обязательных) на {money(difference)} больше, чем за такой же период прошлой недели."))
        else:
            messages.append(("info", f"За неделю обычных трат на {money(-difference)} меньше. Хорошая динамика!"))

    current_categories = EV.loc[EV["d"] >= week_start].groupby("c")["a"].sum()
    previous_categories = EV.loc[
        (EV["d"] >= previous_week_start) & (EV["d"] <= previous_week_start + dt.timedelta(days=elapsed))
    ].groupby("c")["a"].sum()
    difference_by_category = current_categories.sub(previous_categories, fill_value=0)

    if not difference_by_category.empty and difference_by_category.max() > 500:
        messages.append(("warning", f"Сильнее всего выросла категория «{difference_by_category.idxmax()}»: +{money(difference_by_category.max())}."))

    return messages


# ========================= Иконки и цвета категорий =========================

def operation_name(kind):
    return {"dep": "Взнос со стороны", "wd": "Снял", "p25": "Отложил %", "rest": "Остаток", "bonus": "Поощрение"}.get(kind, kind or "Запись")


def show_chart(chart):
    """График в карточке."""
    number = st.session_state["chart_n"] = st.session_state.get("chart_n", 0) + 1
    with st.container(key=f"chart_{number}"):
        st.altair_chart(chart.configure(background=CARD).configure_axis(gridColor=LINE, labelColor=SOFT, domainColor=LINE).configure_view(strokeWidth=0).configure_legend(labelColor=SOFT, orient="bottom"), width="stretch")


def record_line(place, label, entry, sign, key):
    """Строка списка записей: название и дата слева, сумма и удаление справа."""
    with place.container(key=f"line_{key}", horizontal=True, vertical_alignment="center", gap="small"):
        details = " · ".join(x for x in (short_day(str(entry.get("d", ""))), str(entry.get("n") or "").replace("*", "").replace("[", "(").replace("]", ")")) if x)
        st.markdown(f"{label}  \n:gray[:small[{details}]]", width="stretch")
        st.markdown(f"**{sign}{money(entry.get('a', 0))}**", width="content")
        return st.button("", icon=":material/close:", key=key, help="Удалить")


def style_of(category):
    """(иконка, цвет в hex, название цвета) категории."""
    custom = D["style"].get(category, {}) if isinstance(D.get("style"), dict) else {}
    group = D["cats"].get(category, "Прочее")
    icon = custom.get("i") or DEFAULT_ICON.get(category) or "🏷️"
    color_name = custom.get("c") if custom.get("c") in COLORS else None
    color_name = color_name or GROUP_COLOR.get(group) or list(COLORS)[sum(map(ord, group)) % len(COLORS)]
    return icon, COLORS[color_name], color_name


def open_editor(category):
    """Открывает редактор категории (category=None — новая). Вызывается как обработчик нажатия."""
    groups = list(dict.fromkeys(D["cats"].values())) or ["Прочее"]
    if category is None:
        st.session_state.update(edit_cat=NEW_CATEGORY, edit_name="", edit_group=groups[0], edit_new_group="", edit_icon="🏷️", edit_color="Зелёный")
    else:
        icon, _, color_name = style_of(category)
        st.session_state.update(edit_cat=category, edit_name=category, edit_group=D["cats"].get(category, groups[0]), edit_new_group="", edit_icon=icon, edit_color=color_name)


def rename_category(old, new):
    """Переименовывает категорию везде: в списке, стилях, записях, регулярных платежах и корзине."""
    D["cats"] = {(new if key == old else key): value for key, value in D["cats"].items()}
    if old in D["style"]:
        D["style"][new] = D["style"].pop(old)
    move_category_records(old, new)


def move_category_records(old, new):
    """Переносит записи, регулярные платежи и корзину из категории old в new."""
    for entry in D["exp"]:
        if entry.get("c") == old:
            entry["c"] = new
    for item in D["rec"]:
        if isinstance(item, dict) and item.get("c") == old:
            item["c"] = new
    for item in D["trash"]:
        if isinstance(item, dict) and item.get("e", {}).get("c") == old:
            item["e"]["c"] = new
    for shop, rule in list(D["rules"].items()):              # запомненные статьи для скринов банка
        if rule == old:
            D["rules"][shop] = new
        elif isinstance(rule, dict) and rule.get("c") == old:
            D["rules"][shop] = {**rule, "c": new}


def tile_css(items, selected=None):
    """CSS для плиток-кнопок: items = [(key, category)]. Выбранная плитка — залитая цветом."""
    rules = []
    for key, category in items:
        _, color, _ = style_of(category)
        if category == selected:
            rules.append(f".st-key-{key} button{{background:{color}!important;color:#fff!important}}")
        else:
            rules.append(f".st-key-{key} button{{background:{color}26!important;color:{INK}!important}}")
    return "<style>" + "".join(rules) + "</style>" if rules else ""


def quick_expenses(limit=6):
    """Разные (по категориям) самые частые траты с их типичной суммой."""
    recent = E[E["d"] >= today - dt.timedelta(days=90)]
    source = recent if len(recent) >= 5 else E
    rows = []
    for category, group in source.groupby("c"):
        if category not in D["cats"]:
            continue
        rounded = group.assign(r=group["a"].round(2))
        stats = rounded.groupby("r").agg(n=("a", "size"), last=("d", "max")).sort_values(["n", "last"], ascending=False)
        rows.append((len(group), group["d"].max(), category, float(stats.index[0])))
    rows.sort(key=lambda row: (-row[0], -row[1].toordinal(), row[2]))      # частота, затем свежесть, затем название
    return [(category, amount) for _, _, category, amount in rows[:limit]]



# ========================= Скрины банка =========================

class OldModule(Exception):
    """В репозитории или в памяти сервера лежит файл не той версии, что app.py."""


def own_file(name):
    """Подключает свой файл рядом с app.py и сверяет версию. После обновления на GitHub сервер может держать старый файл
    в памяти — тогда перечитываем его с диска. Если старый и на диске — понятно говорим, какой файл заменить."""
    try:
        module = importlib.import_module(name)
    except ImportError as error:
        raise OldModule(f"Не хватает файла {error.name or name}.py: загрузи его в репозиторий рядом с app.py.") from error
    if getattr(module, "VERSION", "") != APP_VERSION:
        importlib.invalidate_caches()
        module = importlib.reload(module)
        log("module_reload", name=name, version=getattr(module, "VERSION", "старый"))
    if getattr(module, "VERSION", "") != APP_VERSION:
        raise OldModule(f"Файл {name}.py в репозитории старый: app.py версии {APP_VERSION}, а он — {getattr(module, 'VERSION', 'ещё более ранней')}. "
                        f"Загрузи на GitHub новый {name}.py и подожди минуту.")
    return module


SHOT_INCOME = "Доп. доход"
SHOT_CASHBACK = "Кешбек"
SHOT_KIND = {SHOT_INCOME: "in", SHOT_CASHBACK: "cb"}
SHOT_ALL = "⋯ Все статьи"
WEEKDAYS = ["пн", "вт", "ср", "чт", "пт", "сб", "вс"]
short_day = lambda day: f"{day[8:10]}.{day[5:7]}"
day_span = lambda days: short_day(days[0]) + (f" — {short_day(days[-1])}" if days[-1] != days[0] else "")
exact_money = lambda value: f"{value:,.2f}".replace(",", " ").replace(".00", "").replace(".", ",") + " ₽"


def shots_sig():
    """Если между чтением и проверкой поменялись статьи или записи, списки надо собрать заново."""
    return sorted(D["cats"]), [entry["id"] for entry in D["exp"]]


def shots_sort():
    """Собирает строки заново с учётом всех ответов. Правки хранятся отдельно и поэтому не теряются."""
    bank_shots = own_file("bank_shots")
    box = st.session_state["shots"]
    box["sig"] = shots_sig()
    shots, box["now_totals"] = bank_shots.move_days(box["shots"], box["totals"], box["day"])
    box["now"] = shots
    box["rows"] = bank_shots.sort_rows(shots, list(D["cats"]), {**D["rules"], **box["known"]}, D["exp"], box["owner"], D["rec"],
                                       box["edits"], D["hidden"], box["gone"], box["back"], box["okay"])


def shots_setting():
    box = st.session_state["shots"]
    box["owner"] = (st.session_state.get("shots_owner") or box["owner"] or "").strip()
    box["day"] = st.session_state.get("shots_day_fix") or box["day"]
    shots_sort()


def shots_start(shots, totals, errors, day, owner, moved=False):
    st.session_state["shots"] = {
        "shots": shots, "totals": totals, "errors": errors, "bid": uid(), "day": day, "moved": moved, "owner": owner,
        "edits": {}, "known": {}, "gone": set(), "back": set(), "okay": set(), "open": None, "all": None, "message": {},
    }
    shots_sort()


def shots_read(files, shot_day):
    bank_shots = own_file("bank_shots")
    started, shots, totals, errors = time.time(), [], [], []
    bar = st.progress(0.0, text="Читаю скрины…")
    for index, file in enumerate(files):
        bar.progress(index / len(files), text=f"Читаю скрин {index + 1} из {len(files)}…")
        try:
            rows, total = bank_shots.read_shot(file.getvalue(), shot_day)
            if not rows:
                errors.append(f"{file.name}: не нашёл ни одной операции.")
            shots.append(rows)
            totals.append(total)
        except bank_shots.ShotError as error:
            errors.append(f"{file.name}: {error}")
        except Exception as error:
            log("shot_error", error=f"{type(error).__name__}: {error}"[:200])
            errors.append(f"{file.name}: не получилось прочитать.")
    bar.empty()
    flat = [row for shot in shots for row in shot]
    day = bank_shots.guess_shot_day(shots, shot_day)
    shots_start(shots, totals, errors, day, cfg.get("own") or bank_shots.guess_owner(flat), day != shot_day)
    places = [row["place"] for row in st.session_state["shots"]["rows"]]
    log("shots_read", files=len(files), rows=len(places), ask=places.count("ask"), shop=places.count("shop"), skip=places.count("skip"),
        unsure=sum(not row["sure"] for row in flat), day_moved=day != shot_day, errors=len(errors), ms=int((time.time() - started) * 1000))


def shots_answer(token, numbers, category=None):
    """Ответ в карточке или в открытой строке: статья + то, что вписано в поля. category=None — взять нажатую кнопку статьи."""
    bank_shots = own_file("bank_shots")
    box, state = st.session_state["shots"], st.session_state
    name = lambda field: f"shot_{field}_{box['bid']}_{token}"
    picked = category or state.get(name("pick")) or state.get(name("more"))
    if picked == SHOT_ALL:
        box["all"] = token
        return
    if not picked:                                           # повторное нажатие сняло выбор
        return
    rows = {row["i"]: row for row in box["rows"]}
    first = rows[numbers[0]]
    comment = (state.get(name("note")) or "").strip()
    day, amount = state.get(name("day")), state.get(name("sum"))
    shared = bool(first["key"]) and state.get(name("same"), True)
    if comment == first["n"]:                                # поле не трогали
        comment = ""
    elif comment and not token.startswith("line") and first["name"]:
        comment = f"{first['name']} · {comment}"
    note_shared = shared and (not token.startswith("row") or not first["sure_c"])      # вопрос был о дате или повторе → комментарий только этой строке
    for number in numbers:
        change = box["edits"].setdefault(number, {})
        if day:
            change["d"] = str(day)
        if amount:
            change["amount"] = round(float(amount), 2)
        change.pop("c", None)
        if not shared:
            change["c"] = picked
        if comment and not note_shared:
            change["n"] = comment
    if shared:
        old = bank_shots.find_rule(first["key"], {**D["rules"], **box["known"]}, first["name"]) or {}
        rule = {"c": picked, "t": first["name"] if not first["key"].startswith(("чел", "+ чел")) else first["n"].split(" · ")[0]}
        note = comment if comment and note_shared else old.get("n", "")
        if note:
            rule["n"] = note
        box["known"][first["key"]] = rule
    ready = all((box["edits"][n].get("d") or rows[n]["d"]) and (box["edits"][n].get("amount") or rows[n]["amount"]) for n in numbers)
    if ready:
        box["okay"].update(numbers)
        box["message"].pop(token, None)
    else:
        box["message"][token] = "Статью записал. Осталось указать дату и сумму."
    box["open"] = box["all"] = None
    shots_sort()
    same = sum(row["key"] == first["key"] and row["place"] not in ("skip", "gone") for row in box["rows"]) if shared else 0
    if same > 1:
        box["toast"] = f"{first['name']}: «{picked}» — применил ко всем, их {same}"


def shots_drop(numbers):
    box = st.session_state["shots"]
    box["gone"].update(numbers)
    box["back"].difference_update(numbers)
    box["open"] = None
    shots_sort()


def shots_return(number):
    box = st.session_state["shots"]
    box["back"].add(number)
    box["gone"].discard(number)
    shots_sort()


def shots_open(number):
    box = st.session_state["shots"]
    box["open"] = None if box["open"] == number else number
    box["all"] = None


def shot_label(category):
    return category if category == SHOT_ALL else f"💰 {category}" if category == SHOT_INCOME else f"🎁 {category}" if category == SHOT_CASHBACK else f"{style_of(category)[0]} {category}"


def shots_picker(token, row, numbers):
    """Выбор статьи в одно касание: сначала вероятные, остальные — по группам за кнопкой «Все статьи»."""
    box = st.session_state["shots"]
    if row["sign"] == "+":
        return
    usage = E["c"].value_counts()
    group = D["cats"].get(row["c"])
    ranked = sorted(D["cats"], key=lambda c: (c != row["c"], D["cats"][c] != group, -int(usage.get(c, 0)), c))
    if group:                                                # половина — соседи догадки, половина — самые частые
        popular = sorted(D["cats"], key=lambda c: (-int(usage.get(c, 0)), c))
        ranked = list(dict.fromkeys(ranked[:4] + popular))
    if box["all"] != token:
        st.pills("Статья", ranked[:8] + ([SHOT_ALL] if len(ranked) > 8 else []), format_func=shot_label, key=f"shot_pick_{box['bid']}_{token}",
                 on_change=shots_answer, args=(token, numbers), label_visibility="collapsed")
        return
    groups = {}
    for category, name in D["cats"].items():
        groups.setdefault(name, []).append(category)
    for index, (name, names) in enumerate(sorted(groups.items(), key=lambda item: -sum(int(usage.get(c, 0)) for c in item[1]))):
        key = f"shot_group{index}_{box['bid']}_{token}"
        st.pills(name, names, format_func=shot_label, key=key, on_change=shots_from_group, args=(token, numbers, key))


def shots_from_group(token, numbers, key):
    picked = st.session_state.get(key)
    if picked:
        shots_answer(token, numbers, picked)


def shots_apply(items):
    """Добавляет проверенные строки одной записью на диск, запоминает ответы и убранные строки."""
    bank_shots = own_file("bank_shots")
    box, ids = st.session_state["shots"], []
    for item in sorted(items, key=lambda value: value["d"]):
        made = add("exp", via=item.get("via", "shot"), d=item["d"], c=item["c"], a=round(float(item["a"]), 2), n=item["n"], t=SHOT_KIND.get(item["c"], "e"))
        ids.append(made["id"])
    D["rules"].update(box["known"])
    border = str(today - dt.timedelta(days=150))
    for mark in [mark for mark in D["hidden"] if mark[:10] < border]:
        del D["hidden"][mark]
    marks = [bank_shots.signature(row) for row in box["rows"] if row["place"] == "gone" and row["d"] and row.get("src") != "voice"]
    for mark in marks:
        D["hidden"][mark] = D["hidden"].get(mark, 0) + 1
    if box["owner"]:
        cfg["own"] = box["owner"]
    log("shots_added", count=len(ids), learned=len(box["known"]), removed=len(marks))
    st.session_state["shots_done"] = {"ids": ids, "marks": marks, "sum": sum(i["a"] for i in items if i["c"] not in SHOT_KIND), "days": sorted({i["d"] for i in items})}
    st.session_state.pop("shots", None)
    st.session_state["shots_gen"] = st.session_state.get("shots_gen", 0) + 1


def shots_fields(token, row, day=False, amount=False, note="", hint="Что это? Можно не заполнять"):
    """Поля даты, суммы и комментария. Значения читает shots_answer."""
    bid = st.session_state["shots"]["bid"]
    if day:
        st.date_input("Дата", value=safe_date(row["d"], None), key=f"shot_day_{bid}_{token}", format="DD.MM.YYYY")
    if amount:
        st.number_input("Сумма, ₽", min_value=0.0, value=row["amount"], step=1.0, format="%.2f", key=f"shot_sum_{bid}_{token}")
    st.text_input("Комментарий", value=note, key=f"shot_note_{bid}_{token}", placeholder=hint, label_visibility="collapsed")


def shots_card(token, group):
    """Карточка вопроса: одна на магазин или человека, а не на каждую строку."""
    box, row, numbers = st.session_state["shots"], group[0], [item["i"] for item in group]
    with st.container(border=True, key=f"shotcard_{token}"):
        if row["pic"]:
            st.image(row["pic"], width="stretch")
        else:
            st.markdown(f"**{row['name'] or 'Без названия'} · {'+' if row['sign'] == '+' else ''}{exact_money(row['amount'])}**")
        if len(group) > 1:
            listed = ", ".join(f"{short_day(item['d'])} — {exact_money(item['amount'])}" for item in group[:5])
            st.caption(f"Таких операций {len(group)}: {listed}{'…' if len(group) > 5 else ''}. Ответ применю ко всем.")
        day = "" if len(group) > 1 else (short_day(row["d"]) + " · " if row["d"] else "")
        st.caption(day + row["why"])
        if box["message"].get(token):
            st.warning(box["message"][token])
        shots_fields(token, row, day=row["place"] == "ask" and (row["d"] is None or row.get("dated") == "maybe"),
                     amount=row["place"] == "ask" and (row["amount"] is None or not row["sure"]))
        with st.container(horizontal=True):
            if row["c"]:
                st.button(f"Верно: {shot_label(row['c'])}", type="primary", key=f"shot_yes_{box['bid']}_{token}", on_click=shots_answer, args=(token, numbers, row["c"]))
            st.button("Убрать" + (f" все {len(group)}" if len(group) > 1 else ""), key=f"shot_no_{box['bid']}_{token}", on_click=shots_drop, args=(numbers,))
        if row["sign"] == "-":
            st.caption("Другая статья:" if row["c"] else "Нажми статью — сразу запомню:")
            shots_picker(token, row, numbers)


def shots_line(row):
    """Строка общего списка: описание, статья (нажатие открывает правку) и корзина."""
    box, number = st.session_state["shots"], row["i"]
    mark = ":orange[:material/help:] " if row["place"] in ("ask", "shop") else ""
    amount = exact_money(row["amount"]) if row["amount"] else "сумма?"
    with st.container(key=f"shotline_{number}", gap="small"):
        text = str(row["n"] or row["name"] or "без названия").replace("*", "").replace("[", "(").replace("]", ")")
        with st.container(horizontal=True, vertical_alignment="center", gap="small"):
            st.markdown(mark + text + (f"  \n:gray[:small[{row['why']}]]" if row["place"] == "ready" and row["why"] else ""), width="stretch")
            st.markdown(f"**{'+' if row['sign'] == '+' else ''}{amount}**", width="content")
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.button(shot_label(row["c"]) if row["c"] else "Выбрать статью", key=f"shot_edit_{box['bid']}_{number}", on_click=shots_open, args=(number,))
            st.button("", icon=":material/delete:", key=f"shot_del_{box['bid']}_{number}", help="Убрать из списка", on_click=shots_drop, args=([number],))
        if box["open"] == number:
            token = f"line{number}"
            with st.container(border=True):
                shots_fields(token, row, day=True, amount=True, note=row["n"])
                if row["key"]:
                    st.checkbox(f"Для всех «{row['name']}» и на будущее", value=True, key=f"shot_same_{box['bid']}_{token}", help="Статья и комментарий применятся ко всем таким операциям и запомнятся. Дата и сумма меняются только у этой строки.")
                shots_picker(token, row, [number])
                if row["c"]:
                    st.button("Сохранить, статья та же", type="primary", key=f"shot_save_{box['bid']}_{number}", on_click=shots_answer, args=(token, [number], row["c"]))


def shots_submit(rows, place):
    """Кнопка «Добавить» с итогом. Стоит и над списком, и под ним."""
    active = [row for row in rows if row["place"] not in ("skip", "gone")]
    bad = [row for row in active if not (row["c"] and row["d"] and row["amount"])]
    spent = sum(row["amount"] or 0 for row in active if row["sign"] == "-")
    days = sorted({row["d"] for row in active if row["d"]})
    if not active:
        st.info("Добавлять нечего: все строки убраны или уже внесены.")
        return
    st.markdown(f"**К добавлению: {len(active)}** · траты {money(spent)}" + (" · " + day_span(days) if days else ""))
    if st.button(f"Добавить · {len(active)}", type="primary", key=f"shots_submit_{place}", width="stretch"):
        if bad:
            log("validation_error", where="shots", count=len(bad))
            st.error("Осталось уточнить или убрать: " + ", ".join(f"{row['name'] or 'без названия'} {exact_money(row['amount'] or 0)}" for row in bad[:8]) + ("…" if len(bad) > 8 else ""))
        else:
            st.session_state["shots_commit"] = [{"d": row["d"], "a": row["amount"], "c": row["c"], "n": str(row["n"]).strip(), "via": row.get("src", "shot")} for row in active]
            st.rerun()


@st.fragment
def shots_review():
    """Проверка перед добавлением. Фрагмент: нажатия не перерисовывают всё приложение, поэтому на телефоне быстро."""
    bank_shots = own_file("bank_shots")
    box = st.session_state.get("shots")
    if not box:
        return
    rows = box["rows"]
    if box.get("toast"):
        st.toast(box.pop("toast"))
    for text in box["errors"]:
        st.warning(text)

    cards = {}
    for row in rows:
        if row["place"] == "ask":
            cards[f"row{row['i']}"] = [row]
        elif row["place"] == "shop":
            cards.setdefault(f"shop_{row['key'] or row['i']}", []).append(row)
    if cards:
        st.markdown(f"#### Сначала уточни · {len(cards)}")
        st.caption("Ответ запомню и в следующий раз подставлю сам.")
        order = sorted(cards.values(), key=lambda group: (group[0]["place"] != "ask", group[0]["c"] is not None, -len(group)))
        for group in order:
            token = f"row{group[0]['i']}" if group[0]["place"] == "ask" else "shop" + hashlib.md5(str(group[0]["key"] or group[0]["i"]).encode()).hexdigest()[:8]
            shots_card(token, group)
    elif rows:
        st.success("Вопросов нет: проверь список и нажми «Добавить».")
    if rows:
        shots_submit(rows, "top")

    active = sorted((row for row in rows if row["place"] not in ("skip", "gone")), key=lambda row: (row["d"] or "9", -row["i"]), reverse=True)
    if active:
        st.markdown(f"#### Все операции · {len(active)}")
        st.caption("Нажми на статью, чтобы поправить строку. Корзина убирает её сразу, вернуть можно внизу.")
        for day in dict.fromkeys(row["d"] for row in active):
            part = [row for row in active if row["d"] == day]
            total = sum(row["amount"] or 0 for row in part if row["sign"] == "-")
            title = f"{short_day(day)}, {WEEKDAYS[dt.date.fromisoformat(day).weekday()]}" if day else "Без даты"
            st.markdown(f"##### {title} · {money(total)}")
            with st.container(key=f"list_day_{day}"):
                for row in part:
                    shots_line(row)
        shots_submit(rows, "bottom")

    away = [row for row in rows if row["place"] in ("gone", "skip")]
    if away:
        with st.expander(f"Не добавляю · {len(away)}: повторы, переводы себе, убранные"):
            for row in sorted(away, key=lambda row: (row["place"] != "gone", -row["i"])):
                with st.container(horizontal=True, vertical_alignment="center"):
                    st.button("Вернуть", key=f"shot_back_{box['bid']}_{row['i']}", on_click=shots_return, args=(row["i"],))
                    st.markdown(f"{short_day(row['d']) if row['d'] else '—'} · {row['name'] or 'без названия'} · **{'+' if row['sign'] == '+' else ''}{exact_money(row['amount'] or 0)}** :gray[{row['why']}]", width="stretch")

    for day, bank, mine in bank_shots.compare_totals(box["now"], box["now_totals"]):
        if abs(bank - mine) < 0.01:
            st.caption(f"{short_day(day)}: сумма строк сходится с итогом дня в банке, {exact_money(bank)}")
        else:
            st.warning(f"{short_day(day)}: банк показывает итог {exact_money(bank)}, а на скрине набралось {exact_money(mine)}. Либо не все операции попали на скрин, либо сумма прочитана неверно.")

    relative = any(row.get("rel") is not None for row in rows)
    if any(row.get("src") != "voice" for row in rows):
        with st.expander("Имя в банке и день скринов", expanded=bool(box["moved"]) or not box["owner"]):
            if box["moved"] and relative:
                st.info(f"Судя по другим скринам, «Сегодня» — это {short_day(str(box['day']))}. Если не так, поправь.")
            st.text_input("Твоё имя в банке (переводы самому себе не считаются тратой)", value=box["owner"], key="shots_owner", on_change=shots_setting, placeholder="Например: Иван П.")
            if relative:
                st.date_input("Когда сделаны скрины с «Сегодня» и «Вчера»", value=box["day"], key="shots_day_fix", on_change=shots_setting, format="DD.MM.YYYY")
    if st.button("Отменить всё и начать заново", key="shots_reset"):
        st.session_state.pop("shots", None)
        st.session_state["shots_gen"] = st.session_state.get("shots_gen", 0) + 1
        st.rerun()


def shots_memory():
    """Что запомнено по прошлым скринам — с возможностью забыть."""
    if not D["rules"]:
        return
    with st.expander(f"Что я запомнил · {len(D['rules'])}"):
        def title(key):
            rule = D["rules"][key] if isinstance(D["rules"][key], dict) else {"c": D["rules"][key]}
            return f"{rule.get('t') or key} → {rule.get('c')}" + (f" ({rule['n']})" if rule.get("n") else "")
        for key in sorted(D["rules"], key=title):
            st.markdown(f"- {title(key)}")
        forget = st.multiselect("Забыть", sorted(D["rules"], key=title), format_func=title, key="shots_forget", placeholder="Выбери, что забыть")
        if forget and st.button("Забыть выбранное", key="shots_forget_go"):
            for key in forget:
                D["rules"].pop(key, None)
            st.session_state.pop("shots_forget", None)
            log("shots_forget", count=len(forget))
            commit()


def shots_finish():
    """Запись проверенного и плашка с отменой. Общая для скринов и голоса."""
    if st.session_state.get("shots_commit"):
        shots_apply(st.session_state.pop("shots_commit"))
        commit()
    done = st.session_state.get("shots_done")
    if done:
        st.success(f"Добавлено записей: {len(done['ids'])}, траты {money(done['sum'])}, {day_span(done['days'])}.")
        if st.button("Отменить всю эту загрузку", key="shots_undo"):
            ids = set(done["ids"])
            for entry in [e for e in D["exp"] if e["id"] in ids]:
                trash("exp", entry)
            for mark in done.get("marks", []):               # отменил загрузку целиком → убранные строки снова предложим
                D["hidden"][mark] = D["hidden"].get(mark, 0) - 1
                if D["hidden"][mark] <= 0:
                    del D["hidden"][mark]
            log("shots_undo", count=len(ids))
            st.session_state.pop("shots_done", None)
            commit()


VOICE_JS = """
export default function ({ parentElement, setTriggerValue }) {
  const button = parentElement.querySelector("button"), live = parentElement.querySelector(".live"), hint = parentElement.querySelector(".hint");
  const Speech = window.SpeechRecognition || window.webkitSpeechRecognition;
  const HELP = " Нажми на поле ниже и надиктуй с клавиатуры: значок микрофона внизу клавиатуры.";
  if (!Speech) { button.disabled = true; hint.textContent = "Этот браузер не умеет распознавать речь." + HELP; return; }
  const WHY = {
    "not-allowed": "Нет доступа к микрофону. На iPhone: Настройки → Приложения → Safari → Микрофон → Разрешить.",
    "service-not-allowed": "Распознавание выключено. На iPhone включи Настройки → Основные → Клавиатура → Диктовка и открой сайт в Safari.",
    "no-speech": "Ничего не услышал, попробуй ещё раз.", "audio-capture": "Микрофон занят или не найден.", "network": "Нет связи с сервисом распознавания.",
  };
  let ear = null, text = "", on = false, failed = false, guard = 0;
  const finish = () => {
    if (!on) return;
    on = false; clearTimeout(guard); button.classList.remove("on"); button.setAttribute("aria-label", "Начать запись");
    if (text) {
      hint.textContent = "Разбираю…"; setTriggerValue("said", text);
      setTimeout(() => { if (!on) { hint.textContent = "Нажми и говори"; live.textContent = ""; } }, 2500);
    } else if (!failed) { hint.textContent = "Ничего не услышал." + HELP; }
  };
  const fail = (code) => {
    if (code === "aborted" || (code === "no-speech" && text)) return;
    failed = true; hint.textContent = (WHY[code] || "Не получилось записать (" + code + ").") + (code === "no-speech" ? "" : HELP); setTriggerValue("problem", code);
  };
  button.onclick = () => {
    if (on) { hint.textContent = "Заканчиваю…"; try { ear.stop(); } catch (e) {} guard = setTimeout(finish, 1500); return; }   // Safari иногда не сообщает об окончании
    ear = new Speech(); ear.lang = "ru-RU"; ear.continuous = true; ear.interimResults = true; text = ""; failed = false; live.textContent = "";
    hint.textContent = "Говори. Нажми ещё раз, когда закончишь.";
    ear.onresult = (event) => {
      const parts = [];
      for (let i = 0; i < event.results.length; i++) {
        const piece = event.results[i][0].transcript.trim(), last = parts[parts.length - 1];
        if (!piece) continue;
        if (last && piece.toLowerCase().startsWith(last.toLowerCase())) parts[parts.length - 1] = piece; else parts.push(piece);
      }
      text = parts.join(", "); live.textContent = text;
    };
    ear.onerror = (event) => fail(event.error || "unknown");
    ear.onend = finish;
    on = true; button.classList.add("on"); button.setAttribute("aria-label", "Закончить запись");
    try { ear.start(); } catch (error) { fail(error.name || "start"); finish(); }
  };
  return () => { on = false; clearTimeout(guard); if (ear) { ear.onend = null; try { ear.abort(); } catch (e) {} } };
}
"""
VOICE_HTML = """<div class="mic"><button type="button" aria-label="Начать запись"><svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round"><rect x="9" y="3" width="6" height="11" rx="3"/><path d="M5.5 11.5a6.5 6.5 0 0 0 13 0M12 18v3"/></svg></button><div class="hint">Нажми и говори</div><div class="live"></div></div>"""
VOICE_CSS = """.mic{display:flex;flex-direction:column;align-items:center;gap:10px;padding:14px 0;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Text",system-ui,sans-serif}
button{width:76px;height:76px;border:0;border-radius:50%;background:#007aff;color:#fff;display:grid;place-items:center;cursor:pointer}
button:disabled{background:#c7c7cc}button.on{background:#ff3b30;animation:beat 1.3s infinite}
@keyframes beat{50%{box-shadow:0 0 0 14px rgba(255,59,48,.18)}}@media (prefers-reduced-motion:reduce){button.on{animation:none}}
.hint{color:#8e8e93;font-size:15px;text-align:center}.live{font-size:17px;text-align:center;color:inherit}"""


@st.cache_resource(show_spinner=False)
def voice_mic():
    return st.components.v2.component("voice_mic", html=VOICE_HTML, css=VOICE_CSS, js=VOICE_JS)


def voice_take(text):
    """Разбирает фразу и кладёт записи на экран проверки: в новую проверку или в уже начатую."""
    voice_input = own_file("voice_input")
    entries = voice_input.parse(text, list(D["cats"]), today)
    st.session_state["voice_said"] = text
    log("voice_parsed", entries=len(entries), no_category=sum(e["c"] is None for e in entries), chars=len(text))
    if not entries:
        st.session_state["voice_empty"] = True
        return
    st.session_state.pop("voice_empty", None)
    st.session_state.pop("shots_done", None)
    rows, box = voice_input.to_rows(entries), st.session_state.get("shots")
    if box:
        box["shots"].append(rows)
        box["totals"].append([])
        shots_sort()
    else:
        shots_start([rows], [[]], [], today, cfg.get("own") or "")


def voice_typed():
    text = (st.session_state.get("voice_text") or "").strip()
    if text:
        voice_take(text)
        st.session_state["voice_text"] = ""


def voice_page():
    try:
        own_file("bank_shots"), own_file("voice_input")
    except OldModule as error:
        st.error(str(error))
        return
    shots_finish()
    try:
        heard = voice_mic()(key="voice_mic", on_said_change=lambda: None, on_problem_change=lambda: None)
        said = heard.said
        if heard.problem:
            log("voice_problem", code=str(heard.problem)[:60])
    except Exception as error:                               # старый Streamlit без таких компонентов: остаётся поле ввода
        log("voice_mic_error", error=str(error)[:120], streamlit=st.__version__)
        said = None
        st.info(f"Кнопка микрофона не загрузилась (Streamlit {st.__version__}). Обнови requirements.txt на GitHub и нажми Reboot. Пока надиктуй в поле с клавиатуры телефона.")
    if said:
        voice_take(said)
    st.text_area("Или напиши", key="voice_text", placeholder="Вчера продукты тысяча двести, такси 300, сегодня кофе 80", height=80, label_visibility="collapsed")
    st.button("Разобрать", key="voice_go", on_click=voice_typed)
    if st.session_state.get("voice_said"):
        st.caption(f"Услышал: «{st.session_state['voice_said']}»")
    if st.session_state.get("voice_empty"):
        st.warning("Не нашёл суммы. Скажи, на что и сколько, например: «такси триста».")
    if "shots" in st.session_state:
        if st.session_state["shots"]["sig"] != shots_sig():
            shots_sort()
        shots_review()
        return
    st.session_state.pop("voice_said", None)
    with st.expander("Как говорить"):
        st.markdown("- «Вчера продукты тысяча двести, такси триста»\n- «Двадцатого декабря аптека 850»\n- «500 рублей на кафе в пятницу»\n- «Премия 5 тысяч», «кешбек 150»\n\nБез даты — значит сегодня. Перед сохранением всё можно поправить. Речь распознаёт сервис твоего браузера или телефона (Apple или Google), приложение получает только текст.")
    shots_memory()


def shots_page():
    try:
        missing = own_file("bank_shots").ready()
    except OldModule as error:
        missing = str(error)
    if missing:
        st.error(missing)
        return
    shots_finish()
    if "shots" in st.session_state:
        if st.session_state["shots"]["sig"] != shots_sig():
            shots_sort()
        shots_review()
        return
    st.caption("Сделай скрины истории операций в приложении банка (можно из разных банков и за несколько дней) и выбери их все сразу. Перед добавлением покажу список для проверки. Сами картинки нигде не сохраняются.")
    files = st.file_uploader("Скрины", type=["png", "jpg", "jpeg", "jfif", "webp"], accept_multiple_files=True, key=f"shots_files_{st.session_state.get('shots_gen', 0)}")
    shot_day = st.date_input("Когда сделаны скрины", today, key="shots_day", format="DD.MM.YYYY", help="Нужно, чтобы понять «Сегодня» и «Вчера» на скрине.")
    if st.button("Прочитать", type="primary", key="shots_go", disabled=not files):
        st.session_state.pop("shots_done", None)
        shots_read(files, shot_day)
        st.rerun()
    shots_memory()


def run_ui():
    st.session_state["chart_n"] = 0                          # номера карточек графиков начинаются заново при каждой перерисовке
    # ========================= Интерфейс =========================

    P_HOME, P_ADD, P_AN, P_SAV = "🏠 Главная", "➕ Внести", "📊 Аналитика", "💰 Накопления"
    P_HIS, P_GRP, P_MORE = "📜 История", "🗂 Группы", "⚙️ Ещё"
    PAGES = [P_HOME, P_ADD, P_AN, P_SAV, P_HIS, P_GRP, P_MORE]
    NAV_ICON = dict(zip(PAGES, (f":material/{name}:" for name in ("home", "add_circle", "bar_chart", "savings", "history", "category", "more_horiz"))))
    KIND_DEP = "В накопления (со стороны)"
    KIND_HELP = {
        "Трата": "Покупка или платёж: уменьшает остаток после трат.",
        "Кешбек": "Кешбек сразу идёт в накопления и не меняет остаток после трат.",
        "Доп. доход": "Деньги сверх зарплаты (подработка, возврат долга): увеличивают доход месяца и остаток после трат. В накопления сами не попадают — отложи их кнопками на главной.",
        "Доход месяца": "Меняет основную зарплату за выбранный месяц, если она отличалась от стандартной.",
        KIND_DEP: "Деньги НЕ из остатка этого месяца (подарок, премия, перевод со своего другого счёта). Накопления растут, остаток после трат не меняется.",
        "Поощрение": "Добавка в накопления из остатка за то, что сэкономил на других тратах: накопления растут, остаток после трат уменьшается.",
        "Из накоплений": "Взял из накоплений на траты: накопления уменьшаются, а свободные деньги месяца растут.",
    }

    page = st.pills("Раздел", PAGES, default=P_HOME, required=True, key="nav", label_visibility="collapsed", width="stretch", format_func=lambda name: NAV_ICON[name] + " " + name.split(" ", 1)[1])
    page = page or P_HOME
    st.markdown("## " + ("Путь к миллиону" if page == P_HOME else page.split(" ", 1)[1]))
    if st.session_state.get("prev_page") != page:
        log("nav", page=page)
        st.session_state["prev_page"] = page

    if st.session_state.get("unsaved"):
        st.warning("⚠️ Последние изменения ещё не сохранены на Яндекс.Диск. Они остаются в приложении — не закрывай страницу.")
        if st.button("Повторить сохранение", key="retry_save", type="primary"):
            commit()

    cat_ids = {category: index for index, category in enumerate(sorted(D["cats"]))}


    # ========================= Главная =========================

    if page == P_HOME:
        with st.container(key="card_goal"), st.container(key="goal_card"):
            st.metric("Накоплено (реально отложено)", money(balance), f"{balance / cfg['goal'] * 100:.1f}% от {money(cfg['goal'])}", delta_color="off")
            st.progress(max(0.0, min(1.0, balance / cfg["goal"])))
            if balance >= cfg["goal"]:
                st.success("Цель достигнута!")
            elif months_to_goal >= 240 or (monthly_addition <= 0 and daily_rate == 0):
                st.caption("При текущем темпе цель не достигается.")
            else:
                estimated_date = today + dt.timedelta(days=int(months_to_goal * 30.4))
                st.caption(f"Цель — примерно через {months_to_goal} мес. ({estimated_date:%m.%Y})")
        with st.expander("Подробнее о цели"):
            st.markdown(
                f"Вложено {money(principal)}, проценты {money(interest)} по ставке {cfg['srate']:g}%, за год добавится примерно {money(year_interest)}.\n\n"
                "Это **прогноз, а не обещание**: когда накопления дойдут до цели, если жить в нынешнем режиме и откладывать все свободные деньги.\n\n"
                f"1. **Свободные деньги за месяц** ≈ доход {money(mc['inc'])} − обычные траты {money(variable_daily * 30.4)} "
                f"(среднее за последние {window_days} дн. × 30,4) − обязательные платежи {money(regular_monthly)} (один раз в месяц) "
                f"+ кешбек {money(cashback_monthly)} = **{money(monthly_addition)}**.\n"
                f"2. Эта сумма каждый месяц добавляется к накоплениям (сейчас {money(balance)}), а на всё начисляются проценты по ставке {cfg['srate']:g}% годовых.\n"
                f"3. Считаем месяцы, пока сумма не дойдёт до цели {money(cfg['goal'])}: осталось набрать {money(max(cfg['goal'] - balance, 0))}.\n\n"
                "Реальные накопления — только то, что ты внёс кнопками «Отложить» и «Положить остаток». Прогноз пересчитывается вместе с твоими тратами."
            )

        with st.container(key="card_month"):
            st.markdown(f"**Потрачено {money(mc['sp'])}** из {money(cfg['cap'])}")
            st.progress(min(1.0, mc["sp"] / cfg["cap"]) if cfg["cap"] else 0.0)
            st.caption(f"{month_label(current_month).capitalize()} · доход {money(mc['inc'])}")

        col_save, col_rest = st.columns(2)
        col_save.metric(
            f"Отложить {cfg['pct']:g}% дохода",
            money(mc["need"]),
            "уже отложено" if mc["need"] == 0 else f"план {money(mc['pl'])}",
            delta_color="off",
        )
        if mc["need"] > 0 and col_save.button(f"Отложить {cfg['pct']:g}%", key="save_percent"):
            add("sav", via="home", d=str(today), a=round(mc["need"], 2), k="p25", n=f"{cfg['pct']:g}% за {month_label(current_month)}")
            commit()

        if reserve:
            rest_note = f"с учётом обязательных −{money(reserve)}"
        elif mc["cin"]:
            rest_note = f"перенос с прошлого месяца {money(mc['cin'])}"
        else:
            rest_note = None
        col_rest.metric("Остаток после трат", money(rest_net), rest_note, delta_color="off")
        if rest_net > 0 and col_rest.button("Положить остаток", key="save_rest"):
            add("sav", via="home", d=str(today), a=round(rest_net, 2), k="rest", n=f"остаток {month_label(current_month)}")
            commit()

        with st.expander("Чем отличаются «Отложить», «Положить остаток» и «Поощрение»"):
            st.markdown(
                f"- **Отложить {cfg['pct']:g}%** — плановый взнос с дохода месяца, раз в месяц. Остаток после трат уменьшается.\n"
                "- **Положить остаток** — всё, что осталось после трат и обязательных платежей, обычно в конце месяца. Остаток становится нулевым; если не класть, он перейдёт на следующий месяц.\n"
                "- **Поощрение** — небольшая добавка сверх плана за экономию на других тратах, из остатка. Остаток уменьшается.\n"
                "- **В накопления (со стороны)** (раздел «Внести») — деньги не из остатка: подарок, премия, перевод с другого счёта. Остаток не меняется.\n"
                "- **Кешбек** сразу в накопления и тоже не меняет остаток.\n\n"
                "Остаток после трат = доход − траты − ещё не списанные обязательные платежи − отложенное из дохода (25%, остаток, поощрения)."
            )
        days_left = calendar.monthrange(today.year, today.month)[1] - today.day
        if bonus_suggestion > 0:
            st.info(f"Обычные траты на {money(saved_vs_plan)} ниже плана на сегодня. Можно поощрить накопления — например, на {money(bonus_suggestion)}.")
            st.button("Поощрить накопления…", key="goto_bonus", on_click=goto_bonus, args=(bonus_suggestion,))
        if rest_net > 0:
            st.caption(f"≈ {money(rest_net / (days_left + 1))} в день до конца месяца — столько реально можно потратить.")
        elif rest_net < 0:
            st.warning(f"Не хватает {money(-rest_net)}: с учётом обязательных платежей этого месяца ты уходишь в минус.")

        if pending:
            with st.expander(f"Обязательные платежи впереди: {money(reserve)} (уже вычтены из остатка)"):
                for item in pending:
                    icon, _, _ = style_of(item.get("c"))
                    st.write(f"{icon} {item.get('c')} — {money(item.get('a'))} (до {int(item.get('day', 1))}-го числа)")
                st.caption("Список меняется в разделе «Группы» → «Регулярные платежи».")
        elif mandatory_rec:
            st.caption("Все обязательные регулярные платежи этого месяца уже списаны.")
        else:
            st.caption("Добавь ипотеку, связь и подписки в «Группы» → «Регулярные платежи» — они будут вычитаться из остатка с 1-го числа.")

        if days_left < 3 and rest_net > 0:
            st.info("Конец месяца — можно положить остаток в накопления. Если не откладывать, он перейдёт на следующий месяц.")

        today_spend = sum_between(EV, today, today)
        today_regular = sum_between(E[E["reg"]], today, today)
        st.metric(
            "Сегодня потрачено",
            money(today_spend),
            f"{today_spend - daily_limit:+,.0f} ₽ к дневному ориентиру {money(daily_limit)}".replace(",", " "),
            delta_color="inverse",
        )
        if today_regular:
            st.caption(f"Обязательные платежи сегодня ({money(today_regular)}) в этот показатель не входят.")

        with st.container(key="card_tips"):
            for message_type, message in motivation_messages():
                st.markdown((":orange[:material/trending_up:] " if message_type == "warning" else ":green[:material/check_circle:] ") + message)

        if D["bud"]:
            group_spending = E[E["m"] == current_month].groupby("g")["a"].sum()
            for group, limit in D["bud"].items():
                limit = safe_float(limit)
                if limit > 0:
                    used = float(group_spending.get(group, 0))
                    st.progress(
                        min(1.0, used / limit),
                        text=f"{group}: {money(used)} из {money(limit)}" + (" ⚠️" if used > limit else ""),
                    )

        if D["exp"]:
            st.markdown("#### Последние записи")
        recent_list = st.container(key="list_recent")
        for entry in sorted(D["exp"], key=lambda item: (str(item.get("d", "")), int(item["id"])))[-6:][::-1]:
            if entry.get("t") == "cb":
                label = "🎁 Кешбек"
            else:
                label = f"{style_of(entry.get('c'))[0]} {entry.get('c', 'Запись')}"
            sign = "+" if entry.get("t") in ("cb", "in") else ""
            if record_line(recent_list, label, entry, sign, f"delete_exp_{entry['id']}"):
                trash("exp", entry)
                commit()


    # ========================= Внести =========================

    add_mode = None
    if page == P_ADD:
        add_mode = st.pills("Способ", ["✍️ Вручную", "🎙 Голосом", "📷 Со скринов банка"], default="✍️ Вручную", required=True, key="add_mode", label_visibility="collapsed", width="stretch",
                            format_func={"✍️ Вручную": "Вручную", "🎙 Голосом": "Голосом", "📷 Со скринов банка": "Скрины"}.get)
        if add_mode == "📷 Со скринов банка":
            shots_page()
        elif add_mode == "🎙 Голосом":
            voice_page()

    if page == P_ADD and add_mode == "✍️ Вручную":
        entry_kind = st.radio(
            "Что вносим",
            ["Трата", "Кешбек", "Доп. доход", "Доход месяца", KIND_DEP, "Поощрение", "Из накоплений"],
            horizontal=True,
            label_visibility="collapsed",
            key="entry_kind",
        )

        st.caption(KIND_HELP[entry_kind])
        with st.expander("Чем отличаются виды записей"):
            st.markdown(
                "| Вид | Остаток после трат | Накопления |\n|---|---|---|\n"
                "| Трата | − | — |\n"
                "| Кешбек | не меняется | + |\n"
                "| Доп. доход (подработка) | + | — |\n"
                f"| {KIND_DEP} (подарок, премия, чужой счёт) | не меняется | + |\n"
                "| Поощрение (из остатка за экономию) | − | + |\n"
                "| Из накоплений (взял на траты) | + | − |\n\n"
                "Плановые «Отложить 25%» и «Положить остаток» — на главной; они тоже берут деньги из остатка. "
                "«Доход месяца» меняет саму зарплату за выбранный месяц."
            )

        if entry_kind == "Трата":
            recent = E[E["d"] >= today - dt.timedelta(days=90)]
            usage = recent.groupby("c").agg(n=("a", "size"), last=("d", "max"))      # частота и последняя дата использования
            ranked = sorted(
                D["cats"],
                key=lambda category: (
                    -int(usage["n"].get(category, 0)),
                    -(usage["last"][category].toordinal() if category in usage.index else 0),
                    category,
                ),
            )
            picked = st.session_state.get("pick_cat")
            if picked not in D["cats"]:
                picked = ranked[0] if ranked else None
            tile_items = []

            last_quick = st.session_state.get("last_quick")
            if last_quick:
                quick_entry = next((e for e in D["exp"] if e["id"] == last_quick), None)
                if quick_entry is None:
                    st.session_state.pop("last_quick", None)
                else:
                    st.info(f"Только что добавлено одним нажатием: **{quick_entry['c']} · {money(quick_entry['a'])}** за {quick_entry['d']} (без комментария). "
                            "Если нажал случайно — отмени.")
                    if st.button("Отменить", key="quick_undo"):
                        trash("exp", quick_entry)
                        st.session_state.pop("last_quick", None)
                        log("quick_undo")
                        commit()

            quick = quick_expenses(6)
            if quick:
                st.caption("Быстро: нажатие СРАЗУ добавит трату на сегодня с этой суммой.")
                with st.container(horizontal=True):
                    for index, (category, amount) in enumerate(quick):
                        key = f"quick_{index}"
                        tile_items.append((key, category))
                        if st.button(f"＋ {style_of(category)[0]} {category} · {amount:,.0f}".replace(",", " "), key=key):
                            made = add("exp", via="quick", d=str(today), c=category, a=float(amount), n="", t="e")
                            st.session_state["last_quick"] = made["id"]
                            commit()

            st.caption("Категория")
            with st.container(horizontal=True):
                for category in ranked[:8]:
                    key = f"cat_{cat_ids[category]}"
                    tile_items.append((key, category))
                    if st.button(f"{style_of(category)[0]} {category}", key=key):
                        st.session_state["pick_cat"] = picked = category

            others = ranked[8:]
            if others:
                with st.expander(f"Все остальные категории ({len(others)})"):
                    for group in dict.fromkeys(D["cats"][category] for category in others):
                        st.caption(group)
                        with st.container(horizontal=True):
                            for category in [c for c in others if D["cats"][c] == group]:
                                key = f"cat_{cat_ids[category]}"
                                tile_items.append((key, category))
                                if st.button(f"{style_of(category)[0]} {category}", key=key):
                                    st.session_state["pick_cat"] = picked = category

            quick_keys = {item for item in tile_items if item[0].startswith("quick_")}
            st.html(tile_css([item for item in tile_items if item not in quick_keys], picked) + tile_css(sorted(quick_keys)))

        if entry_kind in ("Трата", "Кешбек", "Доп. доход", KIND_DEP, "Поощрение", "Из накоплений"):
            if st.session_state.pop("reset_add", False):          # очистка полей после успешного добавления
                st.session_state["add_amount"] = None
                st.session_state["add_comment"] = ""
            if entry_kind == "Трата":
                if picked:
                    st.markdown(f"Категория: **{style_of(picked)[0]} {picked}** · {D['cats'][picked]}")
                else:
                    st.warning("Сначала добавь хотя бы одну категорию в разделе «Группы».")
            amount = st.number_input(
                "Сумма, ₽", min_value=0.0, value=None, step=1.0, format="%g",
                placeholder="Введи сумму, например 1250", key="add_amount",
            )
            if entry_kind == "Поощрение":
                st.caption(f"Остаток после трат сейчас: {money(rest_net)}.")
                if bonus_suggestion > 0:
                    st.caption(
                        f"Обычные траты сейчас на {money(saved_vs_plan)} ниже плана на сегодня"
                        + (f", поощрений в этом месяце уже отложено {money(bonus_done)}" if bonus_done else "")
                        + f" — можно отложить до {money(bonus_suggestion)}."
                    )
                    with st.container(horizontal=True):
                        st.button(f"Всё сэкономленное · {bonus_suggestion:,.0f}".replace(",", " "), key="bonus_all", on_click=set_amount, args=(bonus_suggestion,))
                        if bonus_suggestion >= 200:
                            half = float(int(bonus_suggestion / 2 // 50 * 50)) or bonus_suggestion
                            st.button(f"Половина · {half:,.0f}".replace(",", " "), key="bonus_half", on_click=set_amount, args=(half,))
                else:
                    st.caption("Пока экономии относительно плана нет — но ты можешь отложить любую сумму, если хочешь себя поощрить.")
                if amount and amount > max(rest_net, 0):
                    st.warning(f"Сумма больше текущего остатка ({money(rest_net)}) — остаток после трат уйдёт в минус.")
            typical = typical_amounts(picked) if (entry_kind == "Трата" and picked) else []
            if typical:
                st.caption("Частые суммы этой категории — нажми, чтобы подставить")
                with st.container(horizontal=True):
                    for index, value in enumerate(typical):
                        st.button(f"{value:,.0f}".replace(",", " "), key=f"amt_set_{index}", on_click=set_amount, args=(value,))
            st.caption("Прибавить к сумме")
            with st.container(horizontal=True):
                for step_value in (100, 500, 1000, 5000):
                    st.button(f"+{step_value:,}".replace(",", " "), key=f"amt_add_{step_value}", on_click=add_to_amount, args=(step_value,))
                st.button("Сбросить", key="amt_clear", on_click=set_amount, args=(None,))
            entry_date = st.date_input("Дата", today, key="add_date", format="DD.MM.YYYY")
            comment_label = "Источник (подработка, возврат…)" if entry_kind == "Доп. доход" else "Комментарий"
            comment = st.text_input(comment_label, key="add_comment")

            if st.button("Добавить", type="primary", key="add_submit", width="stretch"):
                if not amount or amount <= 0:
                    log("validation_error", where="add_form", kind=entry_kind)
                    st.error("Введи сумму больше нуля.")
                elif entry_kind == "Трата" and not picked:
                    st.error("Нет доступных категорий.")
                else:
                    if entry_kind == "Трата":
                        add("exp", via="form", d=str(entry_date), c=picked, a=float(amount), n=comment, t="e")
                    elif entry_kind == "Кешбек":
                        add("exp", via="form", d=str(entry_date), c="Кешбек", a=float(amount), n=comment, t="cb")
                    elif entry_kind == "Доп. доход":
                        add("exp", via="form", d=str(entry_date), c="Доп. доход", a=float(amount), n=comment, t="in")
                    else:
                        kind_code = {KIND_DEP: "dep", "Поощрение": "bonus"}.get(entry_kind, "wd")
                        add("sav", via="form", d=str(entry_date), a=float(amount), k=kind_code, n=comment)
                    st.session_state["reset_add"] = True
                    st.session_state.pop("last_quick", None)
                    commit()


        if entry_kind == "Доход месяца":
            next_year, next_month = (today.year + 1, 1) if today.month == 12 else (today.year, today.month + 1)
            months = sorted(set(list(monthly) + list(D["inc"]) + [f"{next_year}-{next_month:02d}"]), reverse=True)
            selected_month = st.selectbox("Месяц дохода", months, format_func=month_label, key="income_month_select")
            income_key = "income_value_" + selected_month
            income_value = st.number_input(
                "Основной доход за этот месяц, ₽", min_value=0.0,
                value=float(D["inc"].get(selected_month, cfg["income"])), step=1000.0, key=income_key,
            )
            save_col, reset_col = st.columns(2)
            if save_col.button("Сохранить доход месяца", type="primary", key="save_month_income"):
                D["inc"][selected_month] = float(income_value)
                log("income_month_set", month=selected_month, amount=float(income_value))
                commit()
            if selected_month in D["inc"] and reset_col.button("Сбросить к стандартному", key="reset_month_income"):
                del D["inc"][selected_month]
                st.session_state.pop(income_key, None)
                log("income_month_reset", month=selected_month)
                commit()
            st.caption(f"Стандартный доход: {money(cfg['income'])}. Дополнительные доходы вносятся отдельно и прибавляются.")


    # ========================= Аналитика =========================

    if page == P_AN:
        available_months = sorted(set(E["m"].tolist()) | {current_month}, reverse=True)
        selected = st.selectbox("Месяц анализа", available_months, format_func=month_label, label_visibility="collapsed", key="analytics_month")

        year, month_number = map(int, selected.split("-"))
        days_in_month = calendar.monthrange(year, month_number)[1]
        month_start = dt.date(year, month_number, 1)
        month_end = min(dt.date(year, month_number, days_in_month), today)
        elapsed_days = max(1, (month_end - month_start).days + 1)

        prev_end = month_start - one_day
        prev_start = prev_end.replace(day=1)
        prev_cut = min(prev_start + dt.timedelta(days=elapsed_days - 1), prev_end)
        previous_month = prev_start.strftime("%Y-%m")

        current_expenses = E[E["m"] == selected]
        previous_same = E[(E["d"] >= prev_start) & (E["d"] <= prev_cut)]

        spent = float(current_expenses["a"].sum())
        current_var = current_expenses[~current_expenses["reg"]]
        previous_same_var = previous_same[~previous_same["reg"]]
        variable_spent = float(current_var["a"].sum())
        regular_spent = spent - variable_spent
        previous_same_total = float(previous_same_var["a"].sum())
        mandatory, flexible = regular_spent, variable_spent
        month_income = (
            monthly[selected]["inc"] if selected in monthly
            else safe_float(D["inc"].get(selected, cfg["income"]), cfg["income"]) + float(I.loc[I["m"] == selected, "a"].sum())
        )
        saved = float(S.loc[(S["m"] == selected) & S["k"].isin(["p25", "rest", "bonus"]), "a"].sum())      # отложено из дохода
        outside = float(S.loc[(S["m"] == selected) & (S["k"] == "dep"), "a"].sum()) + float(C.loc[C["m"] == selected, "a"].sum())
        save_rate = saved / month_income * 100 if month_income else 0.0
        pending_here = reserve if selected == current_month else 0.0          # обязательные, которые ещё впереди
        var_limit = max(cfg["cap"] - regular_spent - pending_here, 0.0)       # лимит на обычные траты
        pace_plan = var_limit * elapsed_days / days_in_month
        variable_projection = variable_spent / elapsed_days * days_in_month if selected == current_month else variable_spent
        projection = regular_spent + pending_here + variable_projection       # обязательные учитываются один раз

        kpi1, kpi2 = st.columns(2)
        kpi1.metric("Потрачено", money(spent), f"обычные {money(variable_spent)} · {variable_spent - previous_same_total:+,.0f} ₽ к {month_label(previous_month)}".replace(",", " "), delta_color="off")
        kpi2.metric("Темп к лимиту", f"{variable_spent / pace_plan * 100:.0f}%" if pace_plan else "—", f"{variable_spent - pace_plan:+,.0f} ₽ к плану на сегодня".replace(",", " "), delta_color="inverse")
        kpi3, kpi4 = st.columns(2)
        kpi3.metric("Прогноз месяца" if selected == current_month else "Итог месяца", money(projection), f"{projection - cfg['cap']:+,.0f} ₽ к лимиту {money(cfg['cap'])}".replace(",", " "), delta_color="inverse")
        kpi4.metric("Отложено", money(saved), f"{save_rate:.0f}% дохода · цель {cfg['pct']:g}%" + (f" · кешбек и взносы со стороны {money(outside)}" if outside else ""), delta_color="off")

        with st.expander("Как читать эти цифры"):
            st.markdown(
                "- **Потрачено** — все траты месяца; ниже «обычные» — без обязательных платежей (ипотека, связь и т.п.) и их разница с прошлым месяцем за те же дни.\n"
                "- **Темп к лимиту** — обычные траты против плана на сегодня: 100% значит, что идёшь ровно по лимиту, меньше — экономишь. Лимит на обычные траты = лимит месяца − обязательные платежи.\n"
                "- **Прогноз месяца** = уже потраченные обязательные + ещё предстоящие обязательные (один раз) + обычные траты в нынешнем темпе до конца месяца. Ипотека и другие крупные платежи в прогнозе не повторяются.\n"
                "- **Отложено** — сколько из дохода реально ушло в накопления (25%, остаток, поощрения) и какую долю дохода это составляет против цели. Кешбек и взносы со стороны показаны отдельно: они не из дохода."
            )

        st.markdown("#### Последние 7 дней")
        week_days = [today - dt.timedelta(days=i) for i in range(6, -1, -1)]
        weekday_names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
        labels7 = [f"{weekday_names[d.weekday()]} {d.day}" for d in week_days]
        this_week = [sum_between(EV, d, d) for d in week_days]
        week_before = [sum_between(EV, d - dt.timedelta(days=7), d - dt.timedelta(days=7)) for d in week_days]
        last7 = pd.DataFrame({"День": labels7, "Траты": this_week, "Неделей ранее": week_before})
        show_chart(
            alt.Chart(last7).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                x=alt.X("День:N", sort=labels7, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("Траты:Q", title=None, axis=AXIS),
                color=alt.condition(alt.datum["Траты"] > daily_limit, alt.value(RED), alt.value(GREEN)),
                tooltip=["День", "Траты", "Неделей ранее"],
            ).properties(height=170)
        )
        st.caption(f"Обычные траты за каждый из последних 7 дней. Красный — выше дневного ориентира ({money(daily_limit)}).")

        pct_values = [round(cur / prev * 100, 1) if prev > 0 else None for cur, prev in zip(this_week, week_before)]
        pct7 = pd.DataFrame({"День": labels7, "Процент": pct_values})
        st.markdown("#### К прошлой неделе, %")
        if pct7["Процент"].notna().any():
            base_pct = alt.Chart(pct7.dropna()).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                x=alt.X("День:N", sort=labels7, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("Процент:Q", title=None, axis=AXIS),
                color=alt.condition(alt.datum["Процент"] > 100, alt.value(RED), alt.value(GREEN)), tooltip=["День", "Процент"],
            )
            pct_text = alt.Chart(pct7.dropna()).mark_text(dy=-6, color=INK).encode(x=alt.X("День:N", sort=labels7), y="Процент:Q", text=alt.Text("Процент:Q", format=".0f"))
            rule100 = alt.Chart(pd.DataFrame({"y": [100]})).mark_rule(strokeDash=[5, 4], color="#9ca3af").encode(y="y:Q")
            show_chart((base_pct + pct_text + rule100).properties(height=190))
            missing = [label for label, value in zip(labels7, pct_values) if value is None]
            st.caption("100% — столько же, сколько в этот день неделей раньше; выше 100% (красный) — потратил больше, ниже (зелёный) — меньше." + (f" Нет данных для сравнения: {', '.join(missing)}." if missing else ""))
        else:
            st.caption("Не с чем сравнивать: неделей ранее обычных трат не было.")

        st.markdown("#### Где уходят деньги")
        by_group = current_expenses.groupby("g")["a"].sum().sort_values(ascending=False).reset_index()
        if by_group.empty:
            st.caption("В этом месяце трат пока нет.")
        else:
            by_group["Подпись"] = by_group["a"].map(lambda value: f"{money(value)} · {value / spent:.0%}")
            order_groups = list(by_group["g"])
            bars = alt.Chart(by_group).mark_bar(color=BLUE, cornerRadiusEnd=4).encode(
                y=alt.Y("g:N", sort=order_groups, title=None), x=alt.X("a:Q", title=None, axis=AXIS), tooltip=["g", "a"],
            )
            labels = alt.Chart(by_group).mark_text(align="left", dx=4, color=INK).encode(y=alt.Y("g:N", sort=order_groups), x="a:Q", text="Подпись:N")
            show_chart((bars + labels).properties(height=max(120, 34 * len(by_group))))
            st.caption(f"Обязательные: **{money(mandatory)}** ({mandatory / spent:.0%}) · гибкие: **{money(flexible)}** ({flexible / spent:.0%}). Экономить проще на гибких.")

            st.markdown("#### Что изменилось за месяц")
            diff = pd.DataFrame({"Сейчас": current_var.groupby("c")["a"].sum(), "Было": previous_same_var.groupby("c")["a"].sum()}).fillna(0)
            diff["Разница"] = diff["Сейчас"] - diff["Было"]
            growth = diff[diff["Разница"] > 0].sort_values("Разница", ascending=False).head(5)
            decline = diff[diff["Разница"] < 0].sort_values("Разница").head(3)
            changes = pd.concat([growth, decline]).rename_axis("Категория").reset_index()
            if changes.empty:
                st.caption("Существенных изменений нет.")
            else:
                changes["Категория"] = changes["Категория"].map(lambda value: f"{style_of(value)[0]} {value}")
                st.dataframe(changes.round(0), hide_index=True, width="stretch")
                st.caption("Сверху — категории, где траты выросли сильнее всего: первые кандидаты на экономию. Снизу — где стало меньше.")

            top_flex = current_var.groupby("c")["a"].sum().sort_values(ascending=False).head(3)
            if not top_flex.empty:
                potential = float(top_flex.sum()) * 0.2
                names = ", ".join(f"«{name}»" for name in top_flex.index)
                tip = f"Если снизить {names} на 20%, за месяц останется ещё ≈ {money(potential)}"
                if monthly_addition > 0:
                    tip += f" — цель приблизится примерно на {potential * 30.4 / monthly_addition:.0f} дн."
                st.info(tip)

        st.markdown("#### Обычные траты по дням месяца")
        daily_data = pd.DataFrame({"День": range(1, days_in_month + 1)})
        daily_data["Траты"] = [
            float(current_var.loc[current_var["d"] == dt.date(year, month_number, day_number), "a"].sum())
            for day_number in daily_data["День"]
        ]
        daily_data["Накопительно"] = daily_data["Траты"].cumsum()
        daily_data["Лимит"] = [var_limit / days_in_month * day_number for day_number in daily_data["День"]]
        if selected == current_month:
            daily_data.loc[daily_data["День"] > today.day, "Накопительно"] = None
        day_limit = var_limit / days_in_month if days_in_month else 0
        show_chart(
            alt.Chart(daily_data).mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                x=alt.X("День:O", axis=alt.Axis(labelAngle=0, values=list(range(1, days_in_month + 1, 3)))),
                y=alt.Y("Траты:Q", title=None, axis=AXIS),
                color=alt.condition(alt.datum["Траты"] > day_limit, alt.value(RED), alt.value(GREEN)),
                tooltip=["День", "Траты"],
            ).properties(height=170)
        )
        st.caption("Без обязательных платежей. Красные дни — выше дневного лимита на обычные траты: видно, когда случаются «пробои» бюджета.")
        line_data = daily_data.melt("День", ["Накопительно", "Лимит"], "Показатель", "Значение")
        show_chart(
            alt.Chart(line_data).mark_line(strokeWidth=3).encode(
                x=alt.X("День:Q", title=None, axis=AXIS), y=alt.Y("Значение:Q", title=None, axis=AXIS),
                color=alt.Color("Показатель:N", scale=alt.Scale(domain=["Накопительно", "Лимит"], range=[BLUE, "#9ca3af"]), title=None),
                strokeDash=alt.condition(alt.datum["Показатель"] == "Лимит", alt.value([5, 4]), alt.value([0])),
                tooltip=["День", "Показатель", "Значение"],
            ).properties(height=170)
        )
        st.caption("Синяя линия выше пунктирной — обычные траты идут быстрее плана, и есть риск выйти за лимит месяца.")

        weekday_window = EV[EV["d"] >= today - dt.timedelta(days=84)]
        if not weekday_window.empty:
            names = ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            by_weekday = weekday_window.groupby(weekday_window["d"].map(lambda value: value.weekday()))["a"].sum() / 12
            weekday_data = pd.DataFrame({"День недели": names, "В среднем": [float(by_weekday.get(index, 0)) for index in range(7)]})
            st.markdown("#### В какие дни недели тратишь больше")
            show_chart(
                alt.Chart(weekday_data).mark_bar(color=BLUE, cornerRadiusTopLeft=3, cornerRadiusTopRight=3).encode(
                    x=alt.X("День недели:N", sort=names, title=None, axis=alt.Axis(labelAngle=0)), y=alt.Y("В среднем:Q", title=None, axis=AXIS), tooltip=["День недели", "В среднем"],
                ).properties(height=150)
            )
            st.caption("Средние обычные траты по дням недели за последние 12 недель — помогает понять привычки (например, выходные).")

        if not current_expenses.empty:
            st.markdown("#### Крупнейшие траты месяца")
            biggest = current_expenses.nlargest(10, "a")[["d", "c", "a", "n"]].copy()
            biggest["c"] = biggest["c"].map(lambda value: f"{style_of(value)[0]} {value}")
            st.dataframe(biggest.rename(columns={"d": "Дата", "c": "Категория", "a": "Сумма", "n": "Комментарий"}), hide_index=True, width="stretch")
            st.caption("Разовые крупные покупки обычно дают основную часть месяца — их стоит планировать заранее.")

        monthly_rows = []
        for month in sorted(set(F["m"].tolist()) | set(monthly))[-12:]:
            month_spent = float(E.loc[E["m"] == month, "a"].sum())
            month_income_value = (
                monthly[month]["inc"] if month in monthly
                else safe_float(D["inc"].get(month, cfg["income"]), cfg["income"]) + float(I.loc[I["m"] == month, "a"].sum())
            )
            month_saved = float(S.loc[(S["m"] == month) & S["k"].isin(["p25", "rest", "bonus"]), "a"].sum())
            monthly_rows.append({
                "Месяц": month_label(month), "Доход": month_income_value, "Траты": month_spent, "Отложено": month_saved,
                "% отложено": round(month_saved / month_income_value * 100) if month_income_value else 0,
            })
        monthly_table = pd.DataFrame(monthly_rows)
        if not monthly_table.empty:
            st.markdown("#### Динамика по месяцам")
            show_chart(
                alt.Chart(monthly_table.melt("Месяц", ["Доход", "Траты", "Отложено"], "Тип", "Сумма")).mark_bar().encode(
                    x=alt.X("Месяц:N", sort=list(monthly_table["Месяц"]), title=None), y=alt.Y("Сумма:Q", title=None, axis=AXIS), xOffset="Тип:N",
                    color=alt.Color("Тип:N", scale=alt.Scale(domain=["Доход", "Траты", "Отложено"], range=[BLUE, RED, GREEN]), title=None),
                    tooltip=["Месяц", "Тип", "Сумма"],
                ).properties(height=220)
            )
            st.dataframe(monthly_table.iloc[::-1].round(0), hide_index=True, width="stretch")
            st.caption("«Отложено» — из дохода (без кешбека и взносов со стороны). Главный вопрос: доходит ли «% отложено» до цели (25% и выше) и не съедают ли траты доход.")


    # ========================= Накопления =========================

    if page == P_SAV:
        st.metric("Накоплено", money(balance), f"проценты {money(interest)}", delta_color="off")
        savings_col1, savings_col2 = st.columns(2)
        savings_col1.metric("Вложено своих", money(principal))
        savings_col2.metric("Проценты за год на текущую сумму", money(year_interest), f"≈ {money(year_interest / 12)} в месяц", delta_color="off")
        forecast_col1, forecast_col2 = st.columns(2)
        forecast_col1.metric("Доход с вклада за год (прогноз)", money(year_interest_total), "с учётом будущих взносов", delta_color="off")
        forecast_col2.metric("Накопления через год (прогноз)", money(year_balance), f"взносы +{money(year_contributions)} · проценты +{money(year_interest_total)}", delta_color="off")
        st.caption(
            f"Прогноз на 12 месяцев: сейчас {money(balance)}, каждый месяц добавляется ≈ {money(monthly_addition)} "
            f"(свободные деньги при нынешних тратах), ставка {cfg['srate']:g}% годовых с ежедневной капитализацией. "
            "Обязательные платежи учтены один раз в месяц. Это ориентир, а не обещание."
        )

        with st.expander("Ставка и стартовая сумма", expanded=False):
            with st.form("savings_settings_form"):
                new_rate = st.number_input("Ставка по накоплениям, % годовых", min_value=0.0, max_value=100.0, value=float(cfg["srate"]), step=0.5, key="set_srate")
                new_start = st.number_input("Сумма накоплений на дату старта, ₽", min_value=0.0, value=float(cfg["start"]), step=1000.0, key="set_start")
                new_sdate = st.date_input("Дата, с которой считать проценты", safe_date(cfg["sdate"], today), key="set_sdate", format="DD.MM.YYYY")
                if st.form_submit_button("Сохранить", type="primary"):
                    cfg["srate"], cfg["start"], cfg["sdate"] = float(new_rate), float(new_start), str(new_sdate)
                    log("savings_settings_saved", rate=float(new_rate))
                    commit()
            st.caption("Проценты начисляются ежедневно с капитализацией; кешбек включается в накопления.")

        chart_months = sorted(monthly)[-12:]
        savings_chart = pd.DataFrame({
            "Месяц": [month_label(month) for month in chart_months],
            "Накоплено": [
                savings_engine(min(today, dt.date(int(month[:4]), int(month[5:]), calendar.monthrange(int(month[:4]), int(month[5:]))[1])))[0]
                for month in chart_months
            ],
        })
        if len(savings_chart) > 1:
            show_chart(
                alt.Chart(savings_chart).mark_area(line={"color": GREEN}, opacity=0.25).encode(
                    x=alt.X("Месяц:N", sort=list(savings_chart["Месяц"]), title=None), y=alt.Y("Накоплено:Q", title=None, axis=AXIS), tooltip=["Месяц", "Накоплено"],
                ).properties(height=180)
            )

        st.markdown("#### Операции")
        saving_list = st.container(key="list_savings")
        for entry in D["sav"][-15:][::-1]:
            label = operation_name(entry.get("k"))
            sign = "−" if entry.get("k") == "wd" else "+"
            if record_line(saving_list, label, entry, sign, f"delete_saving_{entry['id']}"):
                trash("sav", entry)
                commit()


    # ========================= История =========================

    if page == P_HIS:
        date_range = st.date_input("Период", (today.replace(day=1), today), key="history_period", format="DD.MM.YYYY")
        type_labels = {"Траты": "e", "Кешбеки": "cb", "Доп. доходы": "in"}
        with st.expander("Фильтры и поиск"):
            search_text = st.text_input("Поиск по комментарию", key="history_search")
            selected_categories = st.multiselect("Категории", sorted(set(D["cats"]) | set(F["c"])), key="history_categories", placeholder="Все")
            selected_types = st.multiselect("Тип", list(type_labels), default=list(type_labels), key="history_types")

        history = F[F["t"].isin([type_labels[label] for label in selected_types])].copy()
        if isinstance(date_range, (tuple, list)) and len(date_range) == 2:
            history = history[(history["d"] >= date_range[0]) & (history["d"] <= date_range[1])]
        if selected_categories:
            history = history[history["c"].isin(selected_categories)]
        if search_text:
            history = history[history["n"].fillna("").astype(str).str.contains(search_text, case=False, regex=False)]
        history = history.sort_values(["d", "id"], ascending=False)

        st.caption(f"Найдено: {len(history)} · траты {money(history.loc[history['t'] == 'e', 'a'].sum())}" + (" · показаны первые 300" if len(history) > 300 else ""))
        st.download_button("Скачать CSV", history[["d", "c", "a", "n", "t"]].to_csv(index=False).encode("utf-8-sig"), "expenses.csv", mime="text/csv", key="download_csv")

        editable = history.head(300)[["id", "d", "c", "a", "n"]].assign(Удалить=False).set_index("id")
        # Ключ таблицы зависит от набора и содержимого строк: иначе Streamlit помнит правки по НОМЕРУ строки
        # и после сохранения/фильтра применяет их к чужим записям (суммы «прыгают», записи удаляются сами).
        history_sig = int(hashlib.md5(repr(tuple((int(i), str(r.d), r.c, float(r.a), str(r.n)) for i, r in editable.iterrows())).encode()).hexdigest()[:8], 16)
        editor_key = f"history_editor_{st.session_state.get('history_gen', 0)}_{history_sig}"
        edited_history = st.data_editor(
            editable, hide_index=True, width="stretch", key=editor_key,
            column_config={
                "d": st.column_config.DateColumn("Дата", format="DD.MM.YY"),
                "c": st.column_config.SelectboxColumn("Категория", options=sorted(set(D["cats"]) | set(F["c"]) | {"Кешбек", "Доп. доход"})),
                "a": st.column_config.NumberColumn("Сумма", min_value=0.01),
                "n": st.column_config.TextColumn("Комментарий"),
                "Удалить": st.column_config.CheckboxColumn("Удалить"),
            },
        )

        if st.button("Сохранить изменения", type="primary", key="save_history"):
            by_id = {str(entry["id"]): entry for entry in D["exp"]}
            invalid, changed_rows, to_delete, to_change = False, 0, [], []
            for row_id, row in edited_history.iterrows():
                entry = by_id.get(str(row_id))
                if entry is None:
                    continue
                if row["Удалить"]:
                    to_delete.append(entry)
                    continue
                try:
                    amount = float(row["a"])
                    parsed_date = pd.to_datetime(row["d"], errors="raise").date()
                    category = str(row["c"]).strip()
                    if amount <= 0 or not category or category == "nan":
                        raise ValueError("Сумма должна быть положительной, категория — заполненной.")
                except Exception as error:
                    log("validation_error", where="history", error=str(error)[:120])
                    st.error(f"Проверь запись {entry['d']} · {entry['c']} · {money(entry['a'])}: сумма должна быть больше нуля, дата и категория — заполнены. Пока ничего не изменено.")
                    invalid = True
                    break
                new_values = dict(
                    d=str(parsed_date), c=category, a=amount, n="" if pd.isna(row["n"]) else str(row["n"]),
                    t="cb" if category == "Кешбек" else "in" if category == "Доп. доход" else "e",
                )
                # меняем только то, что реально поменялось (сравнение по id, а не по позиции строки)
                if any(entry.get(k) != v for k, v in new_values.items() if k != "t") or entry.get("t") != new_values["t"]:
                    to_change.append((entry, new_values))
            if not invalid:
                for entry in to_delete:
                    trash("exp", entry)
                for entry, new_values in to_change:
                    log("history_edit", old=entry.get("a"), new=new_values["a"])
                    entry.update(new_values)
                changed_rows, deleted_rows = len(to_change), len(to_delete)
                D["exp"].sort(key=lambda item: (item["d"], item["id"]))
                st.session_state["history_gen"] = st.session_state.get("history_gen", 0) + 1
                log("history_saved", changed=changed_rows, deleted=deleted_rows)
                commit()

        st.caption("Удалённые записи попадают в корзину в разделе «Ещё».")


    # ========================= Группы =========================

    if page == P_GRP:
        groups_order = list(dict.fromkeys(D["cats"].values()))
        with st.expander(f"Что значит группа «{MANDATORY}»"):
            st.info(
                f"**Группа «{MANDATORY}»** — обязательные платежи (ипотека, связь, кварплата…). Они не входят в обычные траты и в прогнозах "
                "считаются один раз в месяц, а регулярные платежи из этой группы вычитаются из остатка с 1-го числа. "
                "Любую категорию можно сделать обязательной — выбери ей эту группу. Регулярность платежа сама по себе обязательной его не делает."
            )
        st.markdown("#### Категории")
        editing = st.session_state.get("edit_cat")
        group_tiles = []
        for group in groups_order:
            st.caption(group)
            with st.container(horizontal=True):
                for category in [c for c in D["cats"] if D["cats"][c] == group]:
                    key = f"grp_{cat_ids[category]}"
                    group_tiles.append((key, category))
                    st.button(f"{style_of(category)[0]} {category}", key=key, on_click=open_editor, args=(category,))
        st.button("Новая категория", key="new_category", on_click=open_editor, args=(None,))
        st.html(tile_css(group_tiles, editing if editing in D["cats"] else None))

        if editing == NEW_CATEGORY or editing in D["cats"]:
            is_new = editing == NEW_CATEGORY
            with st.container(key="card_edit"):
                st.markdown("#### Новая категория" if is_new else f"#### {style_of(editing)[0]} {editing}")
                st.text_input("Название", key="edit_name")
                st.selectbox("Группа", (groups_order or ["Прочее"]) + [NEW_GROUP], key="edit_group")
                if st.session_state.get("edit_group") == NEW_GROUP:
                    st.text_input("Название новой группы", key="edit_new_group")
                current_icon = st.session_state.get("edit_icon")
                st.pills("Иконка", ICONS + ([current_icon] if current_icon and current_icon not in ICONS else []), key="edit_icon", selection_mode="single")
                st.pills("Цвет", list(COLORS), key="edit_color", selection_mode="single", format_func=lambda name: f"{COLOR_EMOJI.get(name, '')} {name}")
                save_col, cancel_col = st.columns(2)
                if save_col.button("Сохранить категорию", type="primary", key="edit_save"):
                    name = (st.session_state.get("edit_name") or "").strip()
                    group = (st.session_state.get("edit_new_group") or "").strip() if st.session_state.get("edit_group") == NEW_GROUP else st.session_state.get("edit_group")
                    if not name:
                        st.error("Введи название категории.")
                    elif name in ("Кешбек", "Доп. доход"):
                        st.error("Это служебное название, выбери другое.")
                    elif name != editing and name in D["cats"]:
                        st.error("Категория с таким названием уже есть.")
                    elif not group:
                        st.error("Введи название новой группы.")
                    else:
                        icon = st.session_state.get("edit_icon") or ""
                        color = st.session_state.get("edit_color") or ""
                        if not is_new and name != editing:
                            rename_category(editing, name)
                        D["cats"][name] = group
                        D["style"][name] = {"i": icon, "c": color if color in COLORS else ""}
                        log("category_saved", new=is_new, renamed=(not is_new and name != editing), group=group)
                        st.session_state["edit_cat"] = None
                        commit()
                if cancel_col.button("Отмена", key="edit_cancel"):
                    st.session_state["edit_cat"] = None
                    st.rerun()
                if not is_new:
                    with st.expander("Удалить категорию"):
                        used = sum(1 for entry in D["exp"] if entry.get("c") == editing)
                        st.caption(f"Записей в этой категории: {used}. Их можно перенести в другую категорию или оставить как есть (тогда они попадут в группу «Прочее»).")
                        targets = ["— оставить как есть —"] + [c for c in D["cats"] if c != editing]
                        st.selectbox("Куда перенести записи", targets, key="edit_move")
                        confirm_n = st.session_state.get("confirm_n", 0)      # ключ меняется после удаления, чтобы галочка снова была пустой
                        confirm = st.checkbox("Да, удалить категорию", key=f"edit_confirm_{confirm_n}")
                        if st.button("Удалить категорию", key="edit_delete", disabled=not confirm):
                            if len(D["cats"]) <= 1:
                                st.error("Нельзя удалить последнюю категорию.")
                            else:
                                target = st.session_state.get("edit_move")
                                if target in D["cats"]:
                                    move_category_records(editing, target)
                                D["cats"].pop(editing, None)
                                D["style"].pop(editing, None)
                                log("category_deleted", moved_to=target if target in D["cats"] else None, used=used)
                                st.session_state["edit_cat"] = None
                                st.session_state["confirm_n"] = confirm_n + 1
                                commit()

        editable_groups = [group for group in groups_order if group != MANDATORY]
        with st.expander("Группы: переименовать или удалить"):
            st.caption(f"Группа «{MANDATORY}» особая — её название менять нельзя. Новую группу создаёшь при добавлении или изменении категории.")
            if editable_groups:
                chosen_group = st.selectbox("Группа", editable_groups, key="grp_manage_select")
                new_group_name = st.text_input("Новое название группы", key="grp_manage_name")
                if st.button("Переименовать группу", key="grp_rename"):
                    new_group_name = new_group_name.strip()
                    if not new_group_name:
                        st.error("Введи новое название.")
                    elif new_group_name == MANDATORY:
                        st.error(f"Название «{MANDATORY}» зарезервировано.")
                    else:
                        D["cats"] = {key: (new_group_name if value == chosen_group else value) for key, value in D["cats"].items()}
                        if chosen_group in D["bud"]:
                            D["bud"][new_group_name] = D["bud"].pop(chosen_group)
                        log("group_renamed")
                        st.session_state["edit_cat"] = None
                        commit()
                targets_group = [group for group in groups_order if group != chosen_group]
                if targets_group:
                    move_to = st.selectbox("Куда перенести категории при удалении группы", targets_group, key="grp_manage_target")
                    group_confirm_n = st.session_state.get("confirm_n", 0)
                    confirm_group = st.checkbox("Да, удалить группу", key=f"grp_manage_confirm_{group_confirm_n}")
                    if st.button("Удалить группу", key="grp_delete", disabled=not confirm_group):
                        D["cats"] = {key: (move_to if value == chosen_group else value) for key, value in D["cats"].items()}
                        D["bud"].pop(chosen_group, None)
                        log("group_deleted")
                        st.session_state["edit_cat"] = None
                        st.session_state["confirm_n"] = group_confirm_n + 1
                        commit()
            else:
                st.caption("Пока есть только группа «Обязательные».")

        st.markdown("#### Бюджеты по группам")
        st.caption("Лимит на группу в месяц; 0 — без лимита. На главной видно, сколько уже потрачено.")
        with st.form("budgets_form"):
            budget_values = {}
            for index, group in enumerate(groups_order):
                budget_values[group] = st.number_input(group, min_value=0.0, value=float(safe_float(D["bud"].get(group, 0))), step=1000.0, format="%g", key=f"bud_{index}")
            if st.form_submit_button("Сохранить бюджеты", key="save_budgets"):
                D["bud"] = {group: float(value) for group, value in budget_values.items() if value and value > 0}
                log("budgets_saved", groups=len(D["bud"]))
                commit()

        st.markdown("#### Регулярные платежи")
        st.caption(
            "Платёж сам добавляется в расходы в свой день месяца. Если его категория в группе «Обязательные», он вычитается из остатка с 1-го числа. "
            "Платёж из другой группы остаётся обычной тратой."
        )
        category_names = sorted(D["cats"])
        for index, item in enumerate(D["rec"]):
            if not isinstance(item, dict):
                continue
            item_id = item.get("id", index)
            mandatory_badge = " · обязательный" if D["cats"].get(item.get("c")) == MANDATORY else ""
            with st.expander(f"{style_of(item.get('c'))[0]} {item.get('c')} · {money(item.get('a'))} · {int(item.get('day', 1))}-го{mandatory_badge}"):
                with st.form(f"rec_form_{item_id}"):
                    rec_cat = st.selectbox("Категория", category_names, index=category_names.index(item["c"]) if item.get("c") in category_names else 0, key=f"rec_c_{item_id}")
                    rec_amount = st.number_input("Сумма, ₽", min_value=0.0, value=float(safe_float(item.get("a"))), step=100.0, format="%g", key=f"rec_a_{item_id}")
                    rec_day = st.number_input("День месяца", min_value=1, max_value=31, value=int(safe_float(item.get("day"), 1)), step=1, key=f"rec_d_{item_id}")
                    rec_note = st.text_input("Комментарий", value=str(item.get("n", "")), key=f"rec_n_{item_id}")
                    save_rec_col, delete_rec_col = st.columns(2)
                    if save_rec_col.form_submit_button("Сохранить платёж", key=f"rec_save_{item_id}"):
                        if not rec_amount or rec_amount <= 0:
                            st.error("Введи сумму больше нуля.")
                        else:
                            item.update(c=rec_cat, a=float(rec_amount), day=int(rec_day), n=rec_note.strip())
                            log("recurring_saved", action="edit")
                            commit()
                    if delete_rec_col.form_submit_button("Удалить платёж", key=f"rec_delete_{item_id}"):
                        D["rec"] = [other for other in D["rec"] if other is not item]
                        log("recurring_saved", action="delete")
                        commit()
        with st.expander("Добавить регулярный платёж"):
            with st.form("rec_new_form"):
                new_cat = st.selectbox("Категория", category_names, key="rec_new_c")
                new_amount = st.number_input("Сумма, ₽", min_value=0.0, value=None, step=100.0, format="%g", placeholder="Например, 22147", key="rec_new_a")
                new_day = st.number_input("День месяца", min_value=1, max_value=31, value=min(today.day, 28), step=1, key="rec_new_d")
                new_note = st.text_input("Комментарий", key="rec_new_n")
                if st.form_submit_button("Добавить платёж", key="rec_new_submit"):
                    if not new_amount or new_amount <= 0:
                        st.error("Введи сумму больше нуля.")
                    else:
                        previous_year, previous_month_number = month_before(today.year, today.month)
                        last_month = current_month if int(new_day) <= today.day else f"{previous_year}-{previous_month_number:02d}"   # день прошёл — считаем внесённым вручную
                        D["rec"].append({"id": uid(), "c": new_cat, "a": float(new_amount), "day": int(new_day), "n": new_note.strip(), "last": last_month})
                        log("recurring_saved", action="add")
                        commit()


    # ========================= Ещё: настройки, корзина, копии, логи =========================

    if page == P_MORE:
        st.markdown("#### Настройки")
        with st.form("settings_form"):
            new_goal = st.number_input("Цель, ₽", min_value=1.0, value=float(cfg["goal"]), step=10000.0, format="%.0f", key="set_goal")
            new_income = st.number_input("Стандартный доход в месяц, ₽", min_value=0.0, value=float(cfg["income"]), step=1000.0, format="%.0f", key="set_income")
            new_pct = st.number_input("Откладывать, % дохода", min_value=0.0, max_value=100.0, value=float(cfg["pct"]), step=1.0, key="set_pct")
            new_cap = st.number_input("Лимит трат в месяц, ₽", min_value=0.0, value=float(cfg["cap"]), step=1000.0, format="%.0f", key="set_cap")
            new_frm = st.date_input("Начало учёта остатков (месяц старта)", safe_date(cfg["frm"], today), key="set_frm", format="DD.MM.YYYY")
            if st.form_submit_button("Сохранить настройки", type="primary"):
                cfg.update(goal=float(new_goal), income=float(new_income), pct=float(new_pct), cap=float(new_cap), frm=str(min(new_frm, today)))
                log("settings_saved")
                commit()

        st.markdown("#### Корзина")
        if D["trash"]:
            if st.button("Вернуть всё удалённое", key="restore_all_trash"):
                for item in D["trash"]:
                    kind, entry = item.get("k"), item.get("e", {})
                    if kind in ("exp", "sav") and "id" in entry and str(entry["id"]) not in {str(v["id"]) for v in D[kind]}:
                        D[kind].append(entry)
                D["trash"] = []
                for key in ("exp", "sav"):
                    D[key].sort(key=lambda item: (item["d"], item["id"]))
                log("trash_restore_all")
                commit()
            for item in D["trash"][-10:][::-1]:
                entry = item.get("e", {})
                with st.container(horizontal=True, vertical_alignment="center", gap="small"):
                    st.markdown(f"{entry.get('c') or operation_name(entry.get('k'))} · **{money(entry.get('a', 0))}**  \n:gray[:small[{short_day(str(entry.get('d', '')))}, удалено {short_day(item.get('ts', '')[:10])}]]", width="stretch")
                    back = st.button("Вернуть", key=f"restore_{item.get('k')}_{item.get('id')}")
                if back:
                    kind = item.get("k")
                    if kind in ("exp", "sav"):
                        D["trash"].remove(item)
                        if str(entry.get("id")) not in {str(v["id"]) for v in D[kind]}:
                            D[kind].append(entry)
                        D[kind].sort(key=lambda value: (value["d"], value["id"]))
                        log("trash_restore_one", kind=kind)
                        commit()
        else:
            st.caption("Корзина пуста.")

        st.markdown("#### Резервные копии")
        st.caption("Резервная копия предыдущего состояния создаётся при каждом успешном сохранении.")
        try:
            backup_names = slist()
        except Exception as error:
            backup_names = []
            st.error(f"Не удалось получить список резервных копий: {error}")

        if backup_names:
            selected_backup = st.selectbox(
                "Версия", backup_names[:200], key="backup_select",
                format_func=lambda name: f"{name[:4]}-{name[4:6]}-{name[6:8]} {name[9:11]}:{name[11:13]}:{name[13:15]}" if len(name) >= 15 else name,
            )
            if st.button("Показать, что в копии", key="show_backup"):
                try:
                    preview_data = sget("backups/" + selected_backup)
                    if preview_data is None:
                        st.error("Файл резервной копии не найден.")
                    else:
                        st.session_state.backup_preview = migrate(preview_data)
                except Exception as error:
                    st.error(f"Не удалось прочитать копию: {error}")

            preview = st.session_state.get("backup_preview")
            if preview:
                st.info(
                    f"Записей расходов/доходов: {len(preview['exp'])} · операций накоплений: {len(preview['sav'])} · "
                    f"категорий: {len(preview['cats'])} · групп: {len(set(preview['cats'].values()))}"
                )
                restore_all_col, restore_groups_col, restore_records_col = st.columns(3)
                if restore_all_col.button("Восстановить всё", key="restore_backup_all"):
                    try:
                        remote_now = sget("data.json")
                        st.session_state.base = (remote_now or {}).get("rev", 0)
                        st.session_state.D = migrate(copy.deepcopy(preview))
                        st.session_state["snap"] = migrate(copy.deepcopy(remote_now)) if remote_now else copy.deepcopy(st.session_state.D)
                        log("backup_restore", mode="all")
                        commit()
                    except Exception as error:
                        st.error(f"Не удалось восстановить копию: {error}")
                if restore_groups_col.button("Только группы и бюджеты", key="restore_backup_groups"):
                    D["cats"], D["bud"], D["rec"], D["style"] = (copy.deepcopy(preview[name]) for name in ("cats", "bud", "rec", "style"))
                    log("backup_restore", mode="groups")
                    commit()
                if restore_records_col.button("Только траты и накопления", key="restore_backup_records"):
                    D["exp"], D["sav"], D["inc"] = (copy.deepcopy(preview[name]) for name in ("exp", "sav", "inc"))
                    log("backup_restore", mode="records")
                    commit()
        else:
            st.caption("Резервных копий пока нет.")

        refresh_col, download_col = st.columns(2)
        if refresh_col.button("Обновить с Яндекс.Диска", key="refresh_remote"):
            if st.session_state.get("unsaved"):
                st.error("Есть несохранённые изменения — сначала нажми «Повторить сохранение» вверху, иначе они пропадут.")
            else:
                try:
                    remote_data = sget("data.json")
                    if remote_data is None:
                        st.warning("На Яндекс.Диске пока нет основного файла.")
                    else:
                        st.session_state.D = migrate(remote_data)
                        st.session_state.base = remote_data.get("rev", 0)
                        st.session_state["snap"] = copy.deepcopy(st.session_state.D)
                        log("refresh_remote")
                        st.rerun()
                except Exception as error:
                    log("refresh_fail", error=str(error)[:200])
                    st.error(f"Не удалось обновить данные: {error}")
        download_col.download_button("Скачать полную копию", json.dumps(D, ensure_ascii=False, indent=2), "million-backup.json", mime="application/json", key="download_backup")

        backup_file = st.file_uploader("Восстановить из файла копии (JSON)", type="json", key="json_backup_upload")
        if backup_file and st.button("Загрузить файл в приложение", key="import_json"):
            try:
                imported = migrate(json.load(backup_file))
                st.session_state.D = merge(D, imported)
                log("import_json", exp=len(imported["exp"]))
                commit()
            except Exception as error:
                log("import_json_fail", error=str(error)[:200])
                st.error(f"Не удалось импортировать JSON: {error}")

        st.markdown("#### Импорт из Excel")
        excel_file = st.file_uploader("Файл .xlsx", type="xlsx", key="excel_import")
        if excel_file and st.button("Импортировать", key="import_excel"):
            try:
                excel_file.seek(0)
                excel_data = pd.read_excel(excel_file, sheet_name="Расходы", header=None)
                if excel_data.empty or excel_data.shape[1] < 9:
                    raise ValueError("В листе «Расходы» недостаточно столбцов.")
                header_rows = excel_data.index[excel_data.iloc[:, 0].astype(str).str.strip() == "Дата и время"].tolist()
                if not header_rows:
                    raise ValueError("Не найдена строка заголовка «Дата и время».")

                existing = {(e.get("d"), e.get("c"), safe_float(e.get("a")), e.get("n", "")) for e in D["exp"]}
                imported_count = 0
                for _, row in excel_data.iloc[header_rows[0] + 1:].iterrows():
                    parsed_date = pd.to_datetime(row.iloc[0], errors="coerce")
                    category = "" if pd.isna(row.iloc[1]) else str(row.iloc[1]).strip()
                    amount = pd.to_numeric(row.iloc[3], errors="coerce")
                    comment = "" if pd.isna(row.iloc[8]) else str(row.iloc[8]).strip()
                    if pd.isna(parsed_date) or pd.isna(amount) or float(amount) <= 0 or not category or category in ("Накопления", "nan"):
                        continue
                    date_text = str(parsed_date.date())
                    key = (date_text, category, float(amount), comment)
                    if key in existing:
                        continue
                    D["cats"].setdefault(category, "Прочее")
                    existing.add(key)
                    add("exp", via="excel", d=date_text, c=category, a=float(amount), n=comment, t="e")
                    imported_count += 1
                st.success(f"Добавлено записей: {imported_count}")
                log("import_excel", count=imported_count)
                commit()
            except Exception as error:
                log("import_excel_fail", error=str(error)[:200])
                st.error(f"Не удалось импортировать Excel: {error}")

        st.markdown("#### Логи")
        st.caption("Действия, ошибки и время работы пишутся на Яндекс.Диск в папку «logs» (по файлу на каждый сеанс). Паролей, токенов и комментариев к тратам в логах нет.")
        session_events = st.session_state.get("log_all", [])
        log_col1, log_col2 = st.columns(2)
        if log_col1.button("Отправить логи сейчас", key="flush_logs"):
            if flush_logs():
                st.success("Логи записаны на Яндекс.Диск.")
            else:
                st.error("Не удалось записать логи (они остаются в сессии).")
        log_col2.download_button("Лог этого сеанса", json.dumps(session_events, ensure_ascii=False, indent=2), "session-log.json", mime="application/json", key="download_session_log")
        st.caption(f"Событий в этом сеансе: {len(session_events)} · версия приложения {APP_VERSION} · Streamlit {st.__version__}")
        if st.button("Собрать все логи в один файл", key="collect_logs"):
            try:
                collected = []
                for name in slist("logs")[:300]:
                    part = sget("logs/" + name)
                    if isinstance(part, dict):
                        collected.append(part)
                st.session_state["all_logs_json"] = json.dumps(collected, ensure_ascii=False, indent=2)
                st.session_state["all_logs_count"] = len(collected)
            except Exception as error:
                st.error(f"Не удалось собрать логи: {error}")
        if st.session_state.get("all_logs_json"):
            st.download_button(f"Скачать все логи ({st.session_state.get('all_logs_count', 0)} сеансов)", st.session_state["all_logs_json"], "all-logs.json", mime="application/json", key="download_all_logs")



try:
    run_ui()
except Exception as error:            # сбой интерфейса: записываем в лог и показываем стандартную ошибку Streamlit
    log("ui_exception", error=str(error)[:300], trace=traceback.format_exc()[-1200:])
    flush_logs()
    raise
