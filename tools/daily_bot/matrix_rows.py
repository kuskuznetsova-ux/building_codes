# -*- coding: utf-8 -*-
"""Строки сравнительных матриц портала (Россия — ОАЭ — Грузия) для «Нормы дня».
Берём ту же строку, что на портале, русскую и (если есть .en.md) английскую."""
import glob, os, re, json, sys

SKIP = ("normy/", "bim/", "sravnenie/", "stadii/", "gradostroitelstvo/")
SITE = "https://kuskuznetsova-ux.github.io/building_codes/"
MATRIX = re.compile(r'<div class="matrix[^"]*" markdown>\s*\n(.*?)\n</div>', re.S)
SPLIT = re.compile(r'(?<!\\)\|')


def clean(cell):
    c = re.sub(r'<br>\s*<small>(.*?)</small>', lambda m: " (" + re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', m.group(1)) + ")", cell)
    c = re.sub(r'<br>\s*\[(?:Подробнее|More)[^\]]*\]\([^)]*\)\{[^}]*\}', '', c)
    c = re.sub(r'\[([^\]]*)\]\([^)]*\)\{[^}]*\}', '', c)  # кнопки «Далее/More»
    c = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', c)
    c = re.sub(r'\{\s*\.more\s*\}', '', c)
    c = c.replace("<br>", " ").replace("**", "")
    return " ".join(c.split())


def table_rows(text):
    m = MATRIX.search(text)
    if not m:
        return None, []
    lines = [l for l in m.group(1).split("\n") if l.startswith("|")]
    hdr = [c.strip() for c in lines[0].strip().strip("|").split("|")]
    rows = []
    for l in lines[2:]:
        c = [x.strip() for x in SPLIT.split(l.strip().strip("|"))]
        if len(c) == len(hdr):
            rows.append(c)
    return hdr, rows


def col(hdr, *names):
    for i, h in enumerate(hdr):
        if any(h.startswith(n) for n in names):
            return i


def filled(c):
    return len(c) > 25 and not c.startswith("⏳")


def build(docs="docs"):
    out = []
    for f in sorted(glob.glob(os.path.join(docs, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(f, docs)[:-3]
        if f.endswith(".en.md") or rel.startswith(SKIP):
            continue
        t = open(f, encoding="utf-8").read()
        hdr, rows = table_rows(t)
        if not hdr:
            continue
        ix = [col(hdr, "Россия"), col(hdr, "ОАЭ"), col(hdr, "Грузия")]
        if None in ix:
            continue
        en_rows, en_hdr = [], None
        enf = f[:-3] + ".en.md"
        if os.path.exists(enf):
            en_hdr, en_rows = table_rows(open(enf, encoding="utf-8").read())
        page = rel[:-5] if rel.endswith("/index") else rel
        for n, r in enumerate(rows):
            if not all(filled(r[i]) for i in ix):
                continue
            link = re.search(r'\]\(([\w\-]+)\.md', r[0])
            target = (os.path.dirname(rel) + "/" + link.group(1) if link else rel[:-6] if rel.endswith("/index") else rel).lstrip("/")
            aspect = clean(r[0])
            item = {"id": f"{rel}#{n}", "page": rel, "aspect": aspect, "target": target,
                    "url": SITE + target + "/",
                    "ru": {k: clean(r[i]) for k, i in zip(("ru", "ae", "ge"), ix)}}
            if en_hdr and len(en_rows) == len(rows):
                ej = [col(en_hdr, "Russia"), col(en_hdr, "UAE"), col(en_hdr, "Georgia")]
                if None not in ej:
                    er = en_rows[n]
                    item["en"] = {"aspect": clean(er[0]), **{k: clean(er[i]) for k, i in zip(("ru", "ae", "ge"), ej)}}
            out.append(item)
    return out


if __name__ == "__main__":
    docs = sys.argv[1] if len(sys.argv) > 1 else "docs"
    rows = build(docs)
    json.dump(rows, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "rows.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(len(rows), "строк;", sum(1 for r in rows if "en" in r), "с английским")
