# -*- coding: utf-8 -*-
"""Вкладка «ОАЭ (Дубай)»: нормы UAE FLSC (Fire and Life Safety Code of Practice, Civil Defence, сентябрь 2018, CDGH-OP-25).
Текст кодекса лежит в приватном репозитории norm-sources (в публичный репозиторий портала не копируется);
здесь — только процитированные таблицы и пункты. Запуск: python tools/ae_gen/flsc.py  (идемпотентно: блок между маркерами заменяется).
Цитаты — английский оригинал дословно (таблицы воспроизведены вручную по постраничной выгрузке pdftotext -layout), перевод рабочий."""
import os, re
DOCS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'docs')
STAMP = '29.11.26'
SRC = 'UAE Fire and Life Safety Code of Practice, 2018 (CDGH-OP-25), Dubai Civil Defence / General Command of Civil Defence'
START, END = '    <!-- flsc:start -->', '    <!-- flsc:end -->'

def item(label, orig, ru):
    return {'label': label, 'orig': orig, 'ru': ru}

N14 = item('UAE FLSC, гл. 3, п. 4.3.1, табл. 3.14 (число путей эвакуации)',
"""4.3.1. Minimum number of means of egress from any storey or portion thereof shall be as per Table 3.14.

| CRITERIA | NUMBER OF EXITS |
|---|---|
| i. ANY BUILDING, FLOOR, STOREY | Minimum 2 Means of Egress |
| ii. OCCUPANT LOAD LESS THAN 500 | Minimum 2 Exits |
| iii. OCCUPANT LOAD 500 - 1000 | Not less than 3 Exits |
| iv. OCCUPANT LOAD MORE THAN 1000 | Not less than 4 Exits |
| v. BALCONY, MEZZANINE, | Minimum 2 Means of Egress |
| vi. OCCUPANT LOAD MORE THAN 6000 AT OUTDOORS | Not less than 3 Exits |
| vii. OCCUPANT LOAD MORE THAN 9000 AT OUTDOORS | Not less than 4 Exits |""",
"Минимальное число путей эвакуации с любого этажа или его части — по табл. 3.14: любое здание, этаж — не менее 2 путей эвакуации; нагрузка менее 500 человек — не менее 2 выходов; 500–1000 — не менее 3; более 1000 — не менее 4; балкон, мезонин — не менее 2; на открытом воздухе при нагрузке более 6000 — не менее 3, более 9000 — не менее 4 выходов.")

R15A = item('UAE FLSC, гл. 3, п. 4.4.5, табл. 3.15.a (удалённость выходов друг от друга)',
"""4.4.5. Remoteness of Exit arrangement in buildings shall be as per Table 3.15.a.

| BUILDING | EXIT REMOTENESS | MEASUREMENT OF DISTANCE |
|---|---|---|
| i. LOWRISE, SPRINKLERED | 1/3 of floor diagonal | Shortest walking distance between exits |
| ii. LOWRISE, NON SPRINKLERED | 1/2 of floor diagonal | Shortest walking distance between exits |
| iii. MIDRISE, SPRINKLERED | 1/3 of floor diagonal | Shortest walking distance between exits |
| iv. MIDRISE, NON SPRINKLERED | 1/2 of floor diagonal | Shortest walking distance between exits |
| v. HIGHRISE, SPRINKLERED | 1/3 of floor diagonal | Straight line between center of exit doors |
| vi. SUPER HIGHRISE, SPRINKLERED | 1/3 of floor diagonal | Straight line between center of exit doors |""",
"Выходы разносят на расстояние: в малоэтажных и среднеэтажных зданиях со спринклерами — не менее 1/3 диагонали этажа, без спринклеров — 1/2 диагонали (по кратчайшему пути ходьбы между выходами); в высотных и супервысотных зданиях со спринклерами — 1/3 диагонали (по прямой между центрами дверей выходов).")

R15P = item('UAE FLSC, гл. 3, п. 4.4.8 (стоянки: удалённость выходов)',
"""4.4.8. Remoteness of exits as per Table 3.15.a. shall not apply to basements and podiums where the area is only used for parking vehicles, generator rooms, server rooms, battery rooms and service rooms, provided the travel distance requirements of 61m are met. The remoteness of stairs in such podiums and basements shall be as per Table 3.15.b.""",
"Правило удалённости выходов по табл. 3.15.a не применяется к подвалам и подиумам, используемым только для стоянки автомобилей, генераторных, серверных, аккумуляторных и служебных помещений, при условии соблюдения пути эвакуации 61 м; удалённость лестниц в них — по табл. 3.15.b.")

R15B = item('UAE FLSC, гл. 3, табл. 3.15.b (подземные и открытые стоянки)',
"""| BUILDING | EXIT REMOTENESS |
|---|---|
| i. BASEMENT AND ENCLOSED PODIUM USED ONLY FOR VEHICLE PARKING AND SERVICE ROOMS, WITH SPRINKLER PROTECTION | Maximum of 61 m of travel path from most remote point to exit door. Dead end and Commonpath shall not exceed 15 m. |
| ii. BASEMENT AND ENCLOSED PODIUM USED ONLY FOR VEHICLE PARKING AND SERVICE ROOMS, NON-SPRINKLERED | Maximum of 46 m of travel path from most remote point to exit door. Dead end and Commonpath shall not exceed 15 m. |
| iii. OPEN PODIUM USED ONLY FOR VEHICLE PARKING AND SERVICE ROOMS, SPRINKLERED | Maximum of 122 m of travel path from most remote point to exit door. Dead end and Commonpath shall not exceed 15 m. |
| iv. OPEN PODIUM USED ONLY FOR VEHICLE PARKING AND SERVICE ROOMS, NON-SPRINKLERED | Maximum of 122 m of travel path from most remote point to exit door. Dead end and Commonpath shall not exceed 15 m. |

(Measurement: walking distance from the most remote parking lot, along the natural path of travel to an exit.)""",
"Подвал и закрытый подиум только под стоянку и служебные помещения: со спринклерами — путь от самой удалённой точки до двери выхода не более 61 м, без спринклеров — 46 м; тупик и общий путь — не более 15 м. Открытый подиум (со спринклерами и без них): путь не более 122 м, тупик и общий путь — не более 15 м. Расстояние измеряют от самого удалённого места стоянки по естественному пути движения до выхода.")

P313 = item('UAE FLSC, гл. 3, табл. 3.13 (коэффициенты нагрузки: стоянки)',
"""| OCCUPANCY | OCCUPANT LOAD FACTOR PER PERSON | STAIR CAPACITY PER PERSON | RAMP CAPACITY PER PERSON |
|---|---|---|---|
| 19. PARKING, GROUP A,B — i. Enclosed parkings | 27.9 m2 | 7.6 mm | 5 mm |
| 19. PARKING, GROUP A,B — ii. Open parkings | 27.9 m2 | 7.6 mm | 5 mm |
| 20. PARKING, GROUP C — i. Mechanical/Robotic parkings | 46.5 m2 | 7.6 mm | 5 mm |""",
"Нагрузка для стоянок: закрытые и открытые стоянки — 1 человек на 27,9 м²; механизированные (роботизированные) — 1 человек на 46,5 м². Ширина лестницы — 7,6 мм, пандуса — 5 мм на человека.")

T316_RES = item('UAE FLSC, гл. 3, п. 4.5.4, табл. 3.16 (общий путь, тупик, путь эвакуации: жилые)',
"""4.5.4. Limitations of Commonpath, Dead ends and Travel Distance in buildings shall be as per Table 3.16. Where “S” is building protected by sprinkler system, “NS” is building not protected with sprinkler system, “NR” is No Requirements and “NA” is Not Applicable.

| OCCUPANCY | COMMONPATH | DEAD END | TRAVEL DISTANCE |
|---|---|---|---|
| 6. RESIDENTIAL GROUP A — i. Apartment Main door to exit | S 15 m, NS 10.7 m | S 15 m, NS 10.7 m | S 61 m, NS 30 m |
| 6. RESIDENTIAL GROUP A — ii. Within Apartment to Main door | S 38 m, NS 23 m | NA | S 38 m, NS 23 m |
| 6. RESIDENTIAL GROUP A — iii. Apartment Main door to Outside Stair | S 15 m, NS 10.7 m | S 15 m, NS 10.7 m | S 61 m, NS 30 m |
| 6. RESIDENTIAL GROUP A — iv. Other than dwelling units to Exit Stair | S 15 m, NS 10.7 m | S 15 m, NS 10.7 m | S 76 m, NS 61 m |""",
"Общий путь, тупик и путь эвакуации (S — здание со спринклерами, NS — без спринклеров). Жилые здания, группа A: от входной двери квартиры до выхода — общий путь 15 м (без спринклеров 10,7 м), тупик 15 м (10,7 м), путь эвакуации 61 м (без спринклеров 30 м); внутри квартиры до входной двери — 38 м (без спринклеров 23 м); от входной двери квартиры до наружной лестницы — как до выхода; из нежилых помещений до эвакуационной лестницы — путь 76 м (61 м).")

B313 = item('UAE FLSC, гл. 3, табл. 3.13 и 3.16 (офисы: нагрузка и пути эвакуации)',
"""| OCCUPANCY | OCCUPANT LOAD FACTOR PER PERSON | STAIR CAPACITY PER PERSON | RAMP CAPACITY PER PERSON |
|---|---|---|---|
| 2. BUSINESS, GROUP A,B,C. — i. Regular Office areas | 9.3 m2 | 7.6 mm | 5 mm |
| 2. BUSINESS, GROUP A,B,C. — ii. Concentrated Office areas | 4.6 m2 | 7.6 mm | 5 mm |

| OCCUPANCY | COMMONPATH | DEAD END | TRAVEL DISTANCE |
|---|---|---|---|
| 2. BUSINESS, GROUP A,B,C. — i. Regular Office areas | S 30 m, NS 23 m | S 15 m, NS 6.1 m | S 91 m, NS 61 m |""",
"Офисы (Business): нагрузка — 1 человек на 9,3 м² обычных офисных помещений и на 4,6 м² «концентрированных» (с плотным размещением рабочих мест); ширина лестницы 7,6 мм и пандуса 5 мм на человека. Общий путь — 30 м (без спринклеров 23 м), тупик — 15 м (6,1 м), путь эвакуации — 91 м (без спринклеров 61 м).")

A105 = item('UAE FLSC, гл. 10, п. 2.7.1, табл. 10.5, п. 1.i (дымоудаление в атриумах)',
"""Atrium spaces shall be protected by a smoke management system, designed in accordance with an engineering analysis and/or computational software to maintain tenable conditions (smoke interface layer) at a minimum height of 1830 mm above the highest walking surface open to the atrium or floor which serves as part of the means of egress, for a duration of 20 minutes or 1.5 times the calculated egress time, whichever is more.""",
"Атриумы защищают системой управления дымом, рассчитанной на основе инженерного анализа и (или) программного расчёта: на высоте не менее 1830 мм над самой высокой ходовой поверхностью, открытой в атриум, или над этажом, входящим в путь эвакуации, поддерживаются приемлемые условия (граница дымового слоя) в течение 20 минут или 1,5 расчётного времени эвакуации — что больше.")

PAGES = {
    'pozharnaya/vyhody': [N14, R15A],
    'pozharnaya/avtostoyanki': [R15P, N14, R15B, P313],
    'parkovki/evakuaciya': [R15P, N14, R15B],
    'pozharnaya/rasstoyanie': [T316_RES],
    'obshchestvennye/rabochie': [B313],
    'obshchestvennye/atrium': [A105],
}

def block(items):
    out = [START, '']
    for it in items:
        lines = it['orig'].split('\n')
        out += ['    <div class="pair" markdown>', '    <div class="orig" markdown>', '']
        out += ['    ' + (f'*en · {it["label"]}:* <small class="actual">актуально на момент публикации {STAMP}</small> ' + lines[0]) if True else '']
        out += [('    ' + l if l.strip() else '') for l in lines[1:]]
        out += ['', '    </div>', '    <div class="ru" markdown>', '', '    ' + it['ru'], '', '    </div>', '    </div>', '']
    out += [END]
    return '\n'.join(out)

def apply_page(rid, items):
    p = os.path.join(DOCS, rid + '.md')
    t = open(p, encoding='utf-8').read()
    m = re.search(r'(=== "ОАЭ[^"]*"\n)(.*?)(?=\n=== "|\Z)', t, re.S)
    assert m, rid
    head, body = m.group(1), m.group(2)
    body = re.sub(r'\n?' + re.escape(START) + r'.*?' + re.escape(END) + r'\n?', '\n', body, flags=re.S)  # прежний блок
    body = re.sub(r'\n\s*(⏳ Не найдено\.)\s*\n', '\n', '\n' + body + '\n').strip('\n')
    # источники: добавить строку про FLSC (без ссылки — копия кодекса не публикуется)
    src_line = f'    - {SRC}'
    if '**Источники**' in body:
        if SRC not in body:
            body = body.rstrip('\n') + '\n' + src_line
        body_parts = body.split('**Источники**', 1)
        new = body_parts[0].rstrip('\n') + '\n\n' + block(items) + '\n\n    **Источники**' + body_parts[1]
    else:
        new = body.rstrip('\n') + '\n\n' + block(items) + '\n\n    **Источники**\n\n' + src_line
    t = t[:m.start()] + head + '\n' + new.strip('\n') + '\n' + t[m.end():]
    open(p, 'w', encoding='utf-8').write(t)

if __name__ == '__main__':
    for rid, items in PAGES.items():
        apply_page(rid, items)
        print('ok', rid, len(items))
