# -*- coding: utf-8 -*-
"""Добавляет в ячейки матриц тематических страниц кнопку «Далее» (ведёт на вкладку страны на той же странице).
Идемпотентно; ячейки с ⏳ в начале и первая колонка не трогаются."""
import glob, os, re, sys
TAB = {"Россия": "ru", "Сербия": "rs", "ЕС": "eu", "Англия": "uk", "ОАЭ": "ae", "Грузия": "ge", "Индия": "in"}
MATRIX = re.compile(r'(<div class="matrix[^"]*" markdown>\s*\n)(.*?)(\n</div>)', re.S)
SPLIT = re.compile(r'(?<!\\)\|')

def fix(block, slug):
    lines = block.split("\n")
    hdr = None
    out = []
    for l in lines:
        if not l.startswith("|"):
            out.append(l); continue
        cells = SPLIT.split(l.strip()[1:-1]) if l.strip().endswith("|") else None
        if cells is None:
            out.append(l); continue
        if hdr is None:
            hdr = [c.strip() for c in cells]; out.append(l); continue
        if re.match(r'^[\s\-:|]+$', l):
            out.append(l); continue
        if len(cells) != len(hdr):
            out.append(l); continue
        for i in range(1, len(cells)):
            c = cells[i].strip()
            tab = next((v for k, v in TAB.items() if hdr[i].startswith(k)), None)
            if not tab or not c or c.startswith("⏳") or ".more" in c:
                continue
            cells[i] = f" {c}<br>[Далее]({slug}.md#{tab}){{ .more }} "
        out.append("|" + "|".join(cells) + "|")
    return "\n".join(out)

n = 0
for f in sorted(glob.glob("docs/*/*.md")):
    if f.endswith(".en.md") or f.endswith("/index.md") or "/stadii/" in f:
        continue
    t = open(f, encoding="utf-8").read()
    slug = os.path.basename(f)[:-3]
    new = MATRIX.sub(lambda m: m.group(1) + fix(m.group(2), slug) + m.group(3), t)
    if new != t:
        open(f, "w", encoding="utf-8").write(new); n += 1
print("страниц:", n)
