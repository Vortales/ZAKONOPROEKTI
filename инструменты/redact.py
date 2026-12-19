# -*- coding: utf-8 -*-
"""Сборка правок с полной дословной цитатой статьи из базы.

Правило владельца (п. 2): цитировать статью целиком, все части и пункты,
без сокращений. Поэтому левая колонка берётся из JSON дословно, а меняется
только указанный фрагмент: подсвечено ровно то, что меняется.
"""
import base

_D = None


def docs():
    global _D
    if _D is None:
        _D = base.load()
    return _D


def find_doc(part):
    for k in docs():
        if part in k:
            return k
    raise KeyError(part)


def article_text(part, num, occurrence=0):
    """Текст статьи. occurrence - какое вхождение брать, если номер повторяется."""
    k = find_doc(part)
    same = [body for n, head, body in base.split_articles(docs()[k]['text']) if n == num]
    if not same:
        raise KeyError(f'нет статьи {num} в {k}')
    if occurrence >= len(same):
        raise KeyError(f'в {k} только {len(same)} статей с номером {num}')
    return same[occurrence]


def _segments_split(text, old):
    """Разбить на чередование [текст, old, текст, old, ...] с подсветкой old."""
    out, pos, n = [], 0, 0
    while True:
        i = text.find(old, pos)
        if i < 0:
            if pos < len(text):
                out.append(text[pos:])
            break
        if i > pos:
            out.append(text[pos:i])
        out.append((old, 'red'))
        n += 1
        pos = i + len(old)
    if n == 0:
        raise ValueError(f'фрагмент не найден: {old!r}')
    return out, n


def edit(part, num, old, new, note, *, context=None, all_occurrences=False, occurrence=0):
    """Одна правка. Подсвечивается ровно изменённый фрагмент, статья цитируется целиком."""
    full = article_text(part, num, occurrence)

    if all_occurrences:
        segs, n = _segments_split(full, old)
        left = [segs]
        right = [[(s, 'green') if isinstance(s, tuple) else s for s in segs]]
        return {'left': left, 'right': right, 'note': note}

    if context:
        ci = full.find(context)
        if ci < 0:
            raise ValueError(f'контекст не найден: {context!r}')
        oi = full.find(old, ci)
        if oi < 0:
            raise ValueError(f'в контексте нет фрагмента: {old!r}')
        left = [full[:oi], (old, 'red'), full[oi + len(old):]]
        right = [full[:oi], (new, 'green'), full[oi + len(old):]]
        return {'left': [left], 'right': [right], 'note': note}

    segs, n = _segments_split(full, old)
    if n > 1:
        raise ValueError(f'фрагмент встречается {n} раз в статье {num} - укажите context')
    left = [segs]
    right = [[(new, 'green') if isinstance(s, tuple) else s for s in segs]]
    return {'left': left, 'right': right, 'note': note}


def whole(part, num, new_body, note):
    """Замена статьи целиком: старая редакция красным, новая зелёным."""
    old = article_text(part, num)
    return {'left': [[(old, 'red')]], 'right': [[(new_body, 'green')]], 'note': note}


def insert(part, after_num, new_body, note):
    """Новая статья вставляется ПОСЛЕ after_num.

    Слева - действующий текст статьи-соседа и следующая за ней статья (место разрыва).
    Справа - та же статья-сосед, затем новая норма зелёным, затем следующая статья.
    Так видно, что между 27 и 29 появляется 28.
    """
    k = find_doc(part)
    arts = base.split_articles(docs()[k]['text'])
    idx = next((i for i, (n, h, b) in enumerate(arts) if n == after_num), None)
    if idx is None:
        raise KeyError(f'нет статьи {after_num} в {k}')
    cur = arts[idx][2]
    nxt = arts[idx + 1][2] if idx + 1 < len(arts) else ''
    left = [[(cur, 'red')] if not nxt else [(cur, 'red'), '\n\n', (nxt, 'red')]]
    right = [[cur, (new_body, 'green')] if not nxt else [cur, '\n\n', (new_body, 'green'), '\n\n', nxt]]
    return {'left': left, 'right': right, 'note': note}
