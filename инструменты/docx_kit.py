# -*- coding: utf-8 -*-
"""Генератор законопроектов в формате образца ACT.260.

Требования владельца (08.12.2026):
  1) НИКОГДА не использовать символ "—" (длинное тире). Только "-".
  2) Цитировать статью ПОЛНОСТЬЮ: все части и пункты, без "…".
  3) Каждая правка сопровождается СВОИМ пояснением прямо под ней
     (таблица закрывается -> пояснение -> следующая таблица).
"""
import re
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

RED = 'F4CCCC'
GREEN = 'D9EAD3'
TXT = RGBColor(0x33, 0x33, 0x33)


def dashes(s):
    """Правило 1: только короткое тире. Длинное и среднее тире заменяются."""
    if not isinstance(s, str):
        return s
    s = s.replace('\u2014', '-')   # em dash
    s = s.replace('\u2013', '-')   # en dash
    s = s.replace('\u2012', '-')
    s = s.replace('\u2015', '-')
    return s


def _shade(run, fill):
    rPr = run._element.get_or_add_rPr()
    shd = OxmlElement('w:shd')
    shd.set(qn('w:val'), 'clear')
    shd.set(qn('w:color'), 'auto')
    shd.set(qn('w:fill'), fill)
    rPr.append(shd)


def _run(par, text, *, bold=False, size=12, font='Times New Roman', color=TXT, shade=None, italic=False):
    r = par.add_run(dashes(text))
    r.bold = bold
    r.italic = italic
    r.font.size = Pt(size)
    r.font.name = font
    r.font.color.rgb = color
    r._element.rPr.rFonts.set(qn('w:eastAsia'), font)
    if shade:
        _shade(r, shade)
    return r


def _segments(seg):
    if seg is None:
        return []
    if isinstance(seg, str):
        return [(seg, None)]
    if isinstance(seg, tuple):
        text, kind = (seg + (None,))[:2]
        return [(text, {'red': RED, 'green': GREEN}.get(kind))]
    if isinstance(seg, list):
        out = []
        for s in seg:
            out.extend(_segments(s))
        return out
    raise TypeError(f'неизвестный фрагмент: {seg!r}')


def _fill_par(par, segs, size=10):
    for text, shade in _segments(segs):
        if text:
            _run(par, text, size=size, shade=shade)


def _blocks(cell_spec):
    if isinstance(cell_spec, list):
        if all(isinstance(x, (str, tuple)) for x in cell_spec):
            yield cell_spec
        else:
            for b in cell_spec:
                yield b
    else:
        yield cell_spec


def _para(doc, align=None, space_after=None, first_line=None, jc_both=False):
    p = doc.add_paragraph()
    pf = p.paragraph_format
    if jc_both:
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    elif align is not None:
        p.alignment = align
    if space_after:
        pf.space_after = Pt(space_after)
    if first_line:
        pf.first_line_indent = Pt(first_line)
    return p


def _rule(doc):
    p = doc.add_paragraph()
    pPr = p._element.get_or_add_pPr()
    pBdr = OxmlElement('w:pBdr')
    bottom = OxmlElement('w:bottom')
    bottom.set(qn('w:val'), 'single')
    bottom.set(qn('w:sz'), '6')
    bottom.set(qn('w:space'), '1')
    bottom.set(qn('w:color'), 'A0A0A0')
    pBdr.append(bottom)
    pPr.append(pBdr)


def _borders(table):
    tblPr = table._tbl.tblPr
    borders = OxmlElement('w:tblBorders')
    for edge in ('top', 'left', 'bottom', 'right', 'insideH', 'insideV'):
        el = OxmlElement(f'w:{edge}')
        el.set(qn('w:val'), 'single')
        el.set(qn('w:sz'), '8')
        el.set(qn('w:space'), '0')
        el.set(qn('w:color'), '000000')
        borders.append(el)
    tblPr.append(borders)


def _footer(doc, signer):
    footer = doc.sections[0].footer
    p = footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _run(p, 'Page ', size=10)
    fld = OxmlElement('w:fldSimple')
    fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r')
    t = OxmlElement('w:t')
    t.text = '1'
    r.append(t)
    fld.append(r)
    p._element.append(fld)
    _run(p, f'. Attest: {signer}', size=10)


def _table(doc):
    table = doc.add_table(rows=1, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    _borders(table)
    for cell, text in zip(table.rows[0].cells, ('настоящая редакция', 'предложенный вариант')):
        cell.width = Pt(297)
        _run(cell.paragraphs[0], text, size=12)
    return table


def _row(table, left, right):
    cells = table.add_row().cells
    for cell, spec in ((cells[0], left), (cells[1], right)):
        cell.width = Pt(297)
        first = True
        for block in _blocks(spec):
            par = cell.paragraphs[0] if first else cell.add_paragraph()
            first = False
            par.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
            _fill_par(par, block)


def build(path, act, title, date_en, date_ru, subject, essence, items, signer='Marcus Nomad', procedure=None):
    """items: [{'left':..., 'right':..., 'note':'...'}, ...]

    Каждый элемент - отдельная правка: своя таблица + своё пояснение под ней.
    Параметр procedure принят для совместимости, в документ не печатается:
    порядок принятия - не текст законопроекта (требование владельца,
    08.12.2026, формат §3 эталона ACT.260).
    """
    doc = Document()
    sec = doc.sections[0]
    sec.left_margin = sec.right_margin = Pt(72)
    sec.top_margin = sec.bottom_margin = Pt(72)

    st = doc.styles['Normal']
    st.font.name = 'Times New Roman'
    st.font.size = Pt(12)
    st.paragraph_format.space_after = Pt(0)

    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, f'ACT. {act}', bold=True, size=37, font='Century Schoolbook')
    _rule(doc)
    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, 'IN THE SENATE OF THE STATE OF SAN ANDREAS', size=15, font='Century Schoolbook')
    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, date_en, size=15, font='Century Schoolbook')
    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, date_ru, size=11)
    _rule(doc)
    _para(doc)
    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, 'ЗАКОНОПРОЕКТ', size=30, font='Century Schoolbook')
    p = _para(doc, WD_ALIGN_PARAGRAPH.CENTER)
    _run(p, subject, size=14)
    _para(doc)

    p = _para(doc, space_after=14)
    p.paragraph_format.left_indent = Pt(43)
    p.paragraph_format.first_line_indent = Pt(-21)
    _run(p, 'SECTION 1. СУТЬ ПРАВКИ.', bold=True, size=12)
    p = _para(doc, jc_both=True, space_after=14)
    p.paragraph_format.first_line_indent = Pt(24)
    _run(p, essence, bold=True, size=12)

    p = _para(doc, space_after=10)
    p.paragraph_format.first_line_indent = Pt(21)
    _run(p, f'SECTION 2. ВНЕСЕНИЕ ПРАВКИ В {title.upper()}', bold=True, size=12)
    p = _para(doc, space_after=8)
    p.paragraph_format.first_line_indent = Pt(24)
    _run(p, 'Внести в ' + title + ' следующие изменения:', size=12)

    for n, it in enumerate(items, 1):
        # Номер правки и её пояснение идут ПОД таблицей (правило 3).
        # Владелец (08.12.2026): под «Правка N» писать, к какому документу
        # правка относится и его название полностью - иначе не видно, к
        # какому закону она. Поэтому подпись идёт всегда, даже когда правка
        # одна: «Правка 1. Уголовный кодекс штата Сан-Андреас».
        act_name = str(it.get('act') or title or '').strip()
        label = f'Правка {n}.'
        if act_name:
            label = f'Правка {n}. {act_name}.'
        p = _para(doc, space_after=4)
        _run(p, label, bold=True, size=11)

        table = _table(doc)
        _row(table, it['left'], it['right'])

        p = _para(doc, jc_both=True, space_after=4)
        p.paragraph_format.first_line_indent = Pt(0)
        p.paragraph_format.left_indent = Pt(12)
        _run(p, 'Пояснение: ', bold=True, size=11)
        _run(p, it['note'], size=11)
        _para(doc, space_after=8)

    _para(doc)
    p = _para(doc, WD_ALIGN_PARAGRAPH.RIGHT)
    _run(p, f'Attest: {signer}', size=12)
    _footer(doc, signer)

    doc.save(path)
