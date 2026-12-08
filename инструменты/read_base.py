# -*- coding: utf-8 -*-
"""Достоверное чтение законодательной базы.

ПРОБЛЕМА ВЫГРУЗКИ (проверено 08.12.2026):
  Выгрузка хранит таблицы построчно. Ячейки в поле blocks местами склеены
  без разделителя ("Глава II. ДоказательстваСтатья 11 Доказательства").
  В поле changes те же строки сохранены с разделителем " | ".
  Поэтому blocks НЕЛЬЗЯ читать как плоский текст: границы ячеек теряются,
  и заголовок главы слипается с заголовком статьи.

РЕШЕНИЕ:
  Для каждой склеенной строки берём версию из changes и восстанавливаем
  разбивку по ячейкам. Остальные строки берём из blocks как есть.
"""
import json, re, glob, os

BASE = 'Законодательная база'
ZW = '\u200b'
SEP = ' | '


def _load(path):
    return json.load(open(path, encoding='utf-8'))


def _cells(changes_text):
    """Ячейки строки из changes. Разделитель - ' | ', пустая колонка - U+200B."""
    s = re.sub(r'^\s*(БЫЛО|СТАЛО)\s*:\s*', '', changes_text)
    parts = [p.strip() for p in s.split(' | ')]
    return [p for p in parts if p and p.replace(ZW, '').strip()]


def _split_glued(glued_line, changes):
    """Разбить склеенную строку на исходные ячейки, используя changes.

    Склейка = несколько ячеек подряд без пробела. Ищем в changes набор
    ячеек, конкатенация которых даёт эту строку.
    """
    target = glued_line.replace(' ', '').replace(ZW, '')
    for c in changes:
        cells = _cells(c)
        if len(cells) < 2:
            continue
        acc = ''
        for i, cell in enumerate(cells):
            acc += cell.replace(' ', '').replace(ZW, '')
            if acc == target:
                return cells[:i + 1]
            if len(acc) >= len(target):
                break
    return None


# Начала смысловых блоков: если они слиплись с концом предыдущего, это склейка ячеек
BLOCK_HEADS = r'(Статья|Глава|ГЛАВА|Раздел|Примечание|Исключение|Наказание|п\.|ч\.)'


def _glued(line):
    """Признак склейки ячеек выгрузки.

    Проявления: "Глава II. ДоказательстваСтатья 11", "...безопасностиПримечание 2:",
    "...зоны для охотыПримечание к исключению:".
    """
    # слово + заголовок статьи без точки/запятой/пробела
    if re.search(r'[а-яё)]\s?Статья\s+\d', line) and not re.search(r'[.!?;:,]\s+Статья\s+\d', line):
        return True
    # слово вплотную к началу смыслового блока: "безопасностиПримечание 2:"
    # отличаем от нормального "безопасности Примечание 2:" по отсутствию пробела
    if re.search(r'[а-яёА-ЯЁ]' + BLOCK_HEADS + r'[\s:]', line) and not re.search(r'\s' + BLOCK_HEADS + r'[\s:]', line.split(BLOCK_HEADS)[0][-1:] + BLOCK_HEADS):
        # дополнительная защита: ищем именно "букваБлок" без пробела перед блоком
        if re.search(r'[а-яёА-ЯЁ](Статья|Глава|ГЛАВА|Раздел|Примечание|Исключение|Наказание)', line):
            return True
    return False


def build_index():
    """{ключ: {'title':..., 'text':..., 'articles':..., 'glued':[...], 'changes':[...]}}"""
    out = {}
    for path in sorted(glob.glob(os.path.join(BASE, '*.json'))):
        j = _load(path)
        key = os.path.basename(path)[:-5]
        posts = j.get('posts') or []
        blocks = [b.get('text', '') for b in posts[0]['blocks']] if posts else []
        changes = j.get('changes') or []

        lines, glued = [], []
        for b in blocks:
            raw = b.replace(ZW, '\n')
            for ln in raw.split('\n'):
                if _glued(ln):
                    cells = _split_glued(ln, changes)
                    if cells:
                        lines.extend(cells)
                        glued.append(('ВОССТАНОВЛЕНО', ln, cells))
                    else:
                        glued.append(('НЕ НАЙДЕНО В CHANGES', ln))
                        lines.append(ln)
                else:
                    lines.append(ln)

        # ДЕФЕКТ ВЫГРУЗКИ: часть документов пришла ОДНОЙ строкой без переводов.
        # Пример: устав Офиса Генерального прокурора - 20 тыс. знаков в одной строке.
        # Восстанавливаем переходы перед структурными маркерами, иначе статьи не находятся.
        if lines and max(len(x) for x in lines) > 1500:
            exploded = []
            for ln in lines:
                if len(ln) <= 1500:
                    exploded.append(ln)
                    continue
                pieces = re.split(
                    r'(?=(?:ГЛАВА\s+\d+|Статья\s+\d+(?:\.\d+)*\.?\s|Раздел\s+[IVXL]+))',
                    ln)
                exploded.extend([x for x in pieces if x.strip()])
            lines = exploded

        text = '\n'.join(lines)
        out[key] = {
            'title': j.get('title'),
            'text': text,
            'raw_blocks': '\n'.join(blocks),
            'glued': glued,
            'changes': changes,
            'path': path,
        }
    return out


# Заголовок статьи. Отсекаем перечисления чужих статей внутри текста:
# "Статья 1 — Обязанность предъявления документов;" - это ссылка на ДК,
# а не статья закона о ФБР. Признак: заголовок короткий и кончается на ";".
ART_RE = re.compile(r'(?m)^[ \t]*(Статья\s+([0-9]+(?:\.[0-9]+)*)\b)')
CHAP_RE = re.compile(r'(?mi)^[ \t]*(Раздел|Глава|ГЛАВА|Подраздел)\s+([IVXLCDM]+|\d+)\b\.?\s*(.*)$')


def articles(text):
    """[(номер, заголовок, полный текст статьи)] в порядке следования."""
    starts = []
    for m in ART_RE.finditer(text):
        head = text[m.start():].split('\n', 1)[0].strip()
        # отсылка к чужой статье: "Статья 1 — Обязанность...;" или "Статья 2 - Обязанность...;"
        if head.rstrip().endswith(';') and len(head) < 90:
            continue
        starts.append((m.start(), m.group(2)))
    out = []
    for i, (pos, num) in enumerate(starts):
        end = starts[i + 1][0] if i + 1 < len(starts) else len(text)
        chunk = text[pos:end]
        head = chunk.split('\n', 1)[0].strip()
        out.append((num, head, chunk.strip()))
    return out


def article(text, num, occurrence=0):
    same = [b for n, h, b in articles(text) if n == num]
    if occurrence >= len(same):
        return None
    return same[occurrence]


def chapters(text):
    """[(подпись, начало, конец)] по строкам-заголовкам."""
    marks = [(m.start(), m.group(0).strip()) for m in CHAP_RE.finditer(text)]
    out = []
    for i, (pos, label) in enumerate(marks):
        end = marks[i + 1][0] if i + 1 < len(marks) else len(text)
        out.append((label, pos, end))
    return out


def norm(s):
    return re.sub(r'\s+', ' ', s.replace(ZW, ' ')).strip()
