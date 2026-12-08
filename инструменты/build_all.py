# -*- coding: utf-8 -*-
"""Сборка пакетов законопроектов.

  python инструменты/build_all.py             # все пакеты по умолчанию
  python инструменты/build_all.py acts_part5  # только указанные
"""
import sys, os, importlib
sys.path.insert(0, 'инструменты')
from docx_kit import build

OUT = 'Законопроекты'
os.makedirs(OUT, exist_ok=True)
DATE_EN = 'DECEMBER 08, 2026'
DATE_RU = '8 декабря 2026 года'
SIGNER = 'Marcus Nomad'

DEFAULT = ['acts_part1', 'acts_part2', 'acts_part3', 'acts_part5']

names = [n for n in sys.argv[1:]] or DEFAULT
total = 0
for name in names:
    mod = importlib.import_module(name)
    for a in mod.ACTS:
        path = os.path.join(OUT, a['file'])
        build(path, a['act'], a['title'], DATE_EN, DATE_RU,
              a['subject'], a['essence'], a['items'], signer=SIGNER,
              procedure=a.get('procedure'))
        print('ok', a['file'])
        total += 1
print('всего:', total)
