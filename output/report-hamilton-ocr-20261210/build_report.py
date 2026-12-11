from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile,ZIP_DEFLATED
import sys,json,re,hashlib
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph
from PIL import Image

sys.stdout.reconfigure(encoding='utf-8')
ROOT=Path(__file__).resolve().parent;PROJECT=ROOT.parents[1]
REF=ROOT/'reference.docx';OUT=ROOT/'combined-v6.docx';ASSET=ROOT/'assets'
E=json.loads((PROJECT/'output/report-ocr-12424tn/evidence_snapshot.json').read_text(encoding='utf-8'))
H=json.loads((PROJECT/'output/presentation-redo-20261209/hamilton-evidence.json').read_text(encoding='utf-8'))
PAPER=json.loads((PROJECT/'output/presentation-redo-20261209/sources/paper-results.json').read_text(encoding='utf-8'))
NAMES={'crnn_lstm_v1':'CRNN–BiLSTM','crnn_gru_v1':'CRNN–BiGRU','context_htr_v1':'ContextHTR','cnn_tcn_v1':'CNN–TCN','htr_convtext_v1':'HTR–ConvText'}
doc=Document(REF);original=list(doc.paragraphs)
patterns={s:deepcopy(next(p._p for p in original if p.style.name==s and p.text.strip())) for s in ['Nội dung','Normal','Heading 1','Mục lớn','Tiểu mục','Bảng','hình','Bìa']}
props={s:next((deepcopy(r._r.rPr) for p in original if p.style.name==s for r in p.runs if r.text and r._r.rPr is not None),None) for s in patterns}
def replace(p,t):
 if p.runs:
  p.runs[0].text=t
  for r in p.runs[1:]:r.text=''
 else:p.add_run(t)
replace(original[9],'ĐỒ THỊ HAMILTON VÀ BÀI TOÁN MÃ ĐI TUẦN\nỨNG DỤNG THUẬT TOÁN HỌC MÁY OCR\nNHẬN DẠNG CHỮ VIẾT TAY TIẾNG VIỆT')
for i in [7,8,10,11]:
 original[i].paragraph_format.line_spacing=Pt(4)
 for r in original[i].runs:r.font.size=Pt(4)
for i in [19,20,21]:
 original[i].paragraph_format.line_spacing=Pt(8)
front={
42:'Chúng em, Lương Bảo Long và Lương Trung Chiến, lớp 12424TN, thực hiện báo cáo bài tập lớn Trí tuệ nhân tạo với hai nội dung: đồ thị Hamilton và bài toán mã đi tuần; ứng dụng học máy nhận dạng chữ viết tay tiếng Việt. Báo cáo trình bày cơ sở lý thuyết, các thuật toán đã cài đặt và kết quả thử nghiệm của nhóm.',
43:'Các nhận định tham khảo từ tài liệu được ghi nguồn. Kết quả của tác giả trong bài báo được phân biệt với kết quả chương trình của nhóm. Phần nhận dạng chữ viết tay sử dụng năm mô hình đã hoàn tất huấn luyện và đánh giá; điểm kiểm tra phản ánh kết quả OCR trước bước hỗ trợ ngôn ngữ của ứng dụng.',
44:'Chúng em chịu trách nhiệm về cách tổng hợp và trình bày trong phạm vi số liệu đã kiểm tra. Các hình minh họa do nhóm xây dựng từ dữ liệu và kết quả thực nghiệm được ghi rõ. Báo cáo không xem các cài đặt điều chỉnh của nhóm là bản tái hiện nguyên vẹn mọi phương pháp trong tài liệu gốc.',
49:'Chúng em xin cảm ơn các thầy cô Trường Đại Học Công Nghệ Kỹ Thuật Hưng Yên và bộ môn Khoa học máy tính đã trang bị những kiến thức về cấu trúc dữ liệu, thuật toán và trí tuệ nhân tạo. Đây là nền tảng để nhóm tìm hiểu phương pháp tìm kiếm trên đồ thị và xây dựng hệ thống nhận dạng chữ viết tay.',
50:'Chúng em trân trọng cảm ơn thầy Nguyễn Hoàng Điệp đã hướng dẫn học phần Trí tuệ nhân tạo. Qua quá trình làm bài tập lớn, nhóm có cơ hội đối chiếu lý thuyết với việc cài đặt, quan sát những trường hợp thuật toán chưa thành công và học cách đánh giá kết quả dựa trên phép đo.',
51:'Nhóm cũng cảm ơn các tác giả đã công bố nghiên cứu về mã đi tuần, CTC và bộ dữ liệu UIT-HWDB, cùng các tác giả mã nguồn mà nhóm tham khảo. Các góp ý của thầy cô sẽ giúp chúng em hoàn thiện cách giải thích và phát triển chương trình ở những lần thực hiện tiếp theo.',
54:'Báo cáo gồm hai phần gắn với hai cách tiếp cận trong trí tuệ nhân tạo. Phần thứ nhất nghiên cứu đồ thị Hamilton và bài toán mã đi tuần. Nhóm mô hình hóa bàn cờ thành đồ thị, tìm hiểu quy tắc Warnsdorff, cách xét thêm một bước của Pohl và cài đặt phương án kết hợp Warnsdorff với quay lui.',
55:'Phần thứ hai xây dựng hệ thống nhận dạng chữ viết tay tiếng Việt trên 119.162 ảnh từ, dòng và đoạn văn của UIT-HWDB. Báo cáo giải thích cách tạo dữ liệu từ nét viết VNOnDB và cường độ ảnh IAM, sau đó trình bày luồng ảnh qua tiền xử lý, CNN, bộ mô hình hóa chuỗi và giải mã CTC. Năm mô hình được đối chiếu là CRNN–BiLSTM, CRNN–BiGRU, ContextHTR, CNN–TCN và HTR–ConvText.',
56:'Trên bàn cờ 8×8, chương trình Warnsdorff kết hợp quay lui tìm được hành trình từ cả 64 ô xuất phát trong giới hạn thử nghiệm. Với OCR, CRNN–BiLSTM có CER trung bình thấp nhất trong năm mô hình, đạt 12,82%; CNN–TCN có CER ảnh dòng thấp nhất, đạt 6,94%. Các kết quả được phân tích cùng những hạn chế về giới hạn tìm kiếm, cách chia dữ liệu, lỗi dấu và khả năng sử dụng trên ảnh chụp mới.'
}
for i,t in front.items():replace(original[i],t)
start=original[59]._p;bodyel=doc.element.body;children=list(bodyel);cut=children.index(start)
for child in children[cut:]:
 if child.tag!=qn('w:sectPr'):bodyel.remove(child)

def add(text='',style='Nội dung',size=None,bold=None,align=None,page=False):
 node=deepcopy(patterns[style]);pr=node.find(qn('w:pPr'))
 for child in list(node):
  if child.tag!=qn('w:pPr'):node.remove(child)
 bodyel.insert(len(bodyel)-1,node);p=Paragraph(node,doc._body)
 pr=p._p.get_or_add_pPr()
 for tag in ['numPr','sectPr','pBdr']:
  for e in list(pr.findall(qn('w:'+tag))):pr.remove(e)
 n=OxmlElement('w:numPr');nid=OxmlElement('w:numId');nid.set(qn('w:val'),'0');n.append(nid);pr.append(n)
 r=p.add_run(text)
 if props[style] is not None:r._r.insert(0,deepcopy(props[style]))
 r.font.name='Times New Roman';r._r.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
 if size:r.font.size=Pt(size)
 if bold is not None:r.bold=bold
 pf=p.paragraph_format;pf.widow_control=True
 if style=='Nội dung':p.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY;pf.line_spacing=1.5;pf.space_before=Pt(0);pf.space_after=Pt(5)
 if align is not None:p.alignment=align;pf.first_line_indent=Cm(0)
 if page:pf.page_break_before=True
 return p
def body(*texts):
 for t in texts:add(t)
def heading(t,level=3,page=False):
 st={1:'Heading 1',2:'Mục lớn',3:'Tiểu mục'}[level]
 p=add(t,st,bold=True,page=page);pf=p.paragraph_format
 pf.keep_with_next=True;pf.first_line_indent=Cm(0);pf.space_before=Pt(10 if level>1 else 0);pf.space_after=Pt(7)
 p.alignment=WD_ALIGN_PARAGRAPH.CENTER if level==1 else WD_ALIGN_PARAGRAPH.LEFT
 if level==1:pf.page_break_before=True
 pr=p._p.get_or_add_pPr();ol=pr.find(qn('w:outlineLvl'))
 if ol is None:ol=OxmlElement('w:outlineLvl');pr.append(ol)
 ol.set(qn('w:val'),str(level-1))
 return p
def fronthead(t):
 p=add(t,'Bìa',size=14,bold=True,align=WD_ALIGN_PARAGRAPH.CENTER,page=True)
 p.paragraph_format.space_after=Pt(15);p.paragraph_format.line_spacing=1.15
 return p
def field(p,instr):
 for typ in ['begin','instr','separate','end']:
  r=p.add_run()
  if typ=='instr':e=OxmlElement('w:instrText');e.set(qn('xml:space'),'preserve');e.text=' '+instr+' '
  else:e=OxmlElement('w:fldChar');e.set(qn('w:fldCharType'),typ)
  r._r.append(e)
fronthead('MỤC LỤC');field(add('','Normal'),r'TOC \o "1-3" \t "Mục lớn,2,Tiểu mục,3" \h \z')
fronthead('DANH SÁCH BẢNG');field(add('','Normal'),r'TOC \t "Bảng,1" \h \z')
fronthead('DANH SÁCH HÌNH ẢNH');field(add('','Normal'),r'TOC \t "hình,1" \h \z')
chapter_no=0;fig_count={};table_count={};structure=[];figs=[];tables=[]
def part(n,title):
 heading(f'PHẦN {n}: {title.upper()}',1)
def chapter(n,title,first=False):
 global chapter_no
 chapter_no=n;heading(f'CHƯƠNG {n}: {title.upper()}',2,page=not first);structure.append((n,title))
def sec(n,title):heading(f'{chapter_no}.{n}. {title}',3)
def formula(t):
 p=add(t,size=13,align=WD_ALIGN_PARAGRAPH.CENTER);p.paragraph_format.line_spacing=1.15
 for r in p.runs:r.italic=True
def caption(t,kind='figure'):
 p=add(t,'hình' if kind=='figure' else 'Bảng',size=12,align=WD_ALIGN_PARAGRAPH.CENTER)
 p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(7);p.paragraph_format.line_spacing=1.1
 p.paragraph_format.keep_with_next=kind=='table'
 for r in p.runs:r.italic=True
 return p
def fig(file,title,source,width=15.1,maxheight=9.4):
 i=fig_count.get(chapter_no,0)+1;fig_count[chapter_no]=i
 file=Path(file);file=file if file.is_absolute() else ASSET/file
 im=Image.open(file);w=min(width,maxheight*im.width/im.height)
 p=add('',align=WD_ALIGN_PARAGRAPH.CENTER);p.paragraph_format.keep_with_next=True;p.paragraph_format.line_spacing=1;p.paragraph_format.space_after=Pt(0)
 p.add_run().add_picture(str(file),width=Cm(w))
 cap=f'Hình {chapter_no}.{i}: {title}. Nguồn: {source}.';caption(cap);figs.append({'number':f'{chapter_no}.{i}','title':title,'source':source,'file':str(file)})
def tbl(headers,rows,title,source='',widths=None):
 i=table_count.get(chapter_no,0)+1;table_count[chapter_no]=i
 cap=f'Bảng {chapter_no}.{i}: {title}'+(f'. Nguồn: {source}' if source else '')
 caption(cap,'table');t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
 widths=widths or [15.5/len(headers)]*len(headers)
 for col,w in zip(t.columns,widths):col.width=Cm(w)
 data=[headers]+rows
 for j,row in enumerate(data):
  cells=t.rows[0].cells if j==0 else t.add_row().cells
  pr=t.rows[j]._tr.get_or_add_trPr();cs=OxmlElement('w:cantSplit');pr.append(cs)
  if j==0:rep=OxmlElement('w:tblHeader');pr.append(rep)
  for c,val,w in zip(cells,row,widths):
   c.width=Cm(w);c.text=str(val);c.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
   tc=c._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
   for side in ['top','left','bottom','right']:
    a=OxmlElement('w:'+side);a.set(qn('w:w'),'65');a.set(qn('w:type'),'dxa');mar.append(a)
   tc.append(mar)
   if j==0:sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'F2F2F2');tc.append(sh)
   for p in c.paragraphs:
    pf=p.paragraph_format;pf.first_line_indent=Cm(0);pf.line_spacing=1.08;pf.space_before=Pt(0);pf.space_after=Pt(0);pf.keep_with_next=j==0
    p.alignment=WD_ALIGN_PARAGRAPH.LEFT
    for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(11);r.bold=j==0
  # Numeric cells align by their final digit, prose remains on the left.
  if j:
   for c in cells[1:]:
    if re.fullmatch(r'[\d.,% /]+',c.text):
     for p in c.paragraphs:p.alignment=WD_ALIGN_PARAGRAPH.RIGHT
 borders=OxmlElement('w:tblBorders')
 for side in ['top','left','bottom','right','insideH','insideV']:
  z=OxmlElement('w:'+side);z.set(qn('w:val'),'single');z.set(qn('w:sz'),'4');z.set(qn('w:color'),'555555');borders.append(z)
 t._tbl.tblPr.append(borders)
 p=add('',size=3);p.paragraph_format.line_spacing=Pt(3);p.paragraph_format.space_after=Pt(3)
 tables.append({'number':f'{chapter_no}.{i}','title':title,'headers':headers,'rows':rows})
def code(lines):
 for i,line in enumerate(lines):
  p=add(line,size=10,align=WD_ALIGN_PARAGRAPH.LEFT);pf=p.paragraph_format;pf.line_spacing=1.05;pf.space_after=Pt(2);pf.keep_with_next=i<len(lines)-1
  for r in p.runs:r.font.name='Consolas'
def fmt(v):return f'{v:.2f}'.replace('.',',')
exec((ROOT/'write_content.py').read_text(encoding='utf-8'),globals())

# Keep original template parts byte-for-byte at the authoring stage. Add only
# the new body and its image relationships/content-type declarations.
raw=ROOT/'object-model-build.docx';doc.save(raw)
with ZipFile(REF) as src,ZipFile(raw) as made,ZipFile(OUT,'w',ZIP_DEFLATED) as out:
 allowed={'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}
 source_names=set(src.namelist())
 for name in src.namelist():out.writestr(name,made.read(name) if name in allowed else src.read(name))
 for name in made.namelist():
  if name not in source_names:out.writestr(name,made.read(name))
with ZipFile(REF) as a,ZipFile(OUT) as b:
 unchanged=[n for n in a.namelist() if n not in {'word/document.xml','word/_rels/document.xml.rels','[Content_Types].xml'}]
 assert all(a.read(n)==b.read(n) for n in unchanged)
(ROOT/'content-manifest.json').write_text(json.dumps({'chapters':structure,'figures':figs,'tables':tables,'preserved_parts':len(unchanged),'reference_sha256':hashlib.sha256(REF.read_bytes()).hexdigest()},ensure_ascii=False,indent=2),encoding='utf-8')
print('Built',OUT,'figures',len(figs),'tables',len(tables),'words',sum(len(p.text.split()) for p in doc.paragraphs))
