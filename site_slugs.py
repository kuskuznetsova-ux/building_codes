"""Латинские идентификаторы вкладок стран, чтобы на них можно было ссылаться как #rs, #eu."""
from pymdownx.slugs import slugify

_EN = {'russia': 'ru', 'serbia': 'rs', 'eu': 'eu', 'england': 'uk', 'georgia': 'ge', 'india': 'in', 'uae': 'ae'}
_TABS = {'россия': 'ru', 'сербия': 'rs', 'ес': 'eu', 'англия': 'uk', 'грузия': 'ge', 'индия': 'in', 'оаэ': 'ae'}


def tab_slugify(value, separator):
    key = value.lower()
    for word, code in _EN.items():
        if key.startswith(word):
            return code
    for word, code in _TABS.items():
        if word in key:
            return code
    return slugify(case='lower')(value, separator)
