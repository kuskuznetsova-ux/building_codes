"""Утренний пример из портала: норма России и ближайшие требования ОАЭ (Дубай) и Грузии.

Запуск: python -m norm_monitor.daily [--dry-run] [--index N]
Примеры лежат в examples.json (собираются build_examples.py из страниц портала).
Номер примера считается по дате, поэтому состояние хранить не нужно.
"""
import argparse
import html
import json
from datetime import date
from pathlib import Path

import os
import urllib.request

EXAMPLES = Path(__file__).resolve().parent / "examples.json"
ENGLISH = Path(__file__).resolve().parent / "en.json"
ROWS = Path(__file__).resolve().parent / "rows.json"
SUMMARIES = Path(__file__).resolve().parent / "summaries.json"
START = date(2026, 11, 29)  # в этот день уходит первый пример
LIMIT = 4000


def cut(s, n):
    """Обрезка по границе предложения или слова."""
    s = " ".join(s.split())
    if len(s) <= n:
        return s
    head = s[:n]
    p = max(head.rfind(". "), head.rfind("; "))
    return (head[:p + 1] if p > n * 0.5 else head.rsplit(" ", 1)[0]) + " …"


def rank(x):
    """Порядок рассылки: 0 — пожарная безопасность, 1 — высотные жилые здания,
    2 — парковки, 3 — офисы (общественные здания); остальное пока не рассылается."""
    i = x["id"]
    if i.startswith("pozharnaya/vysotnye") or i.startswith("vysotnye-zhilye"):
        return 1
    if i.startswith("pozharnaya/"):
        return 0
    if i.startswith("parkovki/"):
        return 2
    if i.startswith(("obshchestvennye/", "vysotnye-obshchestvennye")):
        return 3
    return 9


def pick(items, today=None, index=None):
    good = lambda p: bool(p) and not p.get("weak")
    # внутри группы сначала самые содержательные темы: где есть подходящие цитаты и ОАЭ, и Грузии
    ordered = sorted((x for x in items if rank(x) < 9),
                     key=lambda x: (rank(x), 2 - good(x["ae"]) - good(x["ge"]), x["id"]))
    i = index if index is not None else max(0, ((today or date.today()) - START).days)
    return ordered[i % len(ordered)]


def format_example(ex, en=None, scale=1.0, summaries=None):
    esc = lambda s: html.escape(s, quote=False)
    ge_map = (en or {}).get("_ge", {})
    en = (en or {}).get(ex["id"], {})
    n = lambda k: int(k * scale)
    lines = [f"<b>Норма дня · {esc(ex['topic'])}</b>", ""]
    sm = (summaries or {}).get(ex["id"])
    if sm:  # краткое сравнение стран с цифрами — сверху, затем подробности по каждой стране
        lines += ["<b>Коротко</b>", esc(sm["ru"]), "", "<i>In short:</i> " + esc(sm["en"]), "", "<b>Подробнее</b>", ""]
    ru = ex["ru"]
    lines += [f"<b>Россия</b> — {esc(ru['label'].split(' · ', 1)[-1])}",
              esc(cut(ru["ru"], n(700)))]
    if en.get("ru"):
        lines += ["", "EN: " + esc(cut(en["ru"], n(650)))]
    lines.append("")
    for key, name in (("ae", "ОАЭ (Дубай)"), ("ge", "Грузия")):
        p = ex[key]
        link = f'<a href="{ex["url"]}#{key}">{name}</a>'
        if not p:
            lines += [f"<b>{name}</b> — в портале по этой теме пока нет (⏳)", ""]
        elif p.get("weak"):
            lines += [f"<b>{link}</b> — точного аналога этой нормы в портале пока нет (⏳); вкладка страны ниже по ссылке.", ""]
        else:
            lines += [f"<b>{link}</b> — {esc(p['label'].split(' · ', 1)[-1])}", esc(cut(p["ru"], n(650)))]
            if key == "ae":
                english = p["orig"]  # ОАЭ: оригинал DBC уже на английском
            else:  # перевод привязан к конкретной цитате; если выбрана другая — строки EN нет
                english = ge_map.get(p["ru"][:80]) or (en.get("ge") if p["ru"].startswith(en.get("ge_src", "\0")) else None)
            if english:
                lines += ["EN: " + esc(cut(english, n(650)))]
            lines.append("")
    lines += ["Сопоставление — по теме страницы; перед использованием сверяйте с первоисточником.",
              f'<a href="{ex["url"]}#ru">Открыть тему на портале</a>']
    text = "\n".join(lines)
    if len(text) > LIMIT and scale > 0.3:  # не обрезаем тегами: сжимаем цитаты и пересобираем
        return format_example(ex, {ex["id"]: en, "_ge": ge_map}, scale * 0.8, summaries)
    return text


def row_rank(r):
    return rank({"id": r["page"]})


def pick_row(rows, today=None, index=None):
    ordered = sorted((r for r in rows if row_rank(r) < 9), key=lambda r: (row_rank(r), r["id"]))
    i = index if index is not None else max(0, ((today or date.today()) - START).days)
    return ordered[i % len(ordered)]


def format_row(r, scale=1.0, lang="ru"):
    """Строка матрицы портала. lang="ru": по странам — какая именно норма (пункт, формулировка с пояснением), затем краткая сводка;
    lang="en": то же по-английски (английская сводка и английские оригиналы там, где они есть)."""
    esc = lambda s: html.escape(s, quote=False)
    n = lambda k: int(k * scale)
    names = (("ru", "Россия", "Russia"), ("ae", "ОАЭ (Дубай)", "UAE (Dubai)"), ("ge", "Грузия", "Georgia"))
    ru = lang == "ru"
    en = r.get("en") or {}
    if not ru and not en:
        return None
    lines = [f"<b>{'Норма дня' if ru else 'Norm of the day'} · {esc(r['aspect'] if ru else en['aspect'])}</b>", ""]
    for k, ru_name, en_name in names:
        title = f'<a href="{r["url"]}#{k}">{ru_name if ru else en_name}</a>'
        lines += [f"<b>{title}</b>"]
        for d in (r.get("detail") or {}).get(k) or []:
            if ru:
                lines += [f"<i>{esc(d['label'])}</i>", esc(cut(d["ru"], n(480)))]
            elif d["lang"] == "en":  # английский оригинал нормы (ОАЭ)
                lines += [f"<i>{esc(d['label'])}</i>", esc(cut(d["orig"], n(480)))]
        lines += [("Коротко: " if ru else "In short: ") + esc(cut((r["ru"] if ru else en)[k], n(520))), ""]
    lines += ["Сопоставление — строка сравнительной матрицы портала; перед использованием сверяйте с первоисточником."
              if ru else "Comparison taken from the portal's matrix; check against the primary source before use.",
              f'<a href="{r["url"]}">{"Открыть тему на портале" if ru else "Open the topic on the portal"}</a>']
    text = "\n".join(lines)
    if len(text) > LIMIT and scale > 0.3:
        return format_row(r, scale * 0.8, lang)
    return text


# подписи строк грузинских таблиц (перевод рабочий) — чтобы таблица читалась без знания грузинского
KA = {
    "ძირითადი სტრუქტურული ჩარჩო": "основной несущий каркас",
    "იატაკის კონსტრუქცია": "конструкция перекрытия (пола)",
    "სახურავის კონსტრუქცია": "конструкция покрытия (кровли)",
    "მეოთხე და მის ზემოთ სართულები": "четвёртый этаж и выше",
    "მიწის დონის ქვემოთ, პირველი, მეორე და მესამე სართული": "ниже уровня земли, первый, второй и третий этажи",
    "ნებისმიერი ნაგებობა, რომელიც არ შედის ჩამონათვალში": "любое здание, не вошедшее в перечень",
    "საცხოვრებელი ერთეულის საზღვრებში": "в пределах жилой единицы",
    "დაკავებულობის აუცილებელი ტევადობა 50-ზე ნაკლები": "нагрузка (число людей) менее 50",
    "საცხოვრებელი ერთეულების მაქსიმალური რაოდენობა": "макс. число жилых единиц",
    "მაქსიმალური სავალი მანძილი": "макс. путь эвакуации",
    "საცხოვრებელი ერთეული": "жилых единицы",
    "დაკავებულობა": "группа",
    "სც-2": "СЦ‑2",
    "კონსტრუქციის ტიპი": "тип конструкции",
    "ყველა": "все",
    "სხვა": "прочие",
    "ცეცხლმედეგობა (სთ)": "огнестойкость (ч)",
    "დაუშვებელია": "не допускается",
}


def tr_ka(s):
    import re as _re
    for k, v in sorted(KA.items(), key=lambda kv: -len(kv[0])):
        s = s.replace(k, v)
    return _re.sub(r"(\d) სმ\b", r"\1 см", _re.sub(r"(\d) მ\b", r"\1 м", s))


def row_messages(r):
    """Русская часть: обзор (коротко по трём странам), затем отдельное сообщение по каждой стране с полными формулировками
    пунктов (если не помещается — несколько сообщений); в конце — одно английское сообщение."""
    esc = lambda s: html.escape(s, quote=False)
    names = (("ru", "Россия"), ("ae", "ОАЭ (Дубай)"), ("ge", "Грузия"))
    out = []
    head = [f"<b>Норма дня · {esc(r['aspect'])}</b>", "", "<b>Коротко по странам</b>"]
    for k, name in names:
        head += [f'<b><a href="{r["url"]}#{k}">{name}</a></b>', esc(cut(r["ru"][k], 700)), ""]
    head += ["Дальше — по каждой стране пункты нормы с формулировками."]
    out.append("\n".join(head))
    for k, name in names:
        title = f'<b><a href="{r["url"]}#{k}">{name}</a> — {esc(r["aspect"])}</b>'
        blocks = []
        for d in (r.get("detail") or {}).get(k) or []:
            b = f"<i>{esc(d['label'])}</i>\n{esc(cut(d['ru'].lstrip('*').replace('*', ''), 1500))}"
            if d.get("table"):
                b += "\n<b>Таблица</b>\n" + "\n".join(esc(tr_ka(x)) for x in d["table"][:14])
            blocks.append(b)
        if not blocks:
            blocks = ["Подробной выдержки по этой теме на вкладке страны пока нет — смотрите краткую сводку выше и страницу портала."]
        cur = [title, ""]
        for b in blocks:
            if len("\n".join(cur + [b])) > LIMIT - 300 and len(cur) > 2:
                out.append("\n".join(cur))
                cur = [title + " (продолжение)", ""]
            cur += [b, ""]
        cur.append(f'<a href="{r["url"]}#{k}">Открыть вкладку «{name}» на портале</a>')
        out.append("\n".join(cur))
    out[-1] += "\n\nСопоставление — по теме страницы портала; перед использованием сверяйте с первоисточником."
    en = format_row(r, lang="en")
    if en:
        out.append(en)
    return out


def send(text):
    token, chat = os.environ["DAILY_BOT_TOKEN"], os.environ["DAILY_CHAT_ID"]
    body = json.dumps({"chat_id": chat, "text": text, "parse_mode": "HTML",
                       "disable_web_page_preview": True}).encode()
    req = urllib.request.Request(f"https://api.telegram.org/bot{token}/sendMessage",
                                 data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        resp = json.load(r)
    if not resp.get("ok"):
        raise RuntimeError(f"Telegram: {resp}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--index", type=int)
    a = ap.parse_args()
    row = pick_row(json.loads(ROWS.read_text(encoding="utf-8")), index=a.index)
    texts = row_messages(row)
    for text in texts:
        if a.dry_run:
            print(text + "\n" + "=" * 40)
        else:
            send(text)
    if not a.dry_run:
        print("отправлено:", len(texts))


if __name__ == "__main__":
    main()
