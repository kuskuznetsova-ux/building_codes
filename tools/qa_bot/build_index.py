# -*- coding: utf-8 -*-
"""Индекс портала для бота-отвечальщика: кусочки текста страниц (по вкладкам стран) со ссылками.
Запуск после сборки сайта:  python tools/qa_bot/build_index.py docs site/qa-index.json"""
import glob, json, os, re, sys

SITE = "https://kuskuznetsova-ux.github.io/building_codes/"
TABS = {"Россия": "ru", "Сербия": "rs", "ЕС": "eu", "Евросоюз": "eu", "Англия": "uk", "ОАЭ": "ae", "Грузия": "ge", "Индия": "in", "Германия": "de",
        "Russia": "ru", "Serbia": "rs", "EU": "eu", "England": "uk", "UAE": "ae", "Georgia": "ge", "India": "in", "Germany": "de"}
MAXLEN = 1400


def clean(t):
    t = re.sub(r"<small[^>]*>.*?</small>", "", t, flags=re.S)
    t = re.sub(r"\{[^}\n]*\}", "", t)                       # { .more } и т. п.
    t = re.sub(r"</?(?:div|small|br)[^>]*>", " ", t)
    t = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", t)          # ссылки -> текст
    t = re.sub(r"[*_`]+", "", t)
    t = re.sub(r"^\s*\|?[\s\-:|]+\|?\s*$", "", t, flags=re.M)  # разделители таблиц
    t = t.replace("|", " · ")
    return " ".join(t.split())


def pieces(text):
    """(метка вкладки или None, текст) по вкладкам первого уровня."""
    parts = re.split(r'^=== "([^"]+)"\s*$', text, flags=re.M)
    out = [(None, parts[0])]
    for i in range(1, len(parts), 2):
        out.append((parts[i], parts[i + 1]))
    return out


def chunks(body, limit=MAXLEN):
    s = clean(body)
    while s:
        if len(s) <= limit:
            yield s
            return
        cut = max(s.rfind(". ", 0, limit), s.rfind("; ", 0, limit))
        cut = cut + 1 if cut > limit * 0.5 else limit
        yield s[:cut].strip()
        s = s[cut:].strip()


def build(docs):
    out = []
    for f in sorted(glob.glob(os.path.join(docs, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(f, docs)[:-3]
        en = rel.endswith(".en")
        if en:
            rel = rel[:-3]
        page = rel[:-5] if rel.endswith("/index") else ("" if rel == "index" else rel)
        url = SITE + ("en/" if en else "") + (page + "/" if page else "")
        text = open(f, encoding="utf-8").read()
        m = re.search(r"^# (.+)$", text, re.M)
        title = m.group(1).strip() if m else rel
        for tab, body in pieces(text):
            code = None
            if tab:
                code = next((v for k, v in TABS.items() if tab.startswith(k)), None)
            for c in chunks(body):
                if len(c) < 60:
                    continue
                label = title + (f" · {tab}" if tab else "")
                out.append({"u": url + (f"#{code}" if code else ""), "t": label, "x": c})
    return out


if __name__ == "__main__":
    docs = sys.argv[1] if len(sys.argv) > 1 else "docs"
    dst = sys.argv[2] if len(sys.argv) > 2 else "site/qa-index.json"
    idx = build(docs)
    os.makedirs(os.path.dirname(dst) or ".", exist_ok=True)
    json.dump(idx, open(dst, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(idx), "фрагментов,", os.path.getsize(dst) // 1024, "КБ")
