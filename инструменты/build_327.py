# -*- coding: utf-8 -*-
"""Пересборка партии ACT.327-336 одной командой.

Запускать из корня репозитория:
    python инструменты/build_327.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import act327
import act328
import act329
import act330
import act331
import act332
import act333
import act334
import act335
import act336

OUT = 'Законопроекты'

ACTS = [
    (act327.build_327, 'ACT.327.Часть 6 статьи 80 Конституции.docx'),
    (act328.build_328, 'ACT.328.Право законодательной инициативы.docx'),
    (act329.build_329, 'ACT.329.Технические правки конституционных законов.docx'),
    (act330.build_330, 'ACT.330.Предел наказания по совокупности.docx'),
    (act331.build_331, 'ACT.331.Битые ссылки и нумерация в кодексах.docx'),
    (act332.build_332, 'ACT.332.Структура Департамента национальной безопасности.docx'),
    (act333.build_333, 'ACT.333.Подчинение региональных правоохранительных органов.docx'),
    (act334.build_334, 'ACT.334.Пороги голосования в Конституционном законе О Сенате.docx'),
    (act335.build_335, 'ACT.335.Состав Правительства.docx'),
    (act336.build_336, 'ACT.336.Еженедельные отчеты Правительства.docx'),
]


def main():
    os.makedirs(OUT, exist_ok=True)
    for fn, name in ACTS:
        p = os.path.join(OUT, name)
        fn(p)
        size = os.path.getsize(p)
        print(f'  OK  {name}  ({size} байт)')


if __name__ == '__main__':
    main()
