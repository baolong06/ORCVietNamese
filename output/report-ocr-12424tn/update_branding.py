from __future__ import annotations

import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from lxml import etree as ET
from PIL import Image

ROOT = Path(__file__).resolve().parent
FINAL = Path(r'C:\Users\LuongBaoLong\Desktop\Bao_cao_OCR_Luong_Bao_Long_Luong_Trung_Chien_12424TN_5_mo_hinh.docx')
LOGO = ROOT / 'assets' / 'hyute-logo.png'
NS = {
    'w': 'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
    'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
    'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture',
    'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
    'rel': 'http://schemas.openxmlformats.org/package/2006/relationships',
}
SCHOOL = 'Trường Đại Học Công Nghệ Kỹ Thuật Hưng Yên'


def replace_text(root, old, new):
    count = 0
    for paragraph in root.findall('.//w:p', NS):
        nodes = paragraph.findall('.//w:t', NS)
        full = ''.join(node.text or '' for node in nodes)
        if old not in full:
            continue
        assert full.count(old) == 1
        start = full.index(old)
        end = start + len(old)
        offset = 0
        inserted = False
        for node in nodes:
            text = node.text or ''
            node_end = offset + len(text)
            if node_end > start and offset < end:
                before = text[:max(0, start - offset)]
                after = text[max(0, end - offset):]
                node.text = before + (new if not inserted else '') + after
                inserted = True
            offset = node_end
        count += 1
    return count


def apply_branding(path=FINAL):
    with zipfile.ZipFile(path) as source:
        infos = source.infolist()
        parts = {info.filename: source.read(info.filename) for info in infos}
    document = ET.fromstring(parts['word/document.xml'])
    replacements = (
        ('TRƯỜNG ĐẠI HỌC SƯ PHẠM KỸ THUẬT HƯNG YÊN', SCHOOL.upper()),
        ('Trường Đại học Sư phạm Kỹ thuật Hưng Yên', SCHOOL),
    )
    counts = [replace_text(document, old, new) for old, new in replacements]
    assert counts == [1, 1], counts
    cover_images = document.find('w:body', NS).xpath('./w:p[position() <= 23]//wp:inline', namespaces=NS)
    assert len(cover_images) == 1
    logo = cover_images[0]
    rid = logo.find('.//a:blip', NS).get('{' + NS['r'] + '}embed')
    rels = ET.fromstring(parts['word/_rels/document.xml.rels'])
    relation = next(r for r in rels if r.get('Id') == rid)
    image_part = 'word/' + relation.get('Target')
    assert image_part.endswith('.png')
    assert len(document.xpath('.//a:blip[@r:embed=$rid]', namespaces=NS, rid=rid)) == 1
    box_width = int(logo.find('wp:extent', NS).get('cx'))
    box_height = int(logo.find('wp:extent', NS).get('cy'))
    with Image.open(LOGO) as image:
        scale = min(box_width / image.width, box_height / image.height)
        width, height = round(image.width * scale), round(image.height * scale)
    for extent in [logo.find('wp:extent', NS), logo.find('.//pic:spPr/a:xfrm/a:ext', NS)]:
        extent.set('cx', str(width))
        extent.set('cy', str(height))
    for properties in [logo.find('wp:docPr', NS), logo.find('.//pic:cNvPr', NS)]:
        properties.set('name', 'HYUTE logo')
        properties.set('descr', 'Logo ' + SCHOOL)
    changed = {
        'word/document.xml': ET.tostring(document, encoding='UTF-8', xml_declaration=True, standalone=True),
        image_part: LOGO.read_bytes(),
    }
    temporary = ROOT / 'updated-branding.docx'
    with zipfile.ZipFile(temporary, 'w', zipfile.ZIP_DEFLATED) as output:
        for info in infos:
            output.writestr(info, changed.get(info.filename, parts[info.filename]))
    with zipfile.ZipFile(temporary) as output:
        assert all(output.read(name) == data for name, data in parts.items() if name not in changed)
        assert 'Sư phạm Kỹ thuật' not in ''.join(ET.fromstring(output.read('word/document.xml')).xpath('.//w:t/text()', namespaces=NS))
    shutil.copy2(temporary, path)
    return {
        'school_replacements': counts,
        'logo_part': image_part,
        'logo_sha256': hashlib.sha256(LOGO.read_bytes()).hexdigest(),
        'logo_size_emu': [width, height],
        'modified_parts': list(changed),
        'all_other_parts_unchanged': True,
    }


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    backup = ROOT / 'before-branding-edit.docx'
    assert not backup.exists(), 'Preserve the previous backup before rerunning.'
    shutil.copy2(FINAL, backup)
    result = apply_branding()
    (ROOT / 'branding-edit.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
    print(json.dumps(result, ensure_ascii=False))
