# -*- coding: utf-8 -*-
"""Разбор законодательной базы.

ВАЖНО (исправление ошибки 08.12.2026):
Выгрузка хранит таблицы построчно. Ячейки таблицы разделены символом U+200B
(zero-width space). В поле blocks разделитель у части строк ТЕРЯЕТСЯ, и ячейки
склеиваются: "Глава II. ДоказательстваСтатья 11 Доказательства".
Это дефект ВЫГРУЗКИ, а не закона. Поэтому:
  1) текст собирается из blocks с восстановлением U+200B как разделителя;
  2) признак склейки "словоСтатья" помечается как артефакт выгрузки и
     НИКОГДА не предъявляется как дефект нормы.
"""
import json, re, glob, os

BASE = 'Законодательная база'
ZW = '\u200b'

def _blocks_text(doc):
    """Склеить блоки, восстановив разделители ячеек таблицы."""
    out = []
    for b in doc['posts'][0]['blocks']:
        t = b.get('text', '')
        out.append(t.replace(ZW, '\n'))   # ячейка -> отдельная строка
    return '\n'.join(out)

def load():
    docs = {}
    for p in sorted(glob.glob(os.path.join(BASE, '*.json'))):
        d = json.load(open(p, encoding='utf-8'))
        txt = _blocks_text(d) if d.get('posts') else ''
        docs[os.path.basename(p)[:-5]] = {
            'text': txt,
            'title': d.get('title'),
            'changes': d.get('changes') or [],
            'raw': d,
        }
    return docs

# Склейка ячеек: слово + "Статья N" без знака препинания и пробела
GLUE_RE = re.compile(r'[а-яёА-ЯЁ]\)?\s?Статья\s+\d')

def export_artifacts(text):
    """Строки, где ячейки таблицы склеены - это артефакт выгрузки, НЕ дефект закона."""
    return [ln for ln in text.split('\n') if GLUE_RE.search(ln)]

ART_RE = re.compile(r'(?m)^[ \t]*(Статья\s+([0-9]+(?:\.[0-9]+)*)\b)')

def split_articles(text):
    """[(номер, заголовок, полный текст статьи)] в порядке следования.

    Возвращает ВСЕ вхождения, включая дубли нумерации: именно дубли и есть
    дефект, который надо находить. Для первой статьи с номером есть article().
    """
    starts = [(m.start(), m.group(2)) for m in ART_RE.finditer(text)]
    out = []
    for i, (pos, num) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        chunk = text[pos:end]
        head = chunk.split('\n', 1)[0].strip()
        out.append((num, head, chunk.strip()))
    return out


def duplicates(text):
    """Номера статей, встречающиеся более одного раза [(номер, сколько раз)].

    ВНИМАНИЕ (ловушка 08.12.2026): "Статья 1 - Обязанность предъявления
    документов;" внутри части 2 другой статьи - это НЕ дубль нумерации,
    а перечисление статей другого кодекса. Признак настоящего дубля:
    строка начинается с номера и содержит заголовок нормы ЭТОГО акта,
    а не короткую отсылку через точку с запятой.
    """
    seen = {}
    for n, head, body in split_articles(text):
        if head.rstrip().endswith(';'):
            continue          # перечисление чужой статьи, не дубль
        if len(head) < 25:
            continue          # огрызок-отсылка
        seen[n] = seen.get(n, 0) + 1
    return [(n, c) for n, c in seen.items() if c > 1]

def article(text, num):
    """Текст одной статьи или None."""
    for n, head, body in split_articles(text):
        if n == num:
            return body
    return None

def norm(s):
    return re.sub(r'\s+', ' ', s.replace(ZW, ' ')).strip()

def find(text, pat, width=200):
    """Все вхождения с контекстом."""
    out = []
    for m in re.finditer(pat, text):
        out.append(norm(text[max(0, m.start() - width): m.start() + width]))
    return out
