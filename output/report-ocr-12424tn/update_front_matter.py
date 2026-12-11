from __future__ import annotations

import json
import shutil
import sys
import zipfile
from pathlib import Path

from lxml import etree as ET

ROOT = Path(__file__).resolve().parent
FINAL = Path(r'C:\Users\LuongBaoLong\Desktop\Bao_cao_OCR_Luong_Bao_Long_Luong_Trung_Chien_12424TN_5_mo_hinh.docx')
NS = {'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W = '{' + NS['w'] + '}'
HEADINGS = ('NHẬN XÉT', 'LỜI CAM ĐOAN', 'LỜI CẢM ƠN', 'TÓM TẮT ĐỀ TÀI')


def text(paragraph):
    return ''.join(paragraph.xpath('.//w:t/text()', namespaces=NS))


def properties(paragraph):
    node = paragraph.find(W + 'pPr')
    if node is None:
        node = ET.Element(W + 'pPr')
        paragraph.insert(0, node)
    return node


def set_property(paragraph, name, **values):
    pr = properties(paragraph)
    element = pr.find(W + name)
    if element is None:
        element = ET.SubElement(pr, W + name)
    for key, value in values.items():
        element.set(W + key, str(value))
    return element


def align(paragraph, value, no_indent=False):
    set_property(paragraph, 'jc', val=value)
    if no_indent:
        ind = set_property(paragraph, 'ind', left=0, right=0, firstLine=0)
        for name in ('hanging', 'start', 'end', 'firstLineChars', 'hangingChars', 'leftChars', 'rightChars'):
            ind.attrib.pop(W + name, None)


def apply_front_matter(path=FINAL):
    with zipfile.ZipFile(path) as source:
        infos = source.infolist()
        parts = {info.filename: source.read(info.filename) for info in infos}
    document = ET.fromstring(parts['word/document.xml'])
    body = document.find('w:body', NS)
    section = body.find('w:sectPr', NS)
    margins = section.find('w:pgMar', NS)
    page = section.find('w:pgSz', NS)
    line_width = int(page.get(W + 'w')) - int(margins.get(W + 'left')) - int(margins.get(W + 'right'))
    active = None
    lines = 0
    justified = {heading: 0 for heading in HEADINGS}
    right_aligned = []
    changed_indices = []
    for index, paragraph in enumerate(body):
        if paragraph.tag != W + 'p':
            continue
        value = text(paragraph)
        if value in HEADINGS:
            active = value
            continue
        if value == 'MỤC LỤC':
            break
        if active is None or not value.strip():
            continue
        before = ET.tostring(paragraph)
        if active == 'NHẬN XÉT' and set(value.strip()) == {'.'}:
            align(paragraph, 'both', no_indent=True)
            pr = properties(paragraph)
            for old in pr.findall(W + 'tabs'):
                pr.remove(old)
            tabs = ET.SubElement(pr, W + 'tabs')
            tab = ET.SubElement(tabs, W + 'tab')
            for name, data in {'val': 'right', 'leader': 'dot', 'pos': line_width}.items():
                tab.set(W + name, str(data))
            nodes = paragraph.findall('.//w:t', NS)
            first = nodes[0]
            first.getparent().replace(first, ET.Element(W + 'tab'))
            for node in nodes[1:]:
                node.getparent().remove(node)
            lines += 1
        elif value == 'Ký và ghi rõ họ tên':
            align(paragraph, 'right', no_indent=True)
        elif active == 'LỜI CAM ĐOAN' and (
            value.startswith('Hưng Yên, tháng') or value == 'Sinh viên thực hiện'
            or value.startswith('Lương Bảo Long')
        ):
            align(paragraph, 'right', no_indent=True)
            right_aligned.append(value)
        elif active == 'TÓM TẮT ĐỀ TÀI' and value.startswith('Bảng 0.1:'):
            continue
        else:
            align(paragraph, 'both', no_indent=active == 'NHẬN XÉT')
            justified[active] += 1
        if before != ET.tostring(paragraph):
            changed_indices.append(index)
    assert lines == 15, lines
    assert justified == {'NHẬN XÉT': 1, 'LỜI CAM ĐOAN': 3, 'LỜI CẢM ƠN': 4, 'TÓM TẮT ĐỀ TÀI': 3}, justified
    temporary = ROOT / 'updated-front-matter.docx'
    data = ET.tostring(document, xml_declaration=True, encoding='UTF-8', standalone=True)
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as output:
        for info in infos:
            output.writestr(info, data if info.filename == 'word/document.xml' else parts[info.filename])
    with zipfile.ZipFile(temporary) as output:
        assert all(output.read(name) == content for name, content in parts.items() if name != 'word/document.xml')
    shutil.copy2(temporary, path)
    return {'dotted_lines': lines, 'dotted_line_width_twips': line_width,
            'justified_paragraphs_by_section': justified, 'right_aligned_signature_lines': right_aligned,
            'changed_body_indices': changed_indices, 'all_other_package_parts_unchanged': True}


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    backup = ROOT / 'before-front-matter-edit.docx'
    assert not backup.exists(), 'Preserve the existing backup before rerunning.'
    shutil.copy2(FINAL, backup)
    result = apply_front_matter()
    (ROOT / 'front-matter-edit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))
