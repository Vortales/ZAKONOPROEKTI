# -*- coding: utf-8 -*-
"""ACT.349. Процессуальный кодекс: «ордер на арест» -> ордер Arrest and Search (D29).

Дефект: статья 78 часть 1 ПК ссылается на «ордер на арест» - такого типа
в законе «О системе ордеров» нет; задержание с арестом и обыском даёт
ордер Arrest and Search (AS).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import docx_kit
import redact

DATE_EN = 'DECEMBER 08, 2026'
DATE_RU = '8 декабря 2026 года'

PART = 'Процессуальный'
ACT_FULL = 'Процессуальный кодекс штата Сан-Андреас'


def build_349(path):
    p1 = redact.edit(
        PART, '78',
        'если не авторизован ордер на арест',
        'если не авторизован ордер Arrest and Search (AS)',
        'Статья 6 Закона О системе ордеров штата Сан-Андреас определяет '
        'исчерпывающий перечень типов ордеров: Access to Raid, Arrest and '
        'Search (AS), Access to Investigation (AI), Suspension of Immunity, '
        'Removal of Immunity, Martial Law и State of Emergency. «Ордер на '
        'арест» среди них нет: задержание с последующим арестом и обыском '
        'даёт ордер Arrest and Search (AS). Ссылка статьи 78 приведена к '
        'названию типа; смысл нормы - направление дела в суд, когда арест не '
        'авторизован - сохраняется.',
    )
    p1['act'] = ACT_FULL

    docx_kit.build(
        path,
        act='349',
        title=ACT_FULL,
        date_en=DATE_EN,
        date_ru=DATE_RU,
        subject='о внесении изменений в Процессуальный кодекс штата Сан-Андреас',
        essence='Приводит ссылку статьи 78 к типу ордера из Закона О системе '
                'ордеров: «ордер на арест» заменён на ордер Arrest and Search '
                '(AS).',
        items=[p1],
        procedure='Кодекс принимается в порядке статьи 80 Конституции: '
                  'большинство голосов действующих сенаторов; в случае вето '
                  'Губернатора - не менее двух третей голосов от общего числа '
                  'действующих сенаторов.',
    )
    return path
