# -*- coding: utf-8 -*-
"""Пересборка партий ACT.327-350 одной командой.

Запускать из корня репозитория:
    python инструменты/build_327.py
"""
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))

import act327
import act328
import act329
# act330 отозван 08.12.2026 (работа над ошибками) - см. docstring act330.py
import act331
import act332
import act333
import act334
import act335
import act336
import act337
import act338
import act339
import act340
import act341
import act342
import act343
import act344
import act345
import act346
import act347
import act348
import act349
import act350
import act351
import act352
import act353
import act354
import act355
import act356

OUT = 'Законопроекты'

ACTS = [
    (act327.build_327, 'ACT.327.Часть 6 статьи 80 Конституции.docx'),
    (act328.build_328, 'ACT.328.Право законодательной инициативы.docx'),
    (act329.build_329, 'ACT.329.Технические правки конституционных законов.docx'),
    (act331.build_331, 'ACT.331.Битые ссылки и нумерация в кодексах.docx'),
    (act332.build_332, 'ACT.332.Структура Департамента национальной безопасности.docx'),
    (act333.build_333, 'ACT.333.Подчинение региональных правоохранительных органов.docx'),
    (act334.build_334, 'ACT.334.Пороги голосования в Конституционном законе О Сенате.docx'),
    (act335.build_335, 'ACT.335.Состав Правительства.docx'),
    (act336.build_336, 'ACT.336.Еженедельные отчеты Правительства.docx'),
    (act337.build_337, 'ACT.337.Авторизация ордеров без Губернатора.docx'),
    (act338.build_338, 'ACT.338.Порядок введения чрезвычайного и военного положения.docx'),
    (act339.build_339, 'ACT.339.Обыск только по ордеру.docx'),
    (act340.build_340, 'ACT.340.Единый термин ордера в законе о неприкосновенности.docx'),
    (act341.build_341, 'ACT.341.Ответственность по решению суда.docx'),
    (act342.build_342, 'ACT.342.Территории по Конституции.docx'),
    (act343.build_343, 'ACT.343.Аннулирование водительской лицензии по решению суда.docx'),
    (act344.build_344, 'ACT.344.Лицензия на оружие по решению суда.docx'),
    (act345.build_345, 'ACT.345.Охотничьи лицензии по решению суда.docx'),
    (act346.build_346, 'ACT.346.Аннулирование лицензии адвоката по решению суда.docx'),
    (act347.build_347, 'ACT.347.Технический пакет названия и битая ссылка.docx'),
    (act348.build_348, 'ACT.348.Нумерация статьи 16 КЗ О судебной системе.docx'),
    (act349.build_349, 'ACT.349.Ордер AS в статье 78 ПК.docx'),
    (act350.build_350, 'ACT.350.Сан-Андреас в статье 75 Конституции.docx'),
    (act351.build_351, 'ACT.351.Проверка закона только Конституционным судом.docx'),
    (act352.build_352, 'ACT.352.Подавление сопротивления в законном порядке.docx'),
    (act353.build_353, 'ACT.353.Сведения адвокату по запросу.docx'),
    (act354.build_354, 'ACT.354.Дисциплинарная ответственность за одно деяние.docx'),
    (act355.build_355, 'ACT.355.Пресечение вмешательства в зале суда.docx'),
    (act356.build_356, 'ACT.356.Судебная система по жалобе 110.docx'),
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
