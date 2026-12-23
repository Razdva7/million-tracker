"""Разбор надиктованной фразы: «вчера продукты тысяча двести, такси 300» → записи с датой, суммой и статьёй.

Здесь же распознавание записи голоса моделью Whisper (без PyTorch). Интерфейса нет.
Звук никуда не отправляется и не сохраняется; из сети один раз загружается только сама модель.
"""
VERSION = "13.3"      # должна совпадать с APP_VERSION в app.py
import datetime as dt
import io
import re
import wave

INCOME, CASHBACK = "Доп. доход", "Кешбек"
MONTHS = ["январ", "феврал", "март", "апрел", "ма", "июн", "июл", "август", "сентябр", "октябр", "ноябр", "декабр"]
WEEK = ["понедельник", "вторник", "сред", "четверг", "пятниц", "суббот", "воскресень"]
UNITS = {"ноль": 0, "один": 1, "одна": 1, "одну": 1, "два": 2, "две": 2, "три": 3, "четыре": 4, "пять": 5, "шесть": 6, "семь": 7, "восемь": 8, "девять": 9,
         "десять": 10, "одиннадцать": 11, "двенадцать": 12, "тринадцать": 13, "четырнадцать": 14, "пятнадцать": 15, "шестнадцать": 16, "семнадцать": 17,
         "восемнадцать": 18, "девятнадцать": 19, "двадцать": 20, "тридцать": 30, "сорок": 40, "пятьдесят": 50, "шестьдесят": 60, "семьдесят": 70,
         "восемьдесят": 80, "девяносто": 90, "сто": 100, "двести": 200, "триста": 300, "четыреста": 400, "пятьсот": 500, "шестьсот": 600, "семьсот": 700,
         "восемьсот": 800, "девятьсот": 900, "сотка": 100, "сотку": 100, "сотня": 100, "сотню": 100, "полтинник": 50, "пятихатка": 500, "пятихатку": 500}
THOUSAND = {"тысяча", "тысячи", "тысяч", "тысячу", "тыс", "тыщ", "тыща", "тыщу", "тыщи", "косарь", "косаря", "косарей", "штука", "штуку", "штук"}
ORDINAL = {"первого": 1, "второго": 2, "третьего": 3, "четвертого": 4, "пятого": 5, "шестого": 6, "седьмого": 7, "восьмого": 8, "девятого": 9, "десятого": 10,
           "одиннадцатого": 11, "двенадцатого": 12, "тринадцатого": 13, "четырнадцатого": 14, "пятнадцатого": 15, "шестнадцатого": 16, "семнадцатого": 17,
           "восемнадцатого": 18, "девятнадцатого": 19, "двадцатого": 20, "тридцатого": 30}
RUBLE = {"рубль", "рубля", "рублей", "рубли", "руб", "р", "₽"}
BREAK = {"и", "а", "потом", "затем", "еще", "также", "плюс", "далее", "тоже", "следующее"}
NOISE = {"на", "за", "в", "во", "с", "со", "по", "у", "к", "от", "из", "я", "мы", "мне", "меня", "это", "была", "было", "были", "купил", "купила", "купили", "потратил",
         "потратила", "потратили", "заплатил", "заплатила", "оплатил", "оплатила", "отдал", "отдала", "вышло", "стоило", "стоил", "стоила", "ушло", "примерно", "около", "где-то",
         "статья", "статью", "категория", "сумма", "трата", "траты", "трату", "расход", "расходы", "затрата", "затраты", "запиши", "добавь", "внеси", "утром", "днем", "вечером",
         "ночью", "прошлый", "прошлую", "прошлое", "прошлой", "этот", "эту", "ну", "вот", "так", "покупка", "покупки", "получил", "получила", "пришел", "пришла", "пришло", "пришли", "числа"}
# начало слова → статьи по порядку предпочтения
WORDS = [
    (("продукт", "магнит", "пятерочк", "перекрест", "лент", "ашан", "вкусвил", "спар", "spar", "дикси", "хлеб", "молок", "мяс", "овощ", "фрукт", "магазин", "супермаркет", "еда", "еду"), ["Продукты"]),
    (("обед", "столов", "ланч", "бизнес-ланч"), ["Обед на работе", "Кафе"]), (("кофе", "капучин", "латте"), ["Кофе", "Кафе"]),
    (("кафе", "ресторан", "кальян", "бар", "пицц", "суши", "ролл", "шаурм", "бургер", "ужин", "завтрак"), ["Кафе"]), (("пив", "вино", "вина", "алкогол"), ["Алкоголь", "Кафе"]),
    (("такси", "убер"), ["Такси", "Транспорт"]), (("проезд", "автобус", "метро", "трамва", "маршрутк", "троллейбус", "электричк"), ["Проезд на работу", "Транспорт"]),
    (("бензин", "заправ", "парков", "каршеринг"), ["Транспорт"]), (("аптек", "лекарств", "врач", "таблет", "стоматолог", "анализ", "витамин"), ["Здоровье"]),
    (("шампун", "космет", "мыл", "зубн"), ["Гигиена"]), (("стрижк", "парикмах", "барбер"), ["Стрижка"]), (("телефон", "интернет", "связ", "симк", "мтс", "билайн", "мегафон"), ["Связь"]),
    (("подар", "цвет", "букет"), ["Подарки"]), (("жен", "любим"), ["Важное для любимой"]), (("кино", "театр", "концерт", "боулинг"), ["Развлечения", "Досуг"]), (("подписк",), ["Подписка"]),
    (("одежд", "обув", "джинс", "куртк", "кроссовк", "футболк"), ["Одежда"]), (("коммунал", "квартплат", "жкх", "жку", "электричеств", "отоплен"), ["Кварплата", "Квартплата", "ЖКХ"]),
    (("ипотек",), ["Ипотека"]), (("страхов",), ["Страховка"]), (("учеб", "вуз", "магистратур", "универ"), ["Учеба в вузе", "Образование"]), (("книг", "курс"), ["Образование"]),
    (("ремонт", "мебел", "посуд", "хозтовар"), ["Дом"]), (("отпуск", "отел", "самолет"), ["Отпуск"]), (("наушник", "ноутбук", "техник", "гаджет"), ["Гаджеты и техника"]),
]
IN_WORDS = ("зарплат", "преми", "аванс", "доход", "получил", "пришл", "пришел", "вернул", "возврат", "подработ", "продал")


def fix_heard(text):
    """Исправляет типовые ошибки распознавания речи: «позов вчера», «хешбек», «кольянный»."""
    text = re.sub(r"\b[Пп]оз\w{0,2}[ -]вчера\b", "позавчера", text)
    text = re.sub(r"\b[а-яё]{1,4}шб[еэ]к\w*", "кешбек", text, flags=re.I)
    return re.sub(r"\bк[ао]ль?[яа]н+(\w*)", r"кальян\1", text, flags=re.I)


def _tokens(text):
    text = text.lower().replace("ё", "е").replace("\u00a0", " ").replace("с половиной", "споловиной").replace("пол тысячи", "полтысячи")
    text = re.sub(r"(\d)\s*[-–]?\s*(го|е|ое|ого)\b", r"\1 -го", text)
    pattern = r"\d{1,2}\.\d{1,2}(?:\.\d{2,4})?(?![\d])(?=\D|$)|\d{1,3}(?: \d{3})+(?:[.,]\d{1,2})?(?!\d)|\d+(?:[.,]\d{1,2})?(?!\d)|-го|₽|[a-zа-я]+(?:-[a-zа-я]+)*|[,;.!?\n]"
    return re.findall(pattern, text)


def _back(today, day, month=None, year=None):
    """Ближайшая прошедшая дата с таким числом и месяцем."""
    for step in range(0, 13):
        y, m = today.year, today.month - (step if month is None else 0)
        if month is not None:
            y, m = (year or today.year) - (step if not year else 0), month
        while m < 1:
            y, m = y - 1, m + 12
        try:
            value = dt.date(y, m, day)
        except ValueError:
            continue
        if value <= today:
            return value
    return None


def _month(word):
    if word in ("мая", "май", "мае"):
        return 5
    return next((i + 1 for i, start in enumerate(MONTHS) if i != 4 and word.startswith(start)), None)


def _number(tokens, i):
    """Число словами или цифрами с позиции i: (значение, следующая позиция) или None. «2 тысячи 300», «тысяча двести», «полторы тысячи»."""
    total, part, last, start, seen = 0.0, 0.0, 10 ** 9, i, False
    while i < len(tokens):
        word = tokens[i]
        if re.fullmatch(r"\d[\d ]*(?:[.,]\d+)?", word):
            value = float(word.replace(" ", "").replace(",", "."))
            if (seen and not (total and not part and value < 1000)) or part:
                break
            part, last, seen = value, 0, True
        elif word in UNITS:
            value = UNITS[word]
            size = 100 if value >= 100 else 10 if value >= 20 else 1
            if size >= last or (last == 0 and seen):
                break
            part, last, seen = part + value, size if value < 10 or value >= 20 else 1, True
        elif word in ("полтора", "полторы"):
            if seen:
                break
            part, seen, last = 1.5, True, 0
        elif word == "полтысячи" and not seen:
            total, seen, last = total + 500, True, 0
        elif word == "споловиной" and part:
            part += 0.5
        elif word in THOUSAND and not total:
            total, part, last, seen = (part or 1) * 1000, 0.0, 10 ** 9, True
        else:
            break
        i += 1
    return (total + part, i) if seen and i > start else None


def _parse_date(tokens, i, today):
    """Дата с позиции i: (дата, следующая позиция) или None."""
    word, rest = tokens[i], tokens[i + 1:i + 5]
    for name, back in (("сегодня", 0), ("вчера", 1), ("позавчера", 2)):
        if word == name:
            return today - dt.timedelta(days=back), i + 1
    if word.startswith("недел") and rest[:1] == ["назад"]:
        return today - dt.timedelta(days=7), i + 2
    match = re.fullmatch(r"(\d{1,2})\.(\d{1,2})(?:\.(\d{2,4}))?", word)
    if match and 1 <= int(match[2]) <= 12 and int(match[1]) <= 31 and (match[3] or len(match[2]) == 2) and not (rest and (rest[0] in RUBLE or rest[0] in THOUSAND)):
        year = int(match[3]) + (2000 if len(match[3]) == 2 else 0) if match[3] else None
        value = _back(today, int(match[1]), int(match[2]), year)
        return (value, i + 1) if value else None
    for number, start in enumerate(WEEK):
        if word.startswith(start) and len(word) <= len(start) + 3:
            return today - dt.timedelta(days=(today.weekday() - number) % 7 or 7), i + 1
    day, j = None, i
    if re.fullmatch(r"\d{1,2}", word):
        day, j = int(word), i + 1
    elif word in ("двадцать", "тридцать") and rest and rest[0] in ORDINAL:
        day, j = UNITS[word] + ORDINAL[rest[0]], i + 2
    elif word in ORDINAL:
        day, j = ORDINAL[word], i + 1
    elif word in UNITS and UNITS[word] <= 31:
        day, j = UNITS[word], i + 1
    if day is None:
        return None
    if tokens[j:j + 1] and tokens[j].startswith(("день", "дня", "дней")) and tokens[j + 1:j + 2] == ["назад"]:
        return today - dt.timedelta(days=day), j + 2
    if tokens[j:j + 1] == ["-го"]:
        j += 1
    month = _month(tokens[j]) if j < len(tokens) else None
    if month:
        value, j = _back(today, day, month), j + 1
        if j < len(tokens) and re.fullmatch(r"20\d\d", tokens[j]):
            value, j = _back(today, day, month, int(tokens[j])), j + 1
            if tokens[j:j + 1] and tokens[j].startswith("год"):
                j += 1
        return (value, j) if value else None
    if tokens[j:j + 1] == ["числа"] or tokens[j - 1] == "-го" or word in ORDINAL:
        value = _back(today, day)
        return (value, j + (tokens[j:j + 1] == ["числа"])) if value else None
    return None


def find_category(words, cats):
    """Статья по словам: сначала название статьи, потом словарь. Возвращает название или None."""
    stem = lambda word: word[:max(4, len(word) - 2)] if len(word) > 4 else word
    alike = lambda a, b: a == b or (min(len(a), len(b)) >= 4 and (a.startswith(stem(b)) or b.startswith(stem(a))))
    best = (0, 0, None)
    for category in cats:
        names = [w for w in re.findall(r"[a-zа-я]+", category.lower().replace("ё", "е")) if w not in NOISE]
        if not names:
            continue
        score = (2 if any(alike(w, names[0]) for w in words) else 0) + sum(any(alike(w, name) for w in words) for name in names[1:])
        if score >= 2:
            best = max(best, (score, -len(names), category))
    if best[2]:
        return best[2]
    for starts, names in WORDS:
        if any(word.startswith(starts) for word in words):
            return next((name for name in names if name in cats), None)
    return None


def parse(text, cats, today):
    """Фраза → список записей {d, name, amount, kind (e/in/cb), c (статья или None), n (комментарий)}."""
    tokens, items, i = _tokens(text), [], 0
    while i < len(tokens):
        word = tokens[i]
        found = _parse_date(tokens, i, today)
        if found:
            items.append(("d", found[0]))
            i = found[1]
            continue
        found = _number(tokens, i)
        if found:
            value, i = found
            ruble = i < len(tokens) and tokens[i] in RUBLE
            i += ruble
            if ruble:
                cents = _number(tokens, i)
                if cents and tokens[cents[1]:cents[1] + 1] and tokens[cents[1]].startswith("копе"):
                    value, i = value + cents[0] / 100, cents[1] + 1
            items.append(("n", round(value, 2), ruble))
            continue
        items.append(("s",) if word in ",;.!?\n" or word in BREAK else ("w", word))
        i += 1

    parts, part = [], []
    for item in items + [("s",)]:
        if item[0] == "s":
            if part:
                parts.append(part)
            part = []
        else:
            part.append(item)

    dates = [k for k, item in enumerate(items) if item[0] == "d"]
    numbers = [k for k, item in enumerate(items) if item[0] == "n"]
    day = items[dates[0]][1] if len(dates) == 1 and numbers and dates[0] > numbers[-1] else today      # «…, всё это вчера»
    entries, loose = [], []
    for part in parts:
        sums = [k for k, item in enumerate(part) if item[0] == "n"]
        small = [k for k in sums if part[k][1] <= 10 and not part[k][2]]
        if small and len(small) < len(sums):                 # «два кофе по 80»: маленькое число — это количество
            for k in small:
                follow = next((m for m in sums if m > k and m not in small), None)
                if follow and ("w", "по") in part[k:follow]:
                    part[follow] = ("n", round(part[follow][1] * part[k][1], 2), part[follow][2])
            part = [item for k, item in enumerate(part) if k not in small]
            sums = [k for k, item in enumerate(part) if item[0] == "n"]
        words = [item[1] for item in part if item[0] == "w"]
        if not sums:
            for item in part:
                if item[0] == "d":
                    day = item[1]
            useful = [w for w in words if w not in NOISE]
            if useful and entries and not entries[-1]["words"] and not loose:
                entries[-1]["words"] = useful                # «300, такси»
            else:
                loose += words
            continue
        lead = next(item[0] for item in part if item[0] != "d") == "n" and not loose
        fresh, bag = [], loose
        loose = []
        for k, item in enumerate(part):
            if item[0] == "d":
                if any(m > k for m in sums):
                    day = item[1]
                    for entry in fresh:
                        entry["closed"] = True
                else:
                    for entry in fresh:                      # «такси 300 вчера» — только про эту часть
                        entry["d"] = item[1] if not entry.get("closed") else entry["d"]
            elif item[0] == "n":
                fresh.append({"d": day, "amount": item[1], "words": [] if lead else bag})
                bag = []
            elif lead:
                fresh[-1]["words"].append(item[1])
            else:
                bag.append(item[1])
        if not lead and bag:
            fresh[-1]["words"] = fresh[-1]["words"] + bag
        entries += fresh

    out = []
    for entry in entries:
        words = entry["words"]
        if entry["amount"] <= 0:
            continue
        kind = "cb" if any(re.match(r"к[еэ]ш+[бп][еэ]к|cashback", w) for w in words) else "in" if any(w.startswith(IN_WORDS) for w in words) else "e"
        name = " ".join(words)
        name = re.sub(r"\s+", " ", " ".join(w for k, w in enumerate(words) if w not in NOISE or (0 < k < len(words) - 1 and w in ("на", "для", "с", "из", "в") and any(x not in NOISE for x in words[:k]) and words[k + 1] not in NOISE)))
        category = CASHBACK if kind == "cb" else INCOME if kind == "in" else find_category(words, cats)
        plain = lambda value: re.sub(r"[^a-zа-я0-9]+", "", str(value).lower().replace("ё", "е"))
        same = category and (plain(name) == plain(category) or (len(name.split()) == 1 and plain(category).startswith(plain(name)[:4])))
        # «тысяча двести двадцать четыре» модель иногда пишет как 1200.24: похоже на копейки, поэтому просим проверить
        whole, cents = int(entry["amount"]), round(entry["amount"] * 100) % 100
        sure = not (cents and whole >= 100 and whole % 100 == 0 and "коп" not in text.lower())
        out.append({"sure": sure, "d": str(entry["d"]), "name": name[:1].upper() + name[1:], "amount": entry["amount"], "kind": kind, "c": category, "n": "" if same else name[:1].upper() + name[1:]})
    return out


def to_rows(entries):
    """Записи → строки для общего экрана проверки (того же, что у скринов)."""
    return [{"d": e["d"], "rel": None, "name": e["name"], "sub": "", "note": "", "amount": e["amount"], "sign": "-" if e["kind"] == "e" else "+",
             "sure": e.get("sure", True), "status": "", "pic": None, "src": "voice", "hint": e["c"], "text": e["n"]} for e in entries]


# ========================= Распознавание записи =========================

def load_model(name):
    """Модель Whisper в сжатом виде (int8): «base» занимает около 0,3 ГБ памяти, «small» — около 0,8."""
    from faster_whisper import WhisperModel
    return WhisperModel(name, device="cpu", compute_type="int8", cpu_threads=2)


def read_wav(blob):
    """WAV → моно 16 кГц. Читаем сами: встроенный читатель Whisper несовместим со свежей версией библиотеки PyAV."""
    import numpy as np
    with wave.open(io.BytesIO(blob)) as sound:
        rate, width, channels = sound.getframerate(), sound.getsampwidth(), sound.getnchannels()
        frames = sound.readframes(min(sound.getnframes(), rate * 90))      # длиннее полутора минут — отрезаем
    if width not in (2, 4):
        raise ValueError(f"Неподдерживаемый звук: {width * 8} бит")
    data = np.frombuffer(frames, "<i2" if width == 2 else "<i4").astype("float32") / float(2 ** (8 * width - 1))
    if channels > 1:
        data = data[: len(data) // channels * channels].reshape(-1, channels).mean(axis=1)
    if rate != 16000 and len(data):
        data = np.interp(np.arange(0, len(data), rate / 16000), np.arange(len(data)), data)
    peak = float(abs(data).max()) if len(data) else 0.0
    if 0.01 < peak < 0.5:                                    # тихую запись делаем громче
        data = data * (0.8 / peak)
    return data.astype("float32")


def listen(model, blob, words=(), beam=5):
    """Запись → текст. words — статьи и магазины: с такой подсказкой модель реже ошибается в названиях."""
    data = read_wav(blob)
    if len(data) < 16000 * 0.3:
        return ""
    hint = "Расходы: " + ", ".join(str(word).lower() for word in list(words)[:45]) + ". Вчера такси 280 рублей, магнит 640, 17 декабря аптека 1430, кешбек 75."
    parts, _ = model.transcribe(data, language="ru", beam_size=beam, best_of=1, temperature=0.0, vad_filter=True, initial_prompt=hint,
                                condition_on_previous_text=False, without_timestamps=True)
    return fix_heard(" ".join(part.text.strip() for part in parts).strip())
