# -*- coding: utf-8 -*-
"""Комплексный анализ законодательной базы.

Каждый документ проверяется по набору правил. Находки складываются в отчёт
с точным адресом: документ -> статья/пункт -> цитата.

ВАЖНО: скрипт только ПРЕДЛАГАЕТ. Каждая находка перед включением в законопроект
проверяется вручную по исходному тексту (правила репозитория, раздел 8).
"""
import re, sys
sys.path.insert(0, 'инструменты')
import read_base as rb

SEV = {'critical': 0, 'major': 1, 'minor': 2, 'info': 3}


class Finding:
    def __init__(self, doc, where, kind, text, severity='minor', detail=''):
        self.doc = doc
        self.where = where
        self.kind = kind
        self.text = text
        self.severity = severity
        self.detail = detail

    def __repr__(self):
        return f'[{self.severity}] {self.doc} | {self.where} | {self.kind} | {self.text[:100]}'


# ─────────────────────────── правила ───────────────────────────

DASH = re.compile(r'[\u2014\u2013\u2012\u2015]')

def check_dashes(doc, text):
    out = []
    for m in DASH.finditer(text):
        ctx = rb.norm(text[max(0, m.start() - 60): m.start() + 60])
        out.append(Finding(doc, '', 'длинное тире', ctx, 'minor'))
    return out


TYPO_PATTERNS = [
    (r'\b(\S+)\s+\1\b', 'повтор слова', 'major'),
    (r',\s*,', 'двойная запятая', 'minor'),
    (r'\s+[.!?](?=\s|$)', 'пробел перед знаком', 'minor'),
    (r'\bв\s+размере\s+в\s+размере\b', 'повтор предлога', 'major'),
    (r'\bвправе\s+вправе\b', 'повтор слова', 'major'),
    (r'[Сс]ан-[Аа]дреас', 'опечатка в названии штата', 'major'),
    (r'\bкласc\b', 'латиница внутри слова', 'minor'),
    (r'\u2011', 'неразрывный дефис', 'minor'),
    (r'\bПроцессуальный\s+Кодексом\b', 'неверный падеж', 'major'),
    (r'статьей\s+ст\.', 'дублирование слова "статья"', 'major'),
]

def check_typos(doc, text):
    out = []
    for pat, label, sev in TYPO_PATTERNS:
        for m in re.finditer(pat, text):
            ctx = rb.norm(text[max(0, m.start() - 70): m.start() + 70])
            out.append(Finding(doc, '', label, ctx, sev))
    return out


def check_numbering(doc, text):
    """Пропуски и дубли номеров статей."""
    out = []
    arts = rb.articles(text)
    nums = [a[0] for a in arts]
    seen = {}
    for n in nums:
        seen[n] = seen.get(n, 0) + 1
    for n, c in seen.items():
        if c > 1:
            out.append(Finding(doc, f'статья {n}', 'дубль номера статьи',
                               f'встречается {c} раз(а)', 'major'))
    simple = [int(n) for n in nums if n.isdigit()]
    for i in range(len(simple) - 1):
        gap = simple[i + 1] - simple[i]
        if 1 < gap < 20:
            missing = [str(x) for x in range(simple[i] + 1, simple[i + 1])]
            out.append(Finding(doc, f'между статьёй {simple[i]} и {simple[i+1]}',
                               'пропуск номеров статей', ','.join(missing), 'major'))
    return out


def check_chapters(doc, text):
    """Дыры и дубли в нумерации глав."""
    out = []
    ROM = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10,
           'XI':11,'XII':12,'XIII':13,'XIV':14,'XV':15,'XVI':16,'XVII':17,'XVIII':18,
           'XIX':19,'XX':20,'XXI':21,'XXII':22,'XXIII':23,'XXIV':24,'XXV':25}
    labels = [c[0] for c in rb.chapters(text)]
    nums = []
    for lb in labels:
        m = re.match(r'(?i)(Глава|ГЛАВА)\s+([IVXLCDM]+|\d+)', lb)
        if m:
            v = m.group(2)
            nums.append(ROM.get(v.upper(), int(v) if v.isdigit() else None))
    nums = [n for n in nums if n]
    # Оглавление: несколько заголовков подряд без текста между ними.
    # Такие повторы - не дефект, это перечень глав.
    if len(nums) > 6:
        first_run = nums[:min(len(nums), 40)]
        if first_run == sorted(first_run) and len(set(first_run)) == len(first_run):
            # отбрасываем первое прохождение (оглавление)
            cut = len(first_run)
            nums = nums[cut:]
    seen = {}
    for n in nums:
        seen[n] = seen.get(n, 0) + 1
    for n, c in seen.items():
        if c > 1:
            out.append(Finding(doc, f'глава {n}', 'дубль номера главы', f'{c} раза', 'major'))
    for i in range(len(nums) - 1):
        if nums[i + 1] - nums[i] > 1:
            out.append(Finding(doc, f'между главой {nums[i]} и {nums[i+1]}',
                               'пропуск номеров глав', '', 'major'))
    return out


def check_quotes(doc, text):
    """Проверка кавычек.

    Скобки НЕ проверяются автоматически: в базе списки оформлены то как "а)",
    то как "а" без скобки, а также встречаются смайлы и обозначения рангов.
    Любая автопроверка баланса скобок даёт десятки ложных срабатываний.
    Скобки проверяются вручную при чтении статьи.
    """
    out = []
    for ch_open, ch_close, label in [('«', '»', '«»')]:
        if text.count(ch_open) != text.count(ch_close):
            out.append(Finding(doc, '', f'непарные кавычки {label}',
                               f'открыто {text.count(ch_open)}, закрыто {text.count(ch_close)}',
                               'minor'))
    return out


def check_urls(doc, text):
    out = []
    for m in re.finditer(r'https?://\S+', text):
        ctx = rb.norm(text[max(0, m.start() - 90): m.start() + 90])
        out.append(Finding(doc, '', 'внешняя ссылка в тексте нормы', ctx, 'major'))
    return out


def check_empty_norms(doc, text):
    """Статья без нормы.

    Учитываем, что часть статей набрана ОДНОЙ строкой: "Статья 3. Текст нормы."
    Поэтому пустой считается только статья, где после заголовка нет ни текста
    в той же строке, ни последующих строк.
    """
    out = []
    for n, head, body in rb.articles(text):
        # отрезаем "Статья N" от строки заголовка
        after_num = re.sub(r'^Статья\s+[\d.]+\s*', '', head).strip()
        rows = body.split('\n')
        tail = '\n'.join(rows[1:]).strip()
        content = (after_num + ' ' + tail).strip()
        # заголовок без точки в конце - типичный признак, что это только название
        if len(content) < 12:
            out.append(Finding(doc, f'статья {n}', 'статья без содержания', head[:90], 'major'))
    return out


def check_duplicate_titles(doc, text):
    """Одинаковые заголовки у разных статей."""
    out = []
    seen = {}
    for n, head, body in rb.articles(text):
        h = re.sub(r'^Статья\s+[\d.]+', '', head).strip().lower()
        h = re.sub(r'[^\wа-яё ]', '', h).strip()
        if len(h) < 5:
            continue
        seen.setdefault(h, []).append(n)
    for h, ns in seen.items():
        if len(ns) > 1:
            out.append(Finding(doc, 'статьи ' + ','.join(ns), 'совпадающие заголовки', h, 'minor'))
    return out


CROSS = {
    'УК': 'Уголовный Кодекс',
    'АК': 'Административный кодекс',
    'ДК': 'Дорожный кодекс',
    'ГК': 'Гражданский кодекс',
    'ТК': 'Трудовой кодекс',
    'ПК': 'Процессуальный кодекс',
    'КоАП': 'Административный кодекс',
}

def check_crossrefs(idx):
    """Ссылки 'статья N <Кодекс>': существует ли такая статья."""
    out = []
    for k, v in idx.items():
        text = v['text']
        for m in re.finditer(
                r'(?:стать[яеию]|ст\.)\s*(\d+(?:\.\d+)*)\s*(УК|АК|ДК|ГК|ТК|ПК|КоАП)\b', text):
            num, code = m.group(1), m.group(2)
            target_key = next((x for x in idx if CROSS[code] in x), None)
            if not target_key:
                continue
            have = {a[0] for a in rb.articles(idx[target_key]['text'])}
            if num not in have:
                ctx = rb.norm(text[max(0, m.start() - 110): m.start() + 110])
                out.append(Finding(k, f'ст.{num} {code}', 'битая ссылка на статью', ctx, 'critical'))
    return out


def check_crossrefs_full(idx):
    """Ссылки 'статья N <полное название кодекса>'."""
    out = []
    NAMES = [
        (r'Уголовн\w+\s+кодекс\w*', 'Уголовный Кодекс', 'УК'),
        (r'Административн\w+\s+кодекс\w*', 'Административный кодекс', 'АК'),
        (r'Дорожн\w+\s+кодекс\w*', 'Дорожный кодекс', 'ДК'),
        (r'Гражданск\w+\s+кодекс\w*', 'Гражданский кодекс', 'ГК'),
        (r'Трудов\w+\s+кодекс\w*', 'Трудовой кодекс', 'ТК'),
        (r'Процессуальн\w+\s+кодекс\w*', 'Процессуальный кодекс', 'ПК'),
    ]
    for k, v in idx.items():
        text = v['text']
        for pat, name, short in NAMES:
            for m in re.finditer(r'(?:стать[яеию]|ст\.)\s*(\d+(?:\.\d+)*)\s+' + pat, text, re.I):
                num = m.group(1)
                target_key = next((x for x in idx if name in x), None)
                if not target_key:
                    continue
                have = {a[0] for a in rb.articles(idx[target_key]['text'])}
                if num not in have:
                    ctx = rb.norm(text[max(0, m.start() - 110): m.start() + 110])
                    out.append(Finding(k, f'ст.{num} {short}', 'битая ссылка на статью',
                                       ctx, 'critical'))
    return out


def check_chapter_refs(idx):
    """Ссылки 'глава N' - существует ли такая глава."""
    out = []
    ROM = {'I':1,'II':2,'III':3,'IV':4,'V':5,'VI':6,'VII':7,'VIII':8,'IX':9,'X':10,
           'XI':11,'XII':12,'XIII':13,'XIV':14,'XV':15,'XVI':16,'XVII':17,'XVIII':18,
           'XIX':19,'XX':20}
    for k, v in idx.items():
        text = v['text']
        if not rb.articles(text):
            continue
        have = set()
        for lb, _, _ in rb.chapters(text):
            m = re.match(r'(?i)(Глава|ГЛАВА)\s+([IVXLCDM]+|\d+)', lb)
            if m:
                have.add(ROM.get(m.group(2).upper()) if not m.group(2).isdigit() else int(m.group(2)))
        for m in re.finditer(r'(?:гл\.|глав[аеуыой]+)\s*\.?\s*(\d+|[IVXLCDM]+)\b', text):
            tok = m.group(1)
            n = int(tok) if tok.isdigit() else ROM.get(tok.upper())
            if n and n not in have:
                ctx = rb.norm(text[max(0, m.start() - 110): m.start() + 110])
                out.append(Finding(k, f'глава {tok}', 'ссылка на несуществующую главу',
                                   ctx, 'critical'))
    return out


def check_parts(idx):
    """Ссылки 'часть N статьи M' - есть ли такая часть в статье."""
    out = []
    for k, v in idx.items():
        text = v['text']
        for m in re.finditer(r'част\w+\s+(\d+)\s+статьи\s+(\d+(?:\.\d+)*)', text, re.I):
            part, art = int(m.group(1)), m.group(2)
            body = rb.article(text, art)
            if not body:
                continue
            have = [int(x) for x in re.findall(r'(?m)^\s*ч\.\s*(\d+)', body)]
            if not have:
                have = [int(x) for x in re.findall(r'ч\.\s*(\d+)', body)]
            if have and part not in have:
                ctx = rb.norm(text[max(0, m.start() - 110): m.start() + 110])
                out.append(Finding(k, f'ч.{part} ст.{art}',
                                   'ссылка на несуществующую часть', ctx, 'critical'))
    return out


def check_latin(doc, text):
    """Латинские буквы внутри русских слов."""
    out = []
    for m in re.finditer(r'[а-яё]+[a-zA-Z]+|[a-zA-Z]+[а-яё]+', text):
        w = m.group(0)
        if len(w) < 4:
            continue
        ctx = rb.norm(text[max(0, m.start() - 60): m.start() + 60])
        out.append(Finding(doc, '', 'латиница внутри русского слова', ctx, 'minor'))
    return out


def run(idx=None):
    if idx is None:
        idx = rb.build_index()
    findings = []
    for k, v in idx.items():
        text = v['text']
        findings += check_dashes(k, text)
        findings += check_typos(k, text)
        findings += check_numbering(k, text)
        findings += check_chapters(k, text)
        findings += check_quotes(k, text)
        findings += check_urls(k, text)
        findings += check_empty_norms(k, text)
        findings += check_duplicate_titles(k, text)
        findings += check_latin(k, text)
    findings += check_crossrefs(idx)
    findings += check_crossrefs_full(idx)
    findings += check_chapter_refs(idx)
    findings += check_parts(idx)
    return findings


def report(findings, path='анализ_отчёт.txt'):
    by_sev = {}
    for f in findings:
        by_sev.setdefault(f.severity, []).append(f)
    lines = []
    lines.append('=' * 100)
    lines.append('КОМПЛЕКСНЫЙ АНАЛИЗ ЗАКОНОДАТЕЛЬНОЙ БАЗЫ')
    lines.append('=' * 100)
    for sev in ['critical', 'major', 'minor', 'info']:
        items = by_sev.get(sev, [])
        lines.append(f'\n{"="*100}\n{sev.upper()} — {len(items)}\n{"="*100}')
        by_kind = {}
        for f in items:
            by_kind.setdefault(f.kind, []).append(f)
        for kind, fs in sorted(by_kind.items(), key=lambda x: -len(x[1])):
            lines.append(f'\n─── {kind} ({len(fs)}) ───')
            for f in fs[:400]:
                lines.append(f'  {f.doc[:44]:46} | {f.where[:26]:28} | {f.text[:150]}')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    return by_sev
