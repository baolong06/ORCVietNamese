from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from lxml import etree
import copy
import hashlib
import json

ROOT=Path(__file__).resolve().parent
SOURCE=Path(r'C:\Users\LuongBaoLong\Desktop\Bao_cao_OCR_Luong_Bao_Long_Luong_Trung_Chien_12424TN_5_mo_hinh.docx')
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main'}
W='{'+NS['w']+'}'
OLD='3.8. Thiết lập môi trường và API LLM cho demo'
NEXT='3.9. Hạn chế và độ tin cậy của thực nghiệm'
NEW='3.8. Hạn chế và độ tin cậy của thực nghiệm'

backup=ROOT/'before-remove-setup-section.docx'
if not backup.exists():backup.write_bytes(SOURCE.read_bytes())
with ZipFile(SOURCE) as original:
    document=etree.fromstring(original.read('word/document.xml'))
    body=document.find('w:body',NS)
    children=list(body)
    def text(node):return ''.join(node.xpath('.//w:t/text()',namespaces=NS))
    start=[i for i,n in enumerate(children) if n.tag==W+'p' and text(n)==OLD]
    end=[i for i,n in enumerate(children) if n.tag==W+'p' and text(n)==NEXT]
    assert len(start)==len(end)==1 and start[0]<end[0]
    removed=children[start[0]:end[0]]
    remaining=[n for n in children if n not in removed]
    signatures=[etree.tostring(n) for n in remaining if n is not children[end[0]]]
    for node in removed:body.remove(node)
    heading=children[end[0]]
    nodes=heading.xpath('.//w:t',namespaces=NS)
    assert len(nodes)==1
    nodes[0].text=NEW
    assert signatures==[etree.tostring(n) for n in body if n is not heading]
    pending=ROOT/'without-setup-section.docx'
    with ZipFile(pending,'w',ZIP_DEFLATED) as target:
        for member in original.infolist():
            data=etree.tostring(document,encoding='UTF-8',xml_declaration=True,standalone=True) if member.filename=='word/document.xml' else original.read(member.filename)
            target.writestr(member,data)

try:
    with SOURCE.open('r+b'):pass
    destination=SOURCE
except PermissionError:
    destination=SOURCE.with_name(SOURCE.stem+'_v2.docx')
destination.write_bytes(pending.read_bytes())
with ZipFile(backup) as a,ZipFile(destination) as b:
    changed=[n for n in a.namelist() if a.read(n)!=b.read(n)]
    assert changed==['word/document.xml']

# Keep the reproducible builder consistent with the reviewed document edit.
builder=ROOT/'build_report.py'
source=builder.read_text(encoding='utf-8')
a=source.index("head('"+OLD+"',2)")
b=source.index("head('"+NEXT+"',2)",a)
source=source[:a]+source[b:]
source=source.replace(NEXT,NEW)
builder.write_text(source,encoding='utf-8')
report={'output':str(destination),'removed_body_nodes':len(removed),'removed_tables':sum(n.tag==W+'tbl' for n in removed),
        'heading_renamed':NEW,'other_body_content_preserved':True,'package_parts_changed_before_field_refresh':changed,
        'sha256_before':hashlib.sha256(backup.read_bytes()).hexdigest(),'sha256_after':hashlib.sha256(destination.read_bytes()).hexdigest()}
(ROOT/'remove-setup-section.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=True))
