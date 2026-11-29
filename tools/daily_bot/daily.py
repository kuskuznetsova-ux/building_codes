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


def format_row(r, scale=1.0):
    """Строка матрицы портала: Россия — ОАЭ — Грузия, затем то же по-английски."""
    esc = lambda s: html.escape(s, quote=False)
    n = lambda k: int(k * scale)
    names = (("ru", "Россия", "Russia"), ("ae", "ОАЭ (Дубай)", "UAE (Dubai)"), ("ge", "Грузия", "Georgia"))
    lines = [f"<b>Норма дня · {esc(r['aspect'])}</b>", ""]
    for k, ru_name, _ in names:
        name = f'<a href="{r["url"]}#{k}">{ru_name}</a>'
        lines += [f"<b>{name}</b>", esc(cut(r["ru"][k], n(900))), ""]
    en = r.get("en")
    if en:
        lines += ["<b>English</b>", ""]
        for k, _, en_name in names:
            lines += [f"<b>{en_name}</b>", esc(cut(en[k], n(900))), ""]
    lines += ["Сопоставление — строка сравнительной матрицы портала; перед использованием сверяйте с первоисточником.",
              f'<a href="{r["url"]}">Открыть тему на портале</a>']
    text = "\n".join(lines)
    if len(text) > LIMIT and scale > 0.3:
        return format_row(r, scale * 0.8)
    return text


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
    text = format_row(pick_row(json.loads(ROWS.read_text(encoding="utf-8")), index=a.index))
    if a.dry_run:
        print(text)
    else:
        send(text)
        print("отправлено")


if __name__ == "__main__":
    main()
