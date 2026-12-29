# -*- coding: utf-8 -*-
"""Чтение новой законодательной базы (НЗБ) из папки «Законодательная база/».

Формат основного документа `clean_Законодательная база.docx`:
  - акты идут подряд, каждый обёрнут строками `{` и `}`;
  - заголовок акта стоит перед строкой со ссылкой на форум (`https://...`);
  - разметка: `=== ГЛАВА N ===`, `=== СТАТЬЯ N ===`, `=== ч. N ===`, `=== ПРИМЕЧАНИЕ ===`.
Части и примечания входят в текст своей статьи.

Использование (из корня репозитория):
    python инструменты/nzb_read.py                  # список актов
    python инструменты/nzb_read.py "Уголовный Кодекс" 4   # статья 4 акта
"""
import re
import sys
import os

from docx import Document

BASE_DIR = 'Законодательная база'
MAIN = 'clean_Законодательная база.docx'
MARK = re.compile(r'^===\s*(ГЛАВА|СТАТЬЯ|ч\.|ПРИМЕЧАНИЕ)\s*([^=]*?)\s*===\s*(.*)$')


def main_lines(path=None):
    path = path or os.path.join(BASE_DIR, MAIN)
    paras = [p.text for p in Document(path).paragraphs]
    start = next(i for i, p in enumerate(paras) if p.startswith('Далее правила проекта и нормативная база'))
    return paras[start + 1:]


def load_acts(path=None):
    L = main_lines(path)
    acts = []
    for i, l in enumerate(L):
        if l.startswith('https://') and i > 0:
            j = i - 1
            while j > 0 and not L[j].strip():
                j -= 1
            acts.append({'title': L[j].strip(), 'url': l.strip(), 'start': j})
    for k, a in enumerate(acts):
        end = acts[k + 1]['start'] if k + 1 < len(acts) else len(L)
        a['lines'] = L[a['start']:end]
    return acts


def articles(act):
    """Статьи акта: [{kind, num, text}]. Части и примечания - внутри текста статьи."""
    out, cur = [], None
    for l in act['lines']:
        s = l.strip()
        m = MARK.match(s)
        if m:
            kind, num, rest = m.group(1), m.group(2).strip(), m.group(3)
            if kind in ('СТАТЬЯ', 'ГЛАВА'):
                if cur:
                    out.append(cur)
                cur = {'kind': kind, 'num': num, 'text': [rest] if rest else []}
            else:
                if cur is None:
                    cur = {'kind': 'ПРЕАМБУЛА', 'num': '', 'text': []}
                cur['text'].append(('=== %s %s ===' % (kind, num)) + (' ' + rest if rest else ''))
        elif cur is not None and s:
            cur['text'].append(s)
    if cur:
        out.append(cur)
    for a in out:
        a['text'] = '\n'.join(a['text'])
    return out


def find_act(needle, acts=None):
    acts = acts or load_acts()
    hits = [a for a in acts if needle in a['title']]
    if not hits:
        raise KeyError(f'нет акта: {needle}')
    return hits[0]


def article(needle, num):
    a = find_act(needle)
    hit = [x for x in articles(a) if x['kind'] == 'СТАТЬЯ' and x['num'] == num]
    if not hit:
        raise KeyError(f'в «{a["title"]}» нет статьи {num}')
    return hit[0]['text']


if __name__ == '__main__':
    if len(sys.argv) == 1:
        for n, a in enumerate(load_acts(), 1):
            print(f'{n:2}. {a["title"]}')
    else:
        print(article(sys.argv[1], sys.argv[2]))
