# -*- coding: utf-8 -*-
"""Английские версии страниц стадий (docs/stadii/NN-*.md -> NN-*.en.md) по словарю ru_en_stages.json.
Оригиналы норм (на языке страны) не переводятся: меняется только русская колонка (перевод) -> английская,
подписи цитат, заголовки, списки, таблицы. Цитаты на английском показываются без колонки перевода.
Запуск: python tools/i18n/stages_en.py [номера страниц через запятую]   (без аргумента — все страницы словаря)
        python tools/i18n/stages_en.py --missing 01   — печатает непереведённые строки страницы в JSON."""
import re, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
DOCS = os.path.join(HERE, '..', '..', 'docs', 'stadii')
DICT = os.path.join(HERE, 'ru_en_stages.json')
LANG = {'ru': 'Russian', 'srpski': 'Serbian', 'ka': 'Georgian', 'en': 'English', 'de': 'German', 'fr': 'French',
        'es': 'Spanish', 'hr': 'Croatian', 'cs': 'Czech', 'ru (офиц. перевод)': 'Russian (official translation)'}
LABEL_WORDS = [  # порядок важен: длинные раньше
    ('актуально на момент публикации', 'valid as of publication'),
    ('(первичная редакция)', '(original edition)'),
    ('(продолжение)', '(continued)'),
    ('Постановления', 'Resolution'), ('Постановление', 'Resolution'), ('Пост.', 'Res.'),
    ('Правилник', 'Pravilnik'), ('Закон о планировании и строительстве', 'Law on Planning and Construction'),
    ('Закон', 'Law'), ('Кодекс', 'Code'), ('ГрК РФ', 'Urban Planning Code of the RF'),
    ('чл.', 'Art.'), ('ст.', 'Art.'), ('п.', 'cl.'), ('пп.', 'cl.'), ('табл.', 'Table'), ('ч.', 'Part'),
    ('прил.', 'App.'), ('Прил.', 'App.'), ('разд.', 'Sect.'), ('гл.', 'Ch.'), ('абз.', 'para.'),
    ('(Чехия)', '(Czechia)'), ('(Франция)', '(France)'), ('(Германия)', '(Germany)'), ('(Австрия)', '(Austria)'), ('(Испания)', '(Spain)'),
    ('(по описанию iTeh)', '(as described by iTeh)'), ('(по описанию', '(as described by'), ('стадии', 'stages'), ('стадия', 'stage'), ('(чешск.)', '(Czech)'),
    (' и ', ' and '), ('офиц. перевод', 'official translation'), ('исходная редакция', 'original edition'),
]
TABS = {'Россия': 'Russia', 'Сербия': 'Serbia', 'ЕС (EN 16310)': 'EU (EN 16310)', 'ЕС': 'EU',
        'Англия (RIBA 2020)': 'England (RIBA 2020)', 'Англия': 'England', 'ОАЭ (Дубай)': 'UAE (Dubai)',
        'Грузия': 'Georgia', 'Индия': 'India'}
CYR = re.compile('[А-Яа-я]')
TR = json.load(open(DICT, encoding='utf-8')) if os.path.exists(DICT) else {}
MISSING = []


def tr_label(label):
    out = label
    for a, b in LABEL_WORDS:
        out = out.replace(a, b)
    if CYR.search(out):
        MISSING.append('LABEL:' + label)
    return out


def tr_text(s):
    """Перевод строки без отступа; None — перевода нет."""
    k = s.strip()
    if k in TR:
        return TR[k]
    m = re.fullmatch(r'(- )?\[([^\]]+)\]\(([^)]+)\)', k)  # пункт списка из одной ссылки
    if m and m.group(2) in TR:
        return f'{m.group(1) or ""}[{TR[m.group(2)]}]({m.group(3)})'
    return None


def line(l):
    if not CYR.search(l):
        return l
    ind = l[:len(l) - len(l.lstrip())]
    k = l.strip()
    m = re.match(r'^=== "([^"]+)"$', k)
    if m and m.group(1) in TABS:
        return f'{ind}=== "{TABS[m.group(1)]}"'
    if k.startswith('|'):  # строка таблицы
        cells = k.split('|')[1:-1]
        res = []
        for c in cells:
            c0 = c.strip()
            if not CYR.search(c0) or re.fullmatch(r':?-+:?', c0):
                res.append(c)
                continue
            t = tr_text(c0)
            if t is None:
                MISSING.append(c0); t = c0
            res.append(' ' + t + ' ')
        return ind + '|' + '|'.join(res) + '|'
    t = tr_text(k)
    if t is None:
        MISSING.append(k)
        return l
    return ind + t


PAIR = re.compile(r'(?P<ind> *)<div class="pair" markdown>\n(?P=ind)<div class="orig" markdown>\n\n(?P<orig>(?:(?!</div>).)*?)\n\n(?P=ind)</div>\n'
                  r'(?P=ind)<div class="ru" markdown>\n\n(?P<ru>(?:(?!</div>).)*?)\n\n(?P=ind)</div>\n(?P=ind)</div>', re.S)
ORIG = re.compile(r'^(?P<ind> *)\*(?P<lang>[^*·]+?) · (?P<label>[^*]+?):\*(?P<rest>.*)$', re.S)


def orig_par(par, ind):
    """Один абзац-цитата в колонке оригинала: переводим только подпись; возвращает (текст, код языка)."""
    om = ORIG.match(par.split('\n')[0])
    if not om:
        return par, ''
    lang_code = om.group('lang').strip()
    rest = om.group('rest')
    sm = re.match(r'\s*<small class="actual">(.*?)</small>(.*)$', rest, re.S)
    small = ''
    if sm:
        small = ' <small class="actual">' + tr_label(sm.group(1)) + '</small>'
        rest = sm.group(2)
    head = f'{ind}*{LANG.get(lang_code, lang_code)} · {tr_label(om.group("label"))}:*{small}{rest}'
    return '\n'.join([head] + par.split('\n')[1:]), lang_code


def pair(m):
    ind, orig, ru = m.group('ind'), m.group('orig'), m.group('ru')
    parts = [orig_par(par, ind) for par in orig.split('\n\n')]
    orig_out = '\n\n'.join(p[0] for p in parts)
    lang_code = parts[0][1]
    if lang_code == 'en':  # оригинал уже на английском
        return f'{ind}<div class="pair single" markdown>\n{ind}<div class="orig" markdown>\n\n{orig_out}\n\n{ind}</div>\n{ind}</div>'
    ru_out = '\n'.join(line(x) for x in ru.split('\n'))
    return (f'{ind}<div class="pair" markdown>\n{ind}<div class="orig" markdown>\n\n{orig_out}\n\n{ind}</div>\n'
            f'{ind}<div class="ru" markdown>\n\n{ru_out}\n\n{ind}</div>\n{ind}</div>')


def convert(text):
    blocks = []

    def keep(m):  # готовые блоки цитат защищаем от повторной обработки
        blocks.append(pair(m))
        return f'\x00PAIR{len(blocks) - 1}\x00'
    text = PAIR.sub(keep, text)
    out, fence = [], False
    for l in text.split('\n'):
        if l.strip().startswith('```'):
            fence = not fence
        out.append(l if fence else line(l))
    res = '\n'.join(out)
    return re.sub(r'\x00PAIR(\d+)\x00', lambda m: blocks[int(m.group(1))], res)


def pages(sel=None):
    fs = sorted(f for f in os.listdir(DOCS) if re.match(r'\d\d-.*\.md$', f) and not f.endswith('.en.md'))
    return [f for f in fs if not sel or f[:2] in sel]


if __name__ == '__main__':
    args = sys.argv[1:]
    if args and args[0] == '--missing':
        for f in pages(args[1:]):
            MISSING.clear(); convert(open(os.path.join(DOCS, f), encoding='utf-8').read())
            seen = {}
            for k in MISSING: seen.setdefault(k, '')
            print(json.dumps(seen, ensure_ascii=False, indent=0))
        sys.exit()
    for f in pages(args[0].split(',') if args else None):
        MISSING.clear()
        txt = convert(open(os.path.join(DOCS, f), encoding='utf-8').read())
        open(os.path.join(DOCS, f[:-3] + '.en.md'), 'w', encoding='utf-8').write(txt)
        print(f, 'не переведено строк:', len(set(MISSING)))
