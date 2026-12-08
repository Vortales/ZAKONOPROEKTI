# -*- coding: utf-8 -*-
import sys, os, importlib
sys.path.insert(0, 'инструменты')
from docx_kit import build

OUT = 'Законопроекты'
os.makedirs(OUT, exist_ok=True)
DATE_EN = 'DECEMBER 08, 2026'
DATE_RU = '8 декабря 2026 года'
SIGNER = 'Marcus Nomad'

names = [n for n in sys.argv[1:]] or ['acts_part1', 'acts_part2', 'acts_part3']
total = 0
for name in names:
    mod = importlib.import_module(name)
    for a in mod.ACTS:
        path = os.path.join(OUT, a['file'])
        build(path, a['act'], a['title'], DATE_EN, DATE_RU,
              a['subject'], a['essence'], a['rows'], a['explanation'], signer=SIGNER)
        print('ok', a['file'])
        total += 1
print('всего:', total)
