# -*- coding: utf-8 -*-
"""Аудит законодательной базы штата Сан-Андреас.

Проверяет: ссылки на несуществующие статьи, дубли статей, пробелы в нумерации,
терминологический разнобой, типовые орфографические ошибки, технический мусор.
Результат — отчёт в .work/аудит.json и сводка в stdout.
"""
import json, re, glob, os, collections, sys

BASE = 'Законодательная база'

def norm(s):
    return re.sub(r'\s+', ' ', s).strip()

docs = {}
for p in sorted(glob.glob(os.path.join(BASE, '*.json'))):
    d = json.load(open(p, encoding='utf-8'))
    txt = d['posts'][0]['text'] if d.get('posts') else ''
    docs[os.path.basename(p)[:-5]] = {'text': txt, 'title': d.get('title'), 'meta': d}

# индексы статей
def article_map(text):
    """Возвращает {номер: текст статьи} и порядок."""
    out, order = {}, []
    for m in re.finditer(r'(?m)^[ \t]*(Статья\s+([0-9]+(?:\.[0-9]+)*)[^\n]*)\n?(.*?)(?=^[ \t]*Статья\s+[0-9]|\Z)', text, re.S):
        num = m.group(2)
        out.setdefault(num, []).append((m.group(1).strip(), norm(m.group(3))))
        order.append(num)
    return out, order

AM = {}
for k, v in docs.items():
    AM[k] = article_map(v['text'])

report = {'ссылки': [], 'дубли': [], 'пробелы': [], 'термины': [], 'орфография': [], 'мусор': []}

# ---------- 1. Ссылки на статьи внутри документов ----------
CITES = [
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Административн\w+\s+кодекс\w*)', 'Административный кодекс штата Сан-Андреас'),
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Уголовн\w+\s+[Кк]одекс\w*)', 'Уголовный Кодекс штата Сан-Андреас'),
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Процессуальн\w+\s+[Кк]одекс\w*)', 'Процессуальный кодекс штата Сан-Андреас'),
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Дорожн\w+\s+[Кк]одекс\w*)', 'Дорожный кодекс штата Сан-Андреас'),
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Трудов\w+\s+[Кк]одекс\w*)', 'Трудовой кодекс штата Сан-Андреас'),
    (r'стать[яеию]\s+([0-9]+(?:\.[0-9]+)*)\s+(?:настоящего\s+)?(Гражданск\w+\s+[Кк]одекс\w*)', 'Гражданский кодекс штата Сан-Андреас'),
]
for src, v in docs.items():
    t = v['text']
    for pat, target in CITES:
        for m in re.finditer(pat, t, re.I):
            num = m.group(1)
            if target in AM and num not in AM[target]:
                report['ссылки'].append({'документ': src, 'цитата': norm(m.group(0)), 'цель': target, 'статья': num})

# ---------- 2. Дубли статей ----------
for k, amap in AM.items():
    for num, lst in amap[0].items():
        if len(lst) > 1:
            report['дубли'].append({'документ': k, 'статья': num, 'вхождений': len(lst),
                                    'заголовки': [x[0][:140] for x in lst]})

# ---------- 3. Пробелы нумерации ----------
for k, _, order in [(k, v, AM[k][1]) for k, v in docs.items()]:
    ints = sorted({int(n) for n in order if '.' not in n})
    gaps = [str(i) for i in range(1, max(ints) + 1) if i not in ints] if ints else []
    if gaps:
        report['пробелы'].append({'документ': k, 'пропущены': gaps})

# ---------- 4. Терминология ----------
VARIANTS = ['San-Andreas', 'Сан-Андреас', 'San Andreas', 'Сан Андреас', 'San-Andreas', 'Los-Santos', 'Лос-Сантос']
term_stat = collections.Counter()
for src, v in docs.items():
    for var in VARIANTS:
        cnt = len(re.findall(re.escape(var), v['text']))
        if cnt:
            term_stat[var] += cnt
report['термины'] = dict(term_stat)

# ---------- 5. Орфографические маркеры ----------
ORTHO = {
    r'\bв течении\b': 'в течение (о времени)',
    r'\bв течение\b(?=\s+(?:закона|срока|дня|дней|времени))': 'проверить: в течение/в течении',
    r'\bне смотря на\b': 'несмотря на',
    r'\bвообщем\b': 'в общем',
    r'\bпо этому\b(?=,)': 'поэтому',
    r'\bтак же\b(?=\s+(?:как|и))': 'так же / также — проверить',
    r'\bпричем\b': 'при чём / причём',
    r'\bотсуствие\b': 'отсутствие',
    r'\bприйдется\b': 'придётся',
    r'\bбудующ\w+': 'будущий',
    r'\bучавств\w+': 'участие',
    r'\bзаключаеться\b': 'заключается',
    r'\bявиться\b(?=\s+в\s+мэрию)': 'явиться — повелительное: явиться (ок)',
    r'  +': 'двойные пробелы',
    r'\t': 'табуляция',
    r'[a-zA-ZА-Яа-я]\s*,\s*(?=[а-я])': 'запятая перед союзом/придаточным — проверить',
}
for src, v in docs.items():
    t = v['text']
    for pat, label in ORTHO.items():
        if pat == r'[a-zA-ZА-Яа-я]\s*,\s*(?=[а-я])':
            continue
        for m in re.finditer(pat, t, re.I):
            s = max(0, m.start() - 60)
            report['орфография'].append({'документ': src, 'правило': label, 'фрагмент': norm(t[s:m.end() + 60])})

# ---------- 6. Технический мусор ----------
JUNK = [r'[a-zA-Zа-яА-Я]{1,3}\s*[a-zA-Zа-яА-Я]{1,4}\s+[A-Za-z]{2,6}\s+[A-Za-zа-я]{2,6}\s*$',
        r'\b\d+\]\s*\(\d+', r'\b[Il1|]{1,2}\s*[a-zA-Z]{1,3}\s+[a-zA-Z]{1,4}\b']
for src, v in docs.items():
    for line in v['text'].split('\n'):
        if re.search(r'[a-zA-Z]{2,}\s+[a-zA-Z]{2,}\s+[a-zA-Z]{2,}', line) and not re.search(r'[А-Яа-я]{3,}', line):
            report['мусор'].append({'документ': src, 'строка': line.strip()[:160]})

json.dump(report, open('.work/аудит.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

print('=== ССЫЛКИ НА НЕСУЩЕСТВУЮЩИЕ СТАТЬИ ===', len(report['ссылки']))
seen = set()
for r in report['ссылки']:
    key = (r['документ'], r['цель'], r['статья'])
    if key in seen: continue
    seen.add(key)
    print(f"  {r['документ'][:60]:60s} -> {r['цель'][:40]} ст. {r['статья']}  ({r['цитата'][:50]})")
print()
print('=== ДУБЛИ СТАТЕЙ ===', len(report['дубли']))
for r in report['дубли'][:20]:
    print(f"  {r['документ'][:60]:60s} ст. {r['статья']}: {r['вхождений']}")
print()
print('=== ПРОБЕЛЫ НУМЕРАЦИИ ===', len(report['пробелы']))
for r in report['пробелы'][:20]:
    print(f"  {r['документ'][:60]:60s} нет статей: {','.join(r['пропущены'][:20])}")
print()
print('=== ТЕРМИНЫ ===', report['термины'])
print()
print('=== ОРФОГРАФИЯ (топ правил) ===')
c = collections.Counter(r['правило'] for r in report['орфография'])
for k, v in c.most_common(15):
    print(f"  {v:4d}  {k}")
