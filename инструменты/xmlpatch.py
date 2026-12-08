# -*- coding: utf-8 -*-
"""Точечные правки уже сгенерированного документа (колонтитул, подпись и т.п.)."""
import zipfile, shutil, os, tempfile, re


def patch_zip(path, replacements):
    """replacements: {имя_файла_в_zip: [(old, new), ...]}"""
    tmpdir = tempfile.mkdtemp()
    out = os.path.join(tmpdir, 'out.docx')
    with zipfile.ZipFile(path) as zin, zipfile.ZipFile(out, 'w', zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename in replacements:
                text = data.decode('utf-8')
                for old, new in replacements[item.filename]:
                    text = text.replace(old, new)
                data = text.encode('utf-8')
            zout.writestr(item, data)
    shutil.move(out, path)
