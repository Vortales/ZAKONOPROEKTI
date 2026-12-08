# -*- coding: utf-8 -*-
"""Разбор законодательной базы: документы, статьи, ссылки."""
import json, re, glob, os

BASE = 'Законодательная база'

def load():
    docs = {}
    for p in sorted(glob.glob(os.path.join(BASE, '*.json'))):
        d = json.load(open(p, encoding='utf-8'))
        txt = d['posts'][0]['text'] if d.get('posts') else ''
        docs[os.path.basename(p)[:-5]] = {'text': txt, 'title': d.get('title'), 'raw': d}
    return docs

ART_RE = re.compile(r'(?m)^[ \t]*(Статья\s+([0-9]+(?:\.[0-9]+)*)\b)', re.M)

def split_articles(text):
    """[(номер, заголовок-строка, полный текст статьи)] в порядке следования."""
    starts = [(m.start(), m.group(2)) for m in ART_RE.finditer(text)]
    out = []
    for i, (pos, num) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        chunk = text[pos:end]
        head = chunk.split('\n', 1)[0].strip()
        out.append((num, head, chunk.strip()))
    return out

def norm(s):
    return re.sub(r'\s+', ' ', s).strip()
