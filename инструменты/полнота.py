# -*- coding: utf-8 -*-
"""Проверка полноты аудита: какие документы не разобраны.

Причина появления (08.12.2026): первый проход объявил базу проверенной,
но 9 документов не попали в анализ. `read_base.articles()` ищет заголовки
вида "Статья N", а в уставах нумерация "1.1", "1.2" - статей не находится,
и все правила `анализ.py` для этих документов молчат.

Этот скрипт отвечает на один вопрос: **какие документы парсер не видит**.
Для каждого такого документа он пытается найти пункты `N.M` и главы,
чтобы показать, что содержимое есть и его надо разбирать отдельно.

Запуск из корня репозитория:
    python инструменты/полнота.py
"""
import re, sys
sys.path.insert(0, 'инструменты')
import read_base as rb

CL = re.compile(r'(?m)^\s*(\d+(?:\.\d+){1,2})\.?\s')
CH = re.compile(r'(?mi)^\s*(Глава|ГЛАВА|Раздел|Подраздел)\s*\.?\s*([IVXLCDM]+|\d+)')


def audit():
    idx = rb.build_index()
    total = len(idx)
    seen, blind = [], []
    for k, v in idx.items():
        text = v['text']
        arts = rb.articles(text)
        if arts:
            seen.append((k, len(arts)))
            continue
        clauses = CL.findall(text)
        chapters = CH.findall(text)
        blind.append((k, len(text), len(clauses), len(chapters)))

    print('=' * 78)
    print('ПОЛНОТА АУДИТА')
    print('=' * 78)
    print(f'Всего документов: {total}')
    print(f'Разобрано как "Статья N": {len(seen)}')
    print(f'НЕ разобрано: {len(blind)}')
    print()

    if blind:
        print('Документы, которых парсер не видит:')
        print(f'  {"знаков":>7}  {"пунктов":>8}  {"глав":>5}  документ')
        for k, n, nc, nch in sorted(blind, key=lambda x: -x[1]):
            mark = '  <-- есть пункты, нужен разбор' if nc else ''
            print(f'  {n:7}  {nc:8}  {nch:5}  {k[:60]}{mark}')
        print()
        need = [b for b in blind if b[2] > 0]
        if need:
            print(f'ИТОГ: {len(need)} документ(ов) содержат нумерованные пункты,')
            print('но в анализ не попали. Это дефект методики, а не закона.')
            return 1

    print('ИТОГ: все документы с нумерацией разобраны.')
    return 0


if __name__ == '__main__':
    sys.exit(audit())
