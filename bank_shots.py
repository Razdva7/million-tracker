"""Чтение скринов банковских приложений: картинка → строки «дата, название, сумма».

Только обработка картинок и текста, без интерфейса. Работает на Tesseract (packages.txt),
наружу ничего не отправляет и на диск ничего не сохраняет (временные файлы удаляются сразу).
"""
import datetime as dt
import difflib
import io
import os
import re
import shutil
import subprocess
import tempfile
from collections import Counter

import numpy as np
from PIL import Image, ImageOps

BASE_W = 1656                      # к этой ширине приводим скрин: так размер букв не зависит от телефона
MONTHS = ["января", "февраля", "марта", "апреля", "мая", "июня", "июля", "августа", "сентября", "октября", "ноября", "декабря"]
MENU = {"главная", "главный", "платежи", "история", "чат", "чаты", "продукты", "другое", "ещё", "еще", "карты", "сервисы"}
LOOKALIKE = str.maketrans("ABCEHKMOPTXYaceopxykmtnub3", "АВСЕНКМОРТХУасеорхукмтпив3")


class ShotError(Exception):
    """Понятная пользователю ошибка чтения скрина."""


def ready():
    """'' если всё установлено, иначе — чего не хватает."""
    if not shutil.which("tesseract"):
        return "На сервере нет программы чтения текста Tesseract: положи файл packages.txt рядом с app.py и перезапусти приложение (Reboot)."
    langs = subprocess.run(["tesseract", "--list-langs"], capture_output=True, text=True).stdout.split()
    return "" if "rus" in langs else "Не установлен русский язык Tesseract: в packages.txt должна быть строка tesseract-ocr-rus."


def norm(text):
    """Нормальная форма для сравнения: без регистра, латинские двойники приведены к кириллице."""
    text = str(text).translate(LOOKALIKE).lower().replace("ё", "е")
    return re.sub(r"[^a-zа-я0-9]+", " ", text).strip()


def _tesseract(images, *args):
    """Один запуск Tesseract на пачку картинок — заметно быстрее, чем запуск на каждую."""
    with tempfile.TemporaryDirectory() as folder:
        names = []
        for index, image in enumerate(images):
            names.append(os.path.join(folder, f"{index}.png"))
            image.save(names[-1], compress_level=1)
        listing = os.path.join(folder, "list.txt")
        with open(listing, "w", encoding="utf-8") as handle:
            handle.write("\n".join(names))
        env = {**os.environ, "OMP_THREAD_LIMIT": "1"}
        run = subprocess.run(["tesseract", listing, "stdout", *args], capture_output=True, env=env, timeout=120)
        if run.returncode:
            raise ShotError("Tesseract не смог прочитать картинку: " + run.stderr.decode("utf-8", "replace")[-200:])
        return run.stdout.decode("utf-8", "replace")


def _load(blob):
    try:
        image = Image.open(io.BytesIO(blob))
        if image.width * image.height > 60_000_000:
            raise ShotError("Слишком большая картинка.")
        image = ImageOps.exif_transpose(image).convert("RGB")
    except ShotError:
        raise
    except Exception as error:
        raise ShotError("Файл не открывается как картинка.") from error
    if image.width < 300 or image.height < 100:
        raise ShotError("Картинка слишком маленькая, текст не прочитать.")
    scale = min(BASE_W / image.width, 30_000 / image.height)
    return image.resize((round(image.width * scale), round(image.height * scale)), Image.LANCZOS)


def _words(gray):
    """Слова страницы с координатами."""
    out = []
    for line in _tesseract([gray], "-l", "rus+eng", "--psm", "6", "tsv").splitlines()[1:]:
        cell = line.split("\t")
        if len(cell) == 12 and cell[0] == "5" and cell[11].strip():
            x, y, w, h = map(int, cell[6:10])
            out.append({"x": x, "r": x + w, "y": y + h / 2, "h": h, "t": cell[11].strip()})
    return out


def _spans(flags, gap=0):
    """Отрезки подряд идущих True; разрывы не длиннее gap склеиваются."""
    index = np.flatnonzero(flags)
    if not len(index):
        return []
    cuts = np.flatnonzero(np.diff(index) > gap + 1)
    starts = np.r_[index[0], index[cuts + 1]]
    ends = np.r_[index[cuts], index[-1]] + 1
    return list(zip(starts.tolist(), ends.tolist()))


def _amounts(rgb, gray):
    """Ищет суммы у правого края и разбирает каждую на знаки. gray: тёмный текст на светлом фоне."""
    height, width = gray.shape
    left = int(width * 0.45)
    zone = gray[:, left:]
    back = np.median(zone, axis=1, keepdims=True)
    ink = (back - zone) > 55                                 # текст темнее фона своей строки
    found = []
    for top, bottom in _spans(ink[:, int(width * 0.2):].sum(axis=1) >= 2, gap=2):
        if not 0.014 * width < bottom - top < 0.06 * width:
            continue
        band = ink[top:bottom]
        runs = _spans(band.any(axis=0), gap=int(width * 0.028))
        if not runs or left + runs[-1][1] < width * 0.86:
            continue
        x0, x1 = runs[-1]
        glyphs = []
        for a, b in _spans(band[:, x0:x1].any(axis=0)):
            rows = np.flatnonzero(band[:, x0 + a:x0 + b].any(axis=1))
            if b - a >= 3:
                glyphs.append({"a": x0 + a, "b": x0 + b, "t": int(rows[0]), "d": int(rows[-1]) + 1})
        if len(glyphs) < 2:
            continue
        tall = [g["d"] - g["t"] for g in glyphs if g["d"] - g["t"] > 0.6 * (bottom - top)]
        if not tall:
            continue
        colored = rgb[top:bottom, left + x0:left + x1][band[:, x0:x1]].mean(axis=0)
        icon = False
        last = glyphs[-1]
        digit_h = float(np.median(tall))
        if last["b"] - last["a"] > 1.02 * digit_h:           # значок справа: часики (в обработке) или «!» (отклонено)
            icon = True
            glyphs.pop()
        found.append({"top": top, "bottom": bottom, "y": (top + bottom) / 2, "x": left + glyphs[0]["a"] if glyphs else 0,
                      "glyphs": glyphs, "icon": icon, "rgb": colored, "left": left})
    return found


def _split(item):
    """Делит знаки суммы на: плюс/минус, цифры, запятую, ₽."""
    glyphs = list(item["glyphs"])
    if len(glyphs) < 2:
        return None
    size = max(g["d"] - g["t"] for g in glyphs)
    base = float(np.median([g["d"] for g in glyphs if g["d"] - g["t"] > 0.8 * size]))
    sign = ""
    first = glyphs[0]
    if first["d"] - first["t"] < 0.35 * size and first["d"] < base - 0.15 * size:
        sign = "-"
    elif first["d"] - first["t"] < 0.86 * size and abs((first["b"] - first["a"]) / (first["d"] - first["t"]) - 1) < 0.35 and first["t"] > glyphs[1]["t"] + 1:
        sign = "+"
    if sign:
        glyphs.pop(0)
    gaps = [b["a"] - a["b"] for a, b in zip(glyphs, glyphs[1:])]
    ruble = False
    if len(glyphs) >= 2:
        inner = sorted(gaps[:-1])[:max(1, (len(gaps) + 1) // 2)] or [size * 0.12]
        ruble = gaps[-1] > max(2, 1.35 * float(np.median(inner))) and glyphs[-1]["d"] - glyphs[-1]["t"] > 0.75 * size
    if ruble:
        glyphs.pop()
    digits, comma = [], None
    for g in glyphs:
        tall = g["d"] - g["t"]
        if tall < 0.45 * size:
            if g["t"] > base - 0.35 * size:
                comma = sum(d["n"] for d in digits)          # сколько цифр стоит до запятой
            continue
        digits.append({**g, "n": 1})
    if not digits:
        return None
    for d in digits:                                         # слипшиеся цифры считаем по ширине
        d["n"] = max(1, round((d["b"] - d["a"]) / (0.62 * size)))
    if comma is not None:
        comma = sum(d["n"] for d in digits if d["b"] <= max(g["a"] for g in glyphs if g["d"] - g["t"] < 0.45 * size and g["t"] > base - 0.35 * size) + 1)
    return {"sign": sign, "ruble": ruble, "comma": comma, "count": sum(d["n"] for d in digits), "size": size, "digits": digits,
            "x0": item["left"] + digits[0]["a"], "x1": item["left"] + digits[-1]["b"]}


def _glyph(gray, item, glyph):
    """Картинка одной цифры в стандартном размере — для сравнения с другими цифрами этого же скрина."""
    left = item["left"]
    cut = gray[item["top"] + glyph["t"]:item["top"] + glyph["d"], left + glyph["a"]:left + glyph["b"]].astype(np.float32)
    cut = (cut - cut.min()) / max(float(cut.max() - cut.min()), 1.0)
    return np.asarray(Image.fromarray((cut * 255).astype(np.uint8)).resize((16, 24), Image.BILINEAR)).astype(np.float32)


def _cross_check(gray, items):
    """Сверяет цифры между собой: на одном скрине шрифт один, поэтому «5» из одной суммы похожа на «5» из другой.
    Разрешает споры между чтениями и ловит случаи, когда все три чтения ошиблись одинаково."""
    samples = {}
    for item in items:
        glyphs = item["part"]["digits"]
        item["cuts"] = [_glyph(gray, item, g) for g in glyphs] if all(g["n"] == 1 for g in glyphs) else []
        if item["sure"] and len(item["cuts"]) == len(item["digits"]):
            for digit, cut in zip(item["digits"], item["cuts"]):
                samples.setdefault(digit, []).append(cut)
    known = {digit: np.median(cuts, axis=0) for digit, cuts in samples.items()}
    for item in items:
        if not item["cuts"] or len(item["cuts"]) != len(item["digits"]):
            continue
        answers = [a for a in item["votes"] if len(a) == len(item["cuts"])]
        result, settled = "", bool(answers)
        for place, cut in enumerate(item["cuts"]):
            away = {digit: float(np.abs(cut - mean).mean()) for digit, mean in known.items()}
            options = {a[place] for a in answers} or {item["digits"][place]}
            if len(options) == 1:
                digit = options.pop()
                near = min(away, key=away.get) if away else digit
                if near != digit and away[near] < 0.6 * away.get(digit, 1e9 if away[near] < 14 else 0):
                    settled = False
            else:
                if not options <= set(away):
                    settled = False
                order = sorted(options, key=lambda d: away.get(d, 1e9))
                digit = order[0]
                if len(order) > 1 and away.get(order[0], 1e9) > 0.7 * away.get(order[1], 1e9):
                    settled = False
            result += digit
        item["digits"], item["sure"] = result, settled


def _read_digits(gray, items):
    """Читает цифры каждой суммы в трёх видах и сверяет ответы друг с другом и с числом знаков на картинке."""
    crops = [[], [], []]
    for item in items:
        part = item["part"]
        crop = gray[max(0, item["top"] - 4):item["bottom"] + 4, max(0, part["x0"] - 4):part["x1"] + 4]
        low, high = float(crop.min()), float(np.median(gray[item["top"]:item["bottom"], part["x0"] - 40:part["x1"] + 60]))
        clean = np.clip((crop - low) / max(high - low - 12, 1) * 255, 0, 255).astype(np.uint8)
        for variant, target in enumerate((34, 46, 62)):
            scale = target / part["size"]
            image = Image.fromarray(clean).resize((max(8, round(clean.shape[1] * scale)), max(8, round(clean.shape[0] * scale))), Image.LANCZOS)
            crops[variant].append(ImageOps.expand(image, border=24, fill=255))
    votes = [[] for _ in items]
    for variant in crops:
        pages = _tesseract(variant, "-l", "eng", "--psm", "7", "-c", "tessedit_char_whitelist=0123456789,. ").split("\f")
        for index in range(len(items)):
            votes[index].append(re.sub(r"\D", "", pages[index]) if index < len(pages) else "")
    for item, answers in zip(items, votes):
        count = item["part"]["count"]
        good = Counter(a for a in answers if len(a) == count)
        item["digits"], hits = good.most_common(1)[0] if good else (Counter(answers).most_common(1)[0][0], 0)
        item["votes"], item["sure"] = answers, hits == 3
    _cross_check(gray, items)
    for item in items:
        part = item["part"]
        after = part["count"] - part["comma"] if part["comma"] is not None else 0
        if after not in (0, 1, 2):
            item["sure"], after = False, 0
        item["amount"] = int(item["digits"]) / 10 ** after if item["digits"] else None


def _lines(words, width):
    """Собирает слова в строки по высоте."""
    lines = []
    for word in sorted(words, key=lambda w: w["y"]):
        if lines and abs(lines[-1]["y"] - word["y"]) < 0.012 * width:
            line = lines[-1]
            line["w"].append(word)
            line["y"] = sum(w["y"] for w in line["w"]) / len(line["w"])
        else:
            lines.append({"y": word["y"], "w": [word]})
    for line in lines:
        line["w"].sort(key=lambda w: w["x"])
        line["x"] = line["w"][0]["x"]
        line["t"] = " ".join(w["t"] for w in line["w"])
    return lines


def parse_day(text, shot_day):
    """«20 декабря», «21 ДЕКАБРЯ», «22 декабря, вт», «Сегодня», «Вчера», «05.12.2026» → дата; иначе None."""
    clean = norm(re.split(r"[-−–—+]\s?\d", text)[0])
    first = clean.split(" ")[0] if clean else ""
    for word, back in (("сегодня", 0), ("вчера", 1), ("позавчера", 2)):
        if len(clean) <= len(word) + 14 and difflib.SequenceMatcher(None, first, word).ratio() > 0.85:
            return shot_day - dt.timedelta(days=back)
    match = re.match(r"^\s*(\d{1,2})[./](\d{1,2})(?:[./](\d{2,4}))?\b", text)
    if match:
        day, month, year = int(match[1]), int(match[2]), match[3]
    else:
        match = re.match(r"^(\d{1,2}) ([а-я]{3,9})(?: (\d{4}))?(?: |$)", clean)
        if not match or len(clean) > 34:
            return None
        near = difflib.get_close_matches(match[2], MONTHS, 1, 0.7)
        if not near:
            return None
        day, month, year = int(match[1]), MONTHS.index(near[0]) + 1, match[3]
    try:
        if year:
            return dt.date(int(year) + (2000 if len(year) == 2 else 0), month, day)
        value = dt.date(shot_day.year, month, day)
        return value if value <= shot_day + dt.timedelta(days=1) else dt.date(shot_day.year - 1, month, day)
    except ValueError:
        return None


def _day_total(text):
    match = re.search(r"[-−–—]\s?(\d[\d ]*(?:[.,]\d{1,2})?)", text)
    return float(match[1].replace(" ", "").replace(",", ".")) if match else None


def _clean_name(words):
    text = words if isinstance(words, str) else " ".join(w["t"] for w in words)
    text = re.sub(r"^[^\wА-Яа-я]+|[\s|_~`'\"«»‘’“”=*^°<>]+$", "", text)
    text = re.sub(r"^_+\s*|(?<=[а-яё]) 3\.$", lambda m: " З." if "3" in m[0] else "", text)      # «Сергей 3.» → «Сергей З.»
    return re.sub(r"\s+", " ", text).strip()


def _names(plain, items, column):
    """Перечитывает названия крупно по одному: так меньше ошибок, чем при чтении страницы целиком."""
    size = 0.027 * plain.width
    crops = [plain.crop((int(column), int(i["y"] - size), max(int(column) + 40, int(i["x"] - 12)), int(i["y"] + size))) for i in items]
    pages = _tesseract(crops, "-l", "rus+eng", "--psm", "7").split("\f")
    return [_clean_name(page.strip().replace("\n", " ")) for page in pages[:len(items)]]


def read_shot(blob, shot_day):
    """Возвращает (строки, итоги дней). Строка: d, name, sub, note, amount, sign, status, sure."""
    image = _load(blob)
    rgb = np.asarray(image).astype(np.int16)
    plain = image.convert("L")
    if np.median(np.asarray(plain)) < 110:                   # тёмная тема → переворачиваем
        plain = ImageOps.invert(plain)
    gray = np.asarray(plain).astype(np.int16)
    height, width = gray.shape
    words = _words(plain)
    lines = _lines(words, width)
    tall = height > 1.7 * width                              # полный экран телефона: сверху часы, снизу меню

    items = []
    for item in _amounts(rgb, gray):
        if tall and item["y"] < 0.045 * width * 1.6:
            continue
        item["part"] = _split(item)
        if item["part"] and (item["part"]["sign"] or item["part"]["ruble"]):
            items.append(item)
    if items:                                                # кешбек под суммой — мельче или вплотную ниже
        usual = float(np.median(sorted((i["part"]["size"] for i in items), reverse=True)[:max(1, len(items) // 2)]))
        kept = []
        for item in items:
            if item["part"]["size"] < 0.86 * usual or (kept and item["y"] - kept[-1]["y"] < 0.075 * width):
                continue
            kept.append(item)
        items = kept
    if items:
        _read_digits(gray, items)

    days, totals = [], {}
    for line in lines:
        if line["x"] < 0.12 * width:
            day = parse_day(line["t"], shot_day)
            if day and not any(abs(line["y"] - i["y"]) < 0.02 * width for i in items):
                days.append((line["y"], day))
                total = _day_total(line["t"])
                if total:
                    totals[str(day)] = total

    column = 0.165 * width                                   # левее — иконка магазина
    if items and sum(any(abs(w["y"] - i["y"]) < 0.02 * width and column <= w["x"] < i["x"] for w in words) for i in items) < len(items) / 2:
        column = 0
    rows = []
    names = _names(plain, items, column) if items and column else [""] * len(items)
    for index, item in enumerate(items):
        def text_at(low, high, limit):
            return _clean_name([w for line in lines if low <= line["y"] - item["y"] < high for w in line["w"]
                                if w["x"] >= column and w["r"] <= limit + 8])
        name = text_at(-0.022 * width, 0.022 * width, item["x"])
        if name and len(re.findall(r"\w", names[index])) >= 2:
            name = names[index]
        sub = text_at(0.028 * width, 0.078 * width, 0.8 * width)
        if item["y"] + 0.055 * width > (0.93 * height if tall else height) or not re.search(r"[A-Za-zА-Яа-яЁё]{3}", sub) or MENU & set(norm(sub).split()):
            sub = ""
        if not name and not item["part"]["sign"]:
            continue                                         # баланс, «Расходы за месяц» и т. п.
        end = items[index + 1]["y"] - 0.03 * width if index + 1 < len(items) else item["y"] + 0.2 * width
        end = min([end] + [y - 0.02 * width for y, _ in days if y > item["y"]])
        note = []
        for line in lines:
            if item["y"] + 0.085 * width < line["y"] < end and line["y"] < (0.93 * height if tall else height):
                text = _clean_name([w for w in line["w"] if w["x"] >= column])
                if len(re.findall(r"[A-Za-zА-Яа-яЁё]", text)) >= 3 and not MENU & set(norm(text).split()):
                    note.append(text)
        red, green, blue = item["rgb"]
        failed = red - max(green, blue) > 60
        income = item["part"]["sign"] == "+" or (not item["part"]["sign"] and green - red > 40)
        above = [day for y, day in days if y < item["y"]]
        box = (0, max(0, int(item["y"] - 0.045 * width)), width, min(height, int(item["y"] + 0.085 * width)))
        picture = io.BytesIO()
        cut = image.crop(box)
        cut.resize((828, max(1, round(cut.height * 828 / cut.width)))).save(picture, "JPEG", quality=80)
        rows.append({"d": str(above[-1]) if above else None, "name": name, "sub": sub, "note": " ".join(note), "amount": item["amount"],
                     "sign": "+" if income else "-", "sure": item["sure"], "status": "failed" if failed else "pending" if item["icon"] else "", "pic": picture.getvalue()})
    return rows, totals


# ========================= Куда отнести строку =========================

INCOME = "Доп. доход"
# слово в названии магазина → статьи по порядку предпочтения; пустой список = всегда спрашивать
BY_NAME = [
    (("busfor", "ржд", "rzd", "авиа", "аэрофлот", "aeroflot", "wildberries", "ozon", "озон", "авито", "маркет"), []),
    (("такси", "taxi", "uber", "яндекс go"), ["Такси", "Транспорт"]),
    (("общественный транспорт", "транспортная карта", "метроэлектро", "яндекс транспорт", "метро", "автобус"), ["Проезд на работу", "Проезд", "Транспорт"]),
    (("аптек", "планета здоровья", "клиник", "стоматолог", "медицин"), ["Здоровье", "Лекарства"]),
    (("кофе", "coffee", "cofe"), ["Кофе", "Кафе"]),
    (("жку", "жкх", "квартплат"), ["Кварплата", "Квартплата", "ЖКХ"]),
    (("мтс", "билайн", "мегафон", "теле2", "tele2", "ростелеком", "йота"), ["Связь"]),
    (("fix price", "леруа", "лемана", "hoff"), ["Дом", "Продукты"]),
    (("красное белое", "бристоль", "винлаб"), ["Алкоголь", "Продукты"]),
]
BY_BANK = {
    "супермаркеты": ["Продукты"], "продукты": ["Продукты"], "фастфуд": ["Кафе"], "рестораны и кафе": ["Кафе"], "кафе и рестораны": ["Кафе"],
    "аптеки": ["Здоровье"], "здоровье": ["Здоровье"], "медицина": ["Здоровье"], "общественный транспорт": ["Проезд на работу", "Транспорт"], "транспорт": ["Транспорт"],
    "такси": ["Такси", "Транспорт"], "коммунальные услуги": ["Кварплата", "Квартплата", "ЖКХ"], "жкх": ["Кварплата", "Квартплата", "ЖКХ"], "связь": ["Связь"],
    "мобильная связь": ["Связь"], "интернет и тв": ["Связь"], "одежда и обувь": ["Одежда"], "красота": ["Гигиена"], "дом и ремонт": ["Дом"], "развлечения": ["Развлечения"],
    "кино": ["Развлечения"], "образование": ["Образование"], "азс": ["Транспорт"], "топливо": ["Транспорт"], "электроника": ["Гаджеты и техника"], "цветы": ["Подарки"],
}
PERSON = re.compile(r"^([А-ЯЁ][а-яё]+)(?: [А-ЯЁ][а-яё]+)? ([А-ЯЁ])[а-яё]*\.?$")


def person_key(text):
    """«Иван П.» и «Иван Сергеевич П» → «иван п»; не человек → ''."""
    match = PERSON.match(str(text).strip())
    return f"{match[1]} {match[2]}".lower().replace("ё", "е") if match and re.search(r" [А-ЯЁ]\.?$", str(text).strip()) else ""


def shop_key(name):
    return norm(name)


def is_transfer(row):
    text = norm(row["sub"]) + " " + norm(row["name"])
    return "перевод" in text or "по номеру телефона" in text or bool(person_key(row["name"]))


def person_of(row):
    return person_key(row["name"]) or person_key(row["sub"])


def guess_owner(rows):
    """Кто чаще всех присылает деньги — скорее всего, ты сам переводишь себе с другого счёта."""
    count = Counter(person_of(r) for r in rows if r["sign"] == "+" and person_of(r))
    best = count.most_common(1)
    if not best or best[0][1] < 2:
        return ""
    return min((n for r in rows for n in (r["name"], r["sub"]) if person_key(n) == best[0][0]), key=len)


def suggest(row, cats, rules, history):
    """Статья для строки или None. Порядок: твои прошлые исправления → история → название магазина → рубрика банка."""
    key = shop_key(row["name"])
    if is_transfer(row):
        return None                                          # переводы людям всегда решает человек
    if rules.get(key) in cats:
        return rules[key]
    if len(key) >= 4 and key in history and history[key] in cats:
        return history[key]
    first = lambda names: next((n for n in names if n in cats), None)
    plain = str(row["name"]).lower().replace("ё", "е")
    for keys, names in BY_NAME:
        if any(k in plain or norm(k) in key for k in keys):
            return first(names)
    near = difflib.get_close_matches(norm(row["sub"]), BY_BANK, 1, 0.72)
    return first(BY_BANK[near[0]]) if near else None


def history_map(entries):
    """Комментарий → самая частая статья по уже внесённым тратам."""
    votes = {}
    for entry in entries:
        if entry.get("t", "e") == "e" and entry.get("n"):
            votes.setdefault(shop_key(entry["n"]), Counter())[entry.get("c")] += 1
    return {key: counter.most_common(1)[0][0] for key, counter in votes.items() if key}


def _mark_overlaps(shots):
    """Соседние скрины часто перекрываются при прокрутке: конец одного = начало другого."""
    same = lambda a, b: norm(a["name"]) == norm(b["name"]) and a["amount"] == b["amount"] and a["sign"] == b["sign"] and (a["d"] == b["d"] or None in (a["d"], b["d"]))
    for i, first in enumerate(shots):
        for j, second in enumerate(shots):
            if i == j or not first or not second:
                continue
            for size in range(min(len(first), len(second)), 0, -1):
                if all(same(a, b) for a, b in zip(first[-size:], second[:size])):
                    if size == len(first) == len(second) and j < i:
                        break                                # одинаковые скрины: повтор помечаем один раз
                    for original, copy in zip(first[-size:], second[:size]):
                        if not original.get("repeat"):
                            copy["repeat"] = "sure" if size > 1 or size == len(first) == len(second) else "maybe"
                    break


def _regular_clash(row, entries, regular):
    """Платёж со скрина может задвоиться с регулярным, который приложение списывает само."""
    month = str(row["d"])[:7]
    for item in regular:
        if not isinstance(item, dict) or item.get("c") != row["c"] or not row["d"]:
            continue
        auto = next((e for e in entries if e.get("c") == row["c"] and str(e.get("d"))[:7] == month and str(e.get("n", "")).startswith("авто")), None)
        if auto:
            return f"в этом месяце уже есть авто-платёж «{row['c']}» {float(auto['a']):g} ₽ — выбери «Не добавлять», если это он"
        if str(item.get("last") or "") < month:
            return f"регулярный платёж «{row['c']}» ещё спишется сам {item.get('day')}-го числа — не задвой его"
    return ""


def sort_rows(shots, cats, rules, entries, owner, regular=()):
    """Раскладывает строки: ask — решает человек, ready — можно добавлять, skip — не добавлять. Возвращает общий список."""
    shots = [[dict(row) for row in shot] for shot in shots]
    _mark_overlaps(shots)
    rows = [row for shot in shots for row in shot]
    history, own = history_map(entries), person_key(owner) or norm(owner)
    to_self = Counter((r["d"], r["amount"]) for r in rows if r["sign"] == "+" and own and person_of(r) == own and not r.get("repeat"))
    left = {}
    for entry in entries:
        left.setdefault(str(entry.get("d")), []).append(entry)
    left = {day: list(items) for day, items in left.items()}
    known = {shop_key(r["name"]): suggest(r, cats, rules, history) for r in rows if r["sign"] == "-" and norm(r["sub"])}
    for number, row in enumerate(rows):
        row["i"] = number
        row["c"] = suggest(row, cats, rules, history) if row["sign"] == "-" else None
        if row["c"] is None and row["sign"] == "-" and not is_transfer(row) and not norm(row["sub"]):
            row["c"] = known.get(shop_key(row["name"]))      # рубрика не видна, но этот же магазин понятен на другой строке
        row["hint"] = row["c"]
        why, place = [], "ready"
        if row["status"] == "failed":
            place, why = "skip", ["операция отклонена банком"]
        elif row.get("repeat") == "sure":
            place, why = "skip", ["повтор с соседнего скрина"]
        elif own and person_of(row) == own:
            place, why = "skip", ["перевод между своими счетами"]
        elif row["sign"] == "-" and is_transfer(row) and not person_of(row) and to_self[(row["d"], row["amount"])] > 0:
            place, why = "skip", ["перевод между своими счетами (есть приход на ту же сумму)"]
        else:
            kind = "e" if row["sign"] == "-" else "in"
            twin = None
            if row["amount"] is not None:
                pool = [e for e in left.get(str(row["d"]), []) if e.get("t", "e") == kind]
                twin = next((e for e in pool if abs(float(e["a"]) - row["amount"]) < 0.005), None) \
                    or next((e for e in pool if row["c"] and e.get("c") == row["c"] and abs(float(e["a"]) - row["amount"]) < 1), None)
            if twin is not None:
                left[str(row["d"])].remove(twin)             # одна запись закрывает одну строку: две поездки по 46 ₽ не потеряются
                place, why = "skip", [f"похоже, уже внесено: {twin.get('c')} {float(twin['a']):g} ₽"]
            else:
                if row["d"] is None:
                    why.append("нет даты на скрине")
                if row["amount"] is None or not row["sure"]:
                    why.append("проверь сумму")
                if row["sign"] == "+":
                    why.append("приход: доход или возврат?")
                elif row["c"] is None:
                    why.append("не понял, какая статья")
                clash = _regular_clash(row, entries, regular) if row["sign"] == "-" and row["c"] else ""
                if clash:
                    why.append(clash)
                if row.get("repeat") == "maybe":
                    why.append("возможно, повтор с соседнего скрина")
                place = "ask" if why else "ready"
        if row["status"] == "pending" and place == "ready":
            why.append("ещё в обработке, сумма может измениться")
        row["place"], row["why"] = place, "; ".join(why)
        row["n"] = " · ".join(x for x in (row["name"], row["note"]) if x)
    return rows


def compare_totals(shots, totals):
    """Сверка с итогом дня, если банк его показывает: [(день, итог банка, сумма строк)]."""
    out = []
    for shot, total in zip(shots, totals):
        for day, value in total.items():
            out.append((day, value, round(sum(r["amount"] or 0 for r in shot if r["d"] == day and r["sign"] == "-" and r["status"] != "failed"), 2)))
    return out
