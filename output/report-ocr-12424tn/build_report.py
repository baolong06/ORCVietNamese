from __future__ import annotations

import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'deps'))
import json,hashlib,zipfile,copy,math,re
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import FontProperties,fontManager
from docx import Document
from docx.shared import Cm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.text.paragraph import Paragraph

sys.stdout.reconfigure(encoding='utf-8')
PROJECT=ROOT.parent.parent
REF=Path(r'C:\Users\LuongBaoLong\Desktop\TTNTT.docx')
FINAL=Path(r'C:\Users\LuongBaoLong\Desktop\Bao_cao_OCR_Luong_Bao_Long_Luong_Trung_Chien_12424TN_5_mo_hinh_can_deu.docx')
DATA=Path(r'E:\AI_thucchien\Baitaplon\ocr-full-corpus-20261202\data-v2')
RUNS=Path(r'E:\AI_thucchien\Baitaplon\kaggle-ocr-six-20261202')
ZPATH=RUNS/'session-output-029/state.zip'
ASSETS=ROOT/'assets';ASSETS.mkdir(exist_ok=True)
MODELS=['crnn_lstm_v1','crnn_gru_v1','context_htr_v1','cnn_tcn_v1','htr_convtext_v1']
NAMES={'crnn_lstm_v1':'CRNN–BiLSTM','crnn_gru_v1':'CRNN–BiGRU','context_htr_v1':'ContextHTR','cnn_tcn_v1':'CNN–TCN','htr_convtext_v1':'HTR–ConvText'}
SUMMARY=json.loads((DATA/'summary.json').read_text(encoding='utf-8'))
records={}
with zipfile.ZipFile(ZPATH) as z:
    for m in MODELS:
        p=json.loads(z.read(m+'/provenance.json'))
        assert all(hashlib.sha256(z.read('_frozen_source/'+s)).hexdigest()==v for s,v in p['source_hashes'].items())
        r=json.loads(z.read(m+'/result.json')) if m+'/result.json' in z.namelist() else None
        if r:
            test=json.loads(z.read(m+'/test_results.json'))
            assert hashlib.sha256(z.read(m+'/best.pdparams')).hexdigest()==r['checkpoint_sha256']==test['provenance']['checkpoint_sha256']
            assert test['metrics']==r['test_by_kind'] and test['provenance']['manifests_sha256']==p['manifest_sha256']
        records[m]={'provenance':p,'result':r,'best':json.loads(z.read(m+'/best_metrics.json')),'history':json.loads(z.read(m+'/history.json'))}
    examples=json.loads(z.read('crnn_lstm_v1/test_results.json'))['results']['line']['predictions']
    good=next(r for r in examples if r['target']==r['prediction'] and 45<len(r['target'])<85)
    bad=next(r for r in examples if r['target']!=r['prediction'] and 45<len(r['target'])<85 and 'năm' in r['target'])

for name in ['times.ttf','timesbd.ttf','timesi.ttf']:
    f=Path('C:/Windows/Fonts')/name
    if f.exists():fontManager.addfont(str(f))
plt.rcParams.update({'font.family':'Times New Roman','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
COLORS=['#2b4c7e','#518a9a','#8e6c88','#b88b4a','#77925c']
completed=MODELS
fig,ax=plt.subplots(figsize=(8,4.2));vals=[100*records[m]['result']['test_macro_cer'] for m in completed]
bars=ax.barh([NAMES[m] for m in completed],vals,color=COLORS,height=.6)
ax.invert_yaxis();ax.set_xlabel('Macro CER trên tập test (%) — thấp hơn tốt hơn');ax.set_xlim(0,17.5);ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
for bar,v in zip(bars,vals):ax.text(v+.16,bar.get_y()+bar.get_height()/2,f'{v:.2f}%',va='center')
fig.tight_layout();fig.savefig(ASSETS/'test_macro.png',dpi=240);plt.close(fig)

fig,ax=plt.subplots(figsize=(8,4.8));x=list(range(len(completed)));width=.24
for k,(kind,label,col) in enumerate([('word','Ảnh từ','#2b4c7e'),('line','Ảnh dòng','#518a9a'),('paragraph','Ảnh đoạn','#b88b4a')]):
    y=[records[m]['result']['test_by_kind'][kind]['cer']*100 for m in completed]
    ax.bar([a+(k-1)*width for a in x],y,width,label=label,color=col)
ax.set_xticks(x,[NAMES[m].replace('–','–\n') if m in ['crnn_lstm_v1','crnn_gru_v1','htr_convtext_v1'] else NAMES[m] for m in completed]);ax.set_ylabel('CER trên tập test (%)');ax.legend(frameon=False,ncol=3);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.set_ylim(0,28)
fig.tight_layout();fig.savefig(ASSETS/'test_levels.png',dpi=240);plt.close(fig)

fig,ax=plt.subplots(figsize=(8,4.2))
for m,c in [('crnn_lstm_v1','#2b4c7e'),('crnn_gru_v1','#518a9a'),('context_htr_v1','#b88b4a')]:
    h=[r for r in records[m]['history'] if r['stage']=='joint']
    ax.plot([r['epoch'] for r in h],[r['macro_cer']*100 for r in h],label=NAMES[m],color=c,linewidth=1.5)
ax.set_xlabel('Epoch joint');ax.set_ylabel('Macro CER validation (%)');ax.set_ylim(10,25);ax.legend(frameon=False);ax.grid(alpha=.2)
fig.tight_layout();fig.savefig(ASSETS/'learning_curves.png',dpi=240);plt.close(fig)

fig,ax=plt.subplots(figsize=(8,4))
x=range(3);bottom=[0]*3
for split,label,c in [('train','Train','#2b4c7e'),('val','Validation','#518a9a'),('test','Test','#b88b4a')]:
    values=[100*SUMMARY['split_counts'][split][k]/SUMMARY['total_by_kind'][k] for k in ('word','line','paragraph')]
    ax.bar(x,values,bottom=bottom,label=label,color=c,width=.56)
    for a,v,b in zip(x,values,bottom):ax.text(a,b+v/2,f'{v:.1f}%',ha='center',va='center',color='white',fontsize=11)
    bottom=[a+b for a,b in zip(bottom,values)]
ax.set_xticks(x,['Ảnh từ','Ảnh dòng','Ảnh đoạn']);ax.set_ylabel('Tỷ lệ số ảnh (%)');ax.set_ylim(0,103);ax.legend(frameon=False,ncol=3,loc='upper center',bbox_to_anchor=(.5,1.16));fig.tight_layout();fig.savefig(ASSETS/'split_ratio.png',dpi=240);plt.close(fig)

font=ImageFont.truetype('C:/Windows/Fonts/times.ttf',31);bold=ImageFont.truetype('C:/Windows/Fonts/timesbd.ttf',32)
im=Image.new('RGB',(1800,600),'white');draw=ImageDraw.Draw(im)
boxes=[('Ảnh chữ viết tay','word / line / paragraph'),('Chuẩn hóa ảnh','grayscale, giữ tỷ lệ'),('CNN + mô hình chuỗi','LSTM / GRU / TCN / attention'),('CTC → văn bản','giữ nguyên chữ trên ảnh')]
for i,(a,b) in enumerate(boxes):
    x=35+i*445;draw.rounded_rectangle((x,100,x+395,350),radius=12,fill='#f3f6f9',outline='#2b4c7e',width=3)
    draw.text((x+197,167),a,font=bold,anchor='mm',fill='#172c48')
    lines=b.split(' / ') if i==2 else [b]
    if i==2:lines=['LSTM / GRU / TCN','hoặc self-attention']
    for j,line in enumerate(lines):draw.text((x+197,226+j*38),line,font=font,anchor='mm',fill='black')
    if i<3:draw.line((x+399,225,x+435,225),fill='#2b4c7e',width=5);draw.polygon([(x+435,225),(x+424,217),(x+424,233)],fill='#2b4c7e')
draw.text((900,440),'Đánh giá OCR thuần: không LLM hậu xử lý, không decoder ngôn ngữ',font=font,anchor='mm',fill='black')
im.save(ASSETS/'pipeline.png')

def local_image(path):
    rel=path.split('/dataset/',1)[1]
    return PROJECT/'dataset'/rel

for i,row in enumerate([good,bad],1):
    image=Image.open(local_image(row['image'])).convert('RGB');image.save(ASSETS/f'example-{i}.png')

# Follow the supplied DOCX: preserve cover, page furniture, styles and theme.
doc=Document(REF);source_paras=list(doc.paragraphs)
patterns={name:copy.deepcopy(next(p._p for p in source_paras if p.style.name==name and p.text.strip()))
          for name in ('Normal','Nội dung','Heading 1','Mục lớn','Tiểu mục','Tiêu đề','Bảng','hình')}
cover=doc.paragraphs
def replace(p,text):
    runs=p.runs
    if not runs:p.add_run(text)
    else:
        runs[0].text=text
        for r in runs[1:]:r.text=''
replace(cover[9],'ỨNG DỤNG THUẬT TOÁN HỌC MÁY OCR\nNHẬN DẠNG CHỮ VIẾT TAY TIẾNG VIỆT')
replace(cover[15],'SINH VIÊN: LƯƠNG BẢO LONG')
replace(cover[16],'LƯƠNG TRUNG CHIẾN')
replace(cover[17],'LỚP: 12424TN')
replace(cover[22],'HƯNG YÊN – 2026')
for i in [7,8,10,11]:
    cover[i].paragraph_format.line_spacing=Pt(8)
    for r in cover[i].runs:r.font.size=Pt(8)
for child in list(doc._element.body):
    if child.tag==qn('w:sectPr'):continue
    if child in [p._p for p in source_paras[:23]]:continue
    doc._element.body.remove(child)

bookmark_id=1000
heading_num=0
def add(text='',style='Nội dung',size=None,bold=None,center=False,page=False):
    node=copy.deepcopy(patterns.get(style,patterns['Nội dung']))
    rpr=next((copy.deepcopy(r._r.rPr) for p in source_paras if p.style.name==style for r in p.runs if r.text and r._r.rPr is not None),None)
    for c in list(node):
        if c.tag!=qn('w:pPr'):node.remove(c)
    doc._element.body.insert(len(doc._element.body)-1,node)
    p=Paragraph(node,doc._body)
    # All numbering is deliberately rebuilt; do not inherit old chapter counters.
    pr=p._p.get_or_add_pPr();num=pr.find(qn('w:numPr'))
    if num is not None:pr.remove(num)
    num=OxmlElement('w:numPr');nid=OxmlElement('w:numId');nid.set(qn('w:val'),'0');num.append(nid);pr.append(num)
    run=p.add_run(text)
    if rpr is not None:run._r.insert(0,rpr)
    run.font.name='Times New Roman';run._element.get_or_add_rPr().rFonts.set(qn('w:eastAsia'),'Times New Roman')
    if size:run.font.size=Pt(size)
    if bold is not None:run.bold=bold
    if style=='Normal':
        run.font.size=Pt(size or 13)
        run.bold=bool(bold)
    if center:p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Cm(0)
    if page:p.paragraph_format.page_break_before=True
    p.paragraph_format.widow_control=True
    if style=='Nội dung':p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(5)
    return p

def body(*paras):
    for t in paras:add(t)

def head(title,level=1):
    p=add(title,'Heading 1' if level==1 else 'Mục lớn' if level==2 else 'Tiểu mục',bold=True)
    p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.keep_with_next=True
    if level==1:p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before=Pt(12 if level>1 else 0);p.paragraph_format.space_after=Pt(8)
    return p

def front(title):
    p=add(title,'Tiêu đề',center=True,bold=True,page=True)
    # Front matter uses the cover style's non-heading semantics so the main
    # TOC cannot recursively include itself. Match the source title appearance.
    p.style=doc.styles['Bìa']
    p.paragraph_format.space_before=Pt(12);p.paragraph_format.space_after=Pt(18)
    p.paragraph_format.line_spacing=1.15
    for r in p.runs:r.font.size=Pt(14)
    pr=p._p.get_or_add_pPr()
    level=OxmlElement('w:outlineLvl');level.set(qn('w:val'),'9');pr.append(level)
    return p

def field(p,instr):
    r=p.add_run();a=OxmlElement('w:fldChar');a.set(qn('w:fldCharType'),'begin');r._r.append(a)
    r=p.add_run();x=OxmlElement('w:instrText');x.set(qn('xml:space'),'preserve');x.text=' '+instr+' ';r._r.append(x)
    r=p.add_run();x=OxmlElement('w:fldChar');x.set(qn('w:fldCharType'),'separate');r._r.append(x)
    p.add_run('')
    r=p.add_run();x=OxmlElement('w:fldChar');x.set(qn('w:fldCharType'),'end');r._r.append(x)

captions=[]
def caption(text,kind='table'):
    p=add(text,'Bảng' if kind=='table' else 'hình',center=True,size=12)
    for r in p.runs:r.italic=True
    p.paragraph_format.keep_with_next=kind=='table';p.paragraph_format.space_before=Pt(6);p.paragraph_format.space_after=Pt(6)
    captions.append((text,kind))
    return p

def table(headers,rows,widths=None):
    t=doc.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    usable=15.5
    if widths is None:widths=[usable/len(headers)]*len(headers)
    for c,w in zip(t.columns,widths):c.width=Cm(w)
    for cell,text,w in zip(t.rows[0].cells,headers,widths):cell.width=Cm(w);cell.text=str(text)
    for row in rows:
        cells=t.add_row().cells
        for c,v,w in zip(cells,row,widths):c.width=Cm(w);c.text=str(v)
    for ri,row in enumerate(t.rows):
        pr=row._tr.get_or_add_trPr();n=OxmlElement('w:cantSplit');pr.append(n)
        if ri==0:h=OxmlElement('w:tblHeader');pr.append(h)
        for cell in row.cells:
            cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            cp=cell._tc.get_or_add_tcPr();mar=OxmlElement('w:tcMar')
            for side in ['top','left','bottom','right']:
                s=OxmlElement('w:'+side);s.set(qn('w:w'),'65');s.set(qn('w:type'),'dxa');mar.append(s)
            cp.append(mar)
            if ri==0:
                sh=OxmlElement('w:shd');sh.set(qn('w:fill'),'F2F2F2');cp.append(sh)
            for p in cell.paragraphs:
                p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.space_before=Pt(0);p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.1
                p.paragraph_format.keep_with_next=ri<len(t.rows)-1
                p.alignment=WD_ALIGN_PARAGRAPH.LEFT
                for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(11);r.bold=ri==0
    borders=OxmlElement('w:tblBorders')
    for side in ['top','left','bottom','right','insideH','insideV']:
        x=OxmlElement('w:'+side);x.set(qn('w:val'),'single');x.set(qn('w:sz'),'4');x.set(qn('w:color'),'000000');borders.append(x)
    t._tbl.tblPr.append(borders)
    add('',size=3).paragraph_format.line_spacing=Pt(3)
    return t

def figure(file,text,width=15.3):
    p=add('',center=True);p.paragraph_format.keep_with_next=True;p.paragraph_format.first_line_indent=Cm(0)
    p.add_run().add_picture(str(file),width=Cm(width));caption(text,'figure')

def formula(text):
    p=add(text,center=True,size=13);p.paragraph_format.space_after=Pt(6)
    for r in p.runs:r.italic=True

def code(lines):
    for i,line in enumerate(lines):
        p=add(line,size=10);p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.0;p.paragraph_format.space_after=Pt(2)
        p.paragraph_format.keep_with_next=i<len(lines)-1
        for r in p.runs:r.font.name='Consolas'

front('NHẬN XÉT')
add('Nhận xét của giảng viên hướng dẫn:',style='Normal')
for _ in range(15):
    p=add('........................................................................................................',style='Normal');p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.space_after=Pt(0)
add('Ký và ghi rõ họ tên',center=True)

front('LỜI CAM ĐOAN')
body('Chúng em, Lương Bảo Long và Lương Trung Chiến, lớp 12424TN, trình bày báo cáo “Ứng dụng thuật toán học máy OCR nhận dạng chữ viết tay tiếng Việt” trên cơ sở mã nguồn, dữ liệu và các thực nghiệm đã được lưu trong project. Những thành phần kế thừa từ tài liệu và mã nguồn tham khảo được ghi rõ trong báo cáo.',
'Các số liệu thực nghiệm được trích từ các tệp kết quả, checkpoint và nhật ký huấn luyện có thể kiểm tra lại. Báo cáo chỉ sử dụng năm mô hình đã hoàn tất huấn luyện và đánh giá test, phân biệt rõ kết quả validation với test; không sử dụng tầng LLM hậu xử lý để tính điểm nhận dạng của các mô hình.',
'Chúng em chịu trách nhiệm về nội dung tổng hợp, cách trình bày và các nhận định trong phạm vi dữ liệu đã kiểm chứng. Báo cáo không khẳng định các kiến trúc điều chỉnh trong project là bản tái hiện nguyên vẹn của các mô hình trong bài báo gốc.')
add('Hưng Yên, tháng 12 năm 2026',center=True)
add('Sinh viên thực hiện',center=True,bold=True)
p=add('Lương Bảo Long                         Lương Trung Chiến',center=True)
p.paragraph_format.space_before=Pt(48)

front('LỜI CẢM ƠN')
body('Chúng em xin gửi lời cảm ơn tới các thầy cô Trường Đại học Sư phạm Kỹ thuật Hưng Yên và bộ môn Khoa học máy tính đã cung cấp kiến thức nền tảng về trí tuệ nhân tạo, học máy và xử lý dữ liệu. Những kiến thức đó giúp chúng em tiếp cận bài toán nhận dạng chữ viết tay tiếng Việt một cách có hệ thống.',
'Chúng em trân trọng cảm ơn giảng viên giảng dạy học phần Trí tuệ nhân tạo đã định hướng việc vận dụng lý thuyết vào bài toán thực nghiệm. Nhóm cũng ghi nhận đóng góp của các tác giả bộ dữ liệu UIT-HWDB, các công trình về CTC, CRNN, mạng tích chập theo thời gian và Transformer, cùng cộng đồng phát triển PaddlePaddle và các thư viện mã nguồn mở.',
'Báo cáo được hoàn thiện theo các kết quả có tại thời điểm chốt số liệu. Do hạn chế về thời gian, tài nguyên GPU và độ đa dạng của dữ liệu kiểm thử, đề tài còn những điểm cần tiếp tục đánh giá. Chúng em mong nhận được ý kiến góp ý để cải thiện mô hình và cách tổ chức thực nghiệm.',
'Chúng em xin trân trọng cảm ơn!')

front('TÓM TẮT ĐỀ TÀI')
body('Đề tài xây dựng hệ thống OCR chuyển ảnh chữ viết tay tiếng Việt thành văn bản Unicode. Khác với phân loại văn bản có đầu vào đã là chữ số hóa, hệ thống phải đồng thời học nét bút, dấu phụ, dấu thanh, vị trí ký tự và quan hệ giữa các vùng ảnh. Phạm vi thực nghiệm bao gồm ảnh từ, ảnh dòng và ảnh đoạn văn từ UIT-HWDB.',
'Project sử dụng toàn bộ 119.162 ảnh của snapshot dữ liệu hiện hành. Các mô hình được khởi tạo ngẫu nhiên, tiền huấn luyện 5 epoch trên ảnh từ rồi học 60 epoch joint trên ảnh dòng và ảnh đoạn. Năm kiến trúc được đối chiếu gồm CRNN–BiLSTM, CRNN–BiGRU, ContextHTR, CNN–TCN và HTR–ConvText. Bốn mô hình đầu học trực tiếp từ ảnh–nhãn; HTR–ConvText có thêm mục tiêu ngữ cảnh do LLM tạo từ phần dữ liệu train, nhưng không cần LLM khi suy luận.',
'Cả năm mô hình trong báo cáo đã hoàn tất huấn luyện và đánh giá test tại thời điểm chốt số liệu ngày 08/12/2026. Test macro CER tốt nhất là 12,82% của CRNN–BiLSTM. CNN–TCN có CER thấp nhất trên ảnh dòng, đạt 6,94%. Các kết quả được đo bằng greedy CTC, không dùng LLM hậu xử lý. Đây là kết quả của một lần chạy trên cách chia dữ liệu của project, chưa phải kết luận về độ vượt trội có ý nghĩa thống kê hay kết quả tốt nhất trên benchmark gốc.')
caption('Bảng 0.1: Thông tin sinh viên thực hiện')
table(['Họ và tên','Mã sinh viên','Lớp'],[['Lương Bảo Long','12424022','12424TN'],['Lương Trung Chiến','12424041','12424TN']],[7,4,4.5])

front('MỤC LỤC')
p=add('',style='Normal');p.paragraph_format.first_line_indent=Cm(0);field(p,'TOC \\o "1-1" \\t "Mục lớn,2" \\h \\z')
front('DANH SÁCH BẢNG')
p=add('',style='Normal');p.paragraph_format.first_line_indent=Cm(0);field(p,'TOC \\h \\z \\t "Bảng,1"')
front('DANH SÁCH HÌNH ẢNH')
p=add('',style='Normal');p.paragraph_format.first_line_indent=Cm(0);field(p,'TOC \\h \\z \\t "hình,1"')

head('CHƯƠNG 1: CƠ SỞ LÝ THUYẾT VÀ BÀI TOÁN OCR')
head('1.1. Tổng quan và ý nghĩa của đề tài',2)
body('Nhận dạng ký tự quang học, thường viết tắt là OCR (Optical Character Recognition), là quá trình chuyển thông tin chữ trong ảnh thành chuỗi ký tự máy tính có thể lưu trữ, tìm kiếm và chỉnh sửa. Đối với chữ viết tay, thuật ngữ HTR (Handwritten Text Recognition) nhấn mạnh sự biến thiên của nét bút và phong cách người viết. Trong báo cáo này, OCR được dùng làm tên chung của ứng dụng, còn các mô hình thực nghiệm là bộ nhận dạng chữ viết tay ngoại tuyến.',
'Tiếng Việt sử dụng chữ Latin nhưng có hệ thống dấu thanh và dấu phụ dày đặc. Một dấu nhỏ có thể làm thay đổi ký tự hoặc cả nghĩa của từ, trong khi ảnh chụp, cắt xén hay thay đổi độ phân giải dễ làm mất dấu. Chữ viết tay còn có nét nối, nghiêng, đậm nhạt và khoảng cách không đều. Vì vậy, một chuỗi đầu ra trôi chảy chưa đủ chứng minh hệ thống đã đọc đúng nội dung trên giấy.',
'Đề tài hướng tới số hóa ghi chép, hỗ trợ nhập liệu và tạo một môi trường đối chiếu các kiến trúc học máy. Mục tiêu kỹ thuật là giảm lỗi ký tự và lỗi từ bằng mô hình học trực tiếp từ ảnh. Tầng ngôn ngữ trong demo được xem là chức năng hỗ trợ riêng; điểm đánh giá học thuật phải phản ánh năng lực của bộ nhận dạng ảnh trước bước hỗ trợ đó.')
head('1.2. Phát biểu bài toán và phạm vi',2)
body('Đầu vào là ảnh ngoại tuyến chứa một từ, một dòng hoặc một đoạn chữ viết tay tiếng Việt. Đầu ra là chuỗi Unicode theo đúng thứ tự đọc, gồm chữ cái, chữ số, dấu câu và khoảng trắng thuộc bảng ký tự đã định nghĩa. Độ dài chuỗi không cố định và không có nhãn vị trí cho từng ký tự. Mỗi mẫu huấn luyện chỉ gồm đường dẫn ảnh và bản chép đầy đủ tương ứng.',
'Với ảnh từ và ảnh dòng, mô hình xử lý trực tiếp chuỗi đặc trưng dọc theo chiều ngang ảnh. Với ảnh đoạn, pipeline tách các dải chữ bằng phép chiếu lượng mực trên trục đứng, nhận dạng lần lượt và ghép logits để học với toàn bộ bản chép đoạn. Phạm vi hiện tại chưa bao gồm bố cục trang tài liệu phức tạp, bảng biểu, công thức toán viết tay hay phát hiện vùng chữ trong một trang bất kỳ.',
'Đầu ra mong muốn là bản chép trung thực, không phải bản dịch sang ngôn ngữ khác và cũng không phải diễn đạt lại bằng từ đồng nghĩa. Đặc biệt, tên riêng, số liệu và thuật ngữ phải được giữ theo chứng cứ ảnh. Khi mô hình không chắc chắn, giao diện cần tạo điều kiện cho người sử dụng kiểm tra lại thay vì tự bổ sung một câu có vẻ hợp lý.')
formula('ŷ = arg maxᵧ Pθ(y | I)')
body('Trong đó I là ảnh đầu vào, y là chuỗi ký tự, θ là các tham số học được và ŷ là dự đoán của mô hình. Biểu thức mô tả mục tiêu suy luận; thuật toán greedy CTC trong project là một cách xấp xỉ thực dụng, không đảm bảo luôn tìm đúng chuỗi có xác suất tổng lớn nhất.')
head('1.3. Cơ sở mô hình hóa ảnh và chuỗi',2)
head('1.3.1. Trích xuất đặc trưng bằng CNN',3)
body('Mạng nơ-ron tích chập (CNN) sử dụng các bộ lọc học được để phát hiện cấu trúc cục bộ như cạnh, nét cong, nét giao và chấm dấu. Các lớp liên tiếp kết hợp đặc trưng từ mức điểm ảnh lên mức cấu trúc ký tự. Ở bộ nhận dạng cơ sở của project, năm khối CNN biến ảnh xám cao 80 pixel thành một chuỗi vector đặc trưng 256 chiều.',
'Chiều ngang được giữ thành trục thời gian của chuỗi. Do chiều rộng ảnh khác nhau, các ảnh được bổ sung padding trong từng batch. Nếu vùng padding tham gia thống kê chuẩn hóa, một ảnh có thể cho dự đoán khác nhau chỉ vì được ghép với ảnh dài hơn. Project xử lý vấn đề này bằng mặt nạ chiều dài và chuẩn hóa chỉ trên các vùng hợp lệ; đây là một sửa lỗi tính đúng đắn của pipeline, không phải một mô hình ngôn ngữ.')
head('1.3.2. Mô hình hồi quy hai chiều LSTM và GRU',3)
body('CRNN kết hợp CNN trích xuất đặc trưng, mạng hồi quy mô hình hóa chuỗi và cơ chế chép ký tự. Công trình của Shi, Bai và Yao [3] là cơ sở tham khảo cho cách tổ chức này. Cài đặt trong project là một mạng gọn được kiểm soát chung dữ liệu và tiền xử lý, không được xem là bản sao đầy đủ cấu hình benchmark trong bài báo.',
'LSTM duy trì trạng thái ô nhớ và các cổng điều khiển để khai thác phụ thuộc tuần tự. BiLSTM chạy theo cả hai hướng, cho phép mỗi vị trí ảnh sử dụng thông tin từ bên trái và bên phải. GRU dùng trạng thái và cơ chế cổng đơn giản hơn; phiên bản BiGRU được dùng để đánh giá một phương án hồi quy có số tham số thấp hơn. Cả hai nhận đặc trưng ảnh, không nhận bản chép tham chiếu khi suy luận.')
head('1.3.3. TCN và self-attention',3)
body('Temporal Convolutional Network (TCN) mô hình hóa chuỗi bằng tích chập một chiều. Tích chập giãn nở mở rộng vùng tiếp nhận mà không cần tăng số tầng quá nhiều. Công trình của Bai, Kolter và Koltun [4] gợi ý khả năng dùng mạng tích chập cho các bài toán chuỗi. Trong project, TCN gồm bốn khối dư có dilation 1, 2, 4 và 8, sử dụng ngữ cảnh hai phía vì ảnh đầu vào đã có đầy đủ.',
'Self-attention tính quan hệ giữa các vị trí trong chuỗi đặc trưng. Theo cơ chế attention [5], các phép chiếu query, key và value tạo trọng số chú ý để tổng hợp thông tin. Trong ContextHTR, hai khối visual attention được đặt sau BiLSTM, với kích thước đặc trưng 256 và bốn head. Token đầu vào là vector từ ảnh, không phải lời nhắc văn bản gửi tới một API sinh ngôn ngữ.')
formula('Attention(Q, K, V) = softmax(QKᵀ / √dₖ) V')
body('Các vị trí padding được loại khỏi phép tính trọng số chú ý. Cách mã hóa vị trí sin–cos cung cấp thứ tự cho chuỗi ảnh. ContextHTR kết hợp self-attention sau BiLSTM với các khối dư trong CNN để khai thác ngữ cảnh thị giác; thông tin này được học từ ảnh và không cần bản chép tham chiếu khi suy luận.')
head('1.4. Hàm mất mát và giải mã CTC',2)
body('Connectionist Temporal Classification (CTC) cho phép học từ ảnh và bản chép mà không cần biết ranh giới của từng ký tự [2]. Mạng dự đoán một phân phối trên bảng ký tự cộng thêm ký hiệu blank ở mỗi bước thời gian. Nhiều đường đi theo thời gian có thể tạo ra cùng một chuỗi sau khi gộp ký tự lặp liên tiếp và loại blank; xác suất chuỗi là tổng xác suất của những đường đi hợp lệ đó.')
formula('LCTC = − log ∑π: B(π)=y Pθ(π | I)')
body('Trong biểu thức trên, π là một đường đi theo các bước thời gian, B là phép gộp CTC và y là bản chép đích. Điều kiện đủ số bước thời gian phải được kiểm tra, đặc biệt khi có ký tự lặp trong nhãn. Project không kéo giãn chiều rộng dựa vào nhãn khi suy luận; kích thước ảnh luôn được xác định từ hình học của ảnh.',
'Greedy decoding chọn lớp có điểm lớn nhất ở từng bước, sau đó áp dụng phép gộp CTC. Ví dụ đường đi “b, b, blank, é” cho kết quả “bé”. Để tạo hai ký tự giống nhau liên tiếp, đường đi cần có blank hoặc một cách căn chỉnh phân biệt phù hợp. Bảng điểm trong báo cáo sử dụng cùng greedy CTC để tránh lợi thế từ bộ từ điển hay bộ sửa ngôn ngữ.')
head('1.5. Ngữ cảnh trong huấn luyện và hậu xử lý demo',2)
body('Project có hai cách dùng thông tin ngữ cảnh với mục đích khác nhau. Thứ nhất, HTR–ConvText dùng mô tả ngữ cảnh được tạo từ các bản chép thuộc tập train như một mục tiêu phụ trợ. Mạng dự đoán vector ngữ cảnh từ đặc trưng ảnh và học thêm một hàm mất mát tương đồng. Khi suy luận, không có LLM, nhãn hay vector ngữ cảnh tham chiếu được cấp vào mô hình.',
'Thứ hai, demo có thể sử dụng embedding và một API LLM để chọn giữa các ứng viên OCR. LLM chỉ nhận văn bản OCR, danh sách ứng viên, điểm tương đồng và ngữ cảnh truy hồi từ dữ liệu train. API không nhận ảnh. Backend buộc câu trả lời tham chiếu ID ứng viên hợp lệ và giữ OCR gốc nếu cấu hình thiếu, hết quota hoặc phản hồi không đạt yêu cầu.',
'Tương đồng ngữ nghĩa cao không chứng minh chữ trong ảnh đúng. Vì vậy, một từ đồng nghĩa không được tự động thay cho từ đã viết chỉ để câu tự nhiên hơn. Hai cơ chế ngữ cảnh nói trên được phân biệt xuyên suốt báo cáo: mục tiêu phụ trợ của ConvText là một phần của thực nghiệm huấn luyện, còn hậu xử lý LLM của web không tham gia các chỉ số test.')

head('CHƯƠNG 2: DỮ LIỆU VÀ PHƯƠNG PHÁP TRIỂN KHAI')
head('2.1. Bộ dữ liệu UIT-HWDB và snapshot sử dụng',2)
body('UIT-HWDB là bộ dữ liệu phục vụ nghiên cứu nhận dạng chữ viết tay tiếng Việt. Bài báo của Nguyen, Vo và Nguyen [1] giới thiệu phương pháp chuyển dữ liệu nét bút thành ảnh có những đặc tính cần thiết cho nhận dạng ngoại tuyến. Dữ liệu có nhiều mức cắt như từ, dòng và đoạn. Báo cáo sử dụng dữ liệu có trong project; các thống kê dưới đây thuộc snapshot đã được chuẩn bị cho đợt full corpus hiện tại, không tự động đồng nhất với mọi thiết lập trong bài báo gốc.',
'Mỗi ảnh được ghép với nhãn chép tương ứng trong các tệp label.json, sau đó chuyển thành manifest JSONL thống nhất. Manifest lưu đường dẫn, mức dữ liệu, bản chép, tài liệu nguồn, nhóm nguồn, checksum ảnh và split. Tệp summary.json ghi tổng số ảnh và hash các manifest, giúp phát hiện thay đổi dữ liệu trước khi chạy lại hoặc resume.')
caption('Bảng 2.1: Số lượng ảnh theo mức dữ liệu và tập chia')
table(['Mức dữ liệu','Train','Validation','Test','Tổng'],[[{'word':'Từ','line':'Dòng','paragraph':'Đoạn'}[k],f'{SUMMARY["split_counts"]["train"][k]:,}',f'{SUMMARY["split_counts"]["val"][k]:,}',f'{SUMMARY["split_counts"]["test"][k]:,}',f'{SUMMARY["total_by_kind"][k]:,}'] for k in ('word','line','paragraph')]+[['Tổng','89.949','9.778','19.435','119.162']],[3.5,3,3,3,3])
body('Snapshot có 119.162 ảnh: 110.745 ảnh từ, 7.273 ảnh dòng và 1.144 ảnh đoạn. Không có ảnh bị loại khỏi snapshot full corpus này. “Dùng full dataset” ở đây có nghĩa là tất cả ảnh đều được hạch toán vào train, validation hoặc test; không có nghĩa đưa cả ảnh test vào cập nhật trọng số. Số lượng từ lớn hơn nhiều số lượng dòng và đoạn là đặc điểm phân bố của dữ liệu, cần được xét khi diễn giải chỉ số tổng hợp.')
figure(ASSETS/'split_ratio.png','Hình 2.1: Tỷ lệ train, validation và test theo từng mức ảnh')
head('2.2. Chia dữ liệu theo nhóm nguồn và kiểm soát rò rỉ',2)
body('Ảnh từ, dòng và đoạn có thể được cắt từ cùng một tài liệu. Nếu chia ngẫu nhiên ở mức ảnh mà không kiểm tra nguồn, một câu trong test có thể xuất hiện dưới dạng ảnh từ trong train. Project dùng cùng một sơ đồ nhóm nguồn cho cả ba mức; các nhóm tài liệu gần trùng và ảnh trùng checksum được hợp nhất trước khi xác định split.',
'Khi một nhóm có quan hệ với dữ liệu test gốc, cả nhóm được giữ ở phía test; các ảnh liên quan không bị bỏ đi để làm đẹp số lượng và không được đưa vào train. Sau hợp nhất, dữ liệu có 70 nhóm train, 8 nhóm validation và 5 nhóm test. Đây là số nhóm nguồn của quy trình, không phải số người viết đã được xác minh. Hai phép kiểm tra bắt buộc là không có group và không có checksum ảnh xuất hiện ở nhiều split.',
'Một số ảnh thuộc thư mục lịch sử train_data vẫn có thể nằm trong manifest test sau khi tách theo nhóm nguồn. Tên thư mục không phải tiêu chí quyết định split; manifest đã khóa mới là nguồn xác định. Việc lưu original_partition và document giúp truy vết nguồn gốc, tránh hiểu sai khi đọc các ví dụ trong kết quả.',
'Đánh giá theo nhóm nguồn giảm một dạng rò rỉ nội dung, nhưng chưa chứng minh tách biệt hoàn toàn theo người viết hay mọi quan hệ ngữ nghĩa. Báo cáo không tuyên bố kết quả trên một tập người viết độc lập mới. Hướng kiểm tra người viết và ảnh chụp thực tế ngoài bộ dữ liệu được để trong phần phát triển tiếp theo.')
head('2.3. Tiền xử lý ảnh và nhãn tiếng Việt',2)
body('Ảnh được đọc ở dạng thang xám, giữ tỷ lệ chiều rộng/chiều cao khi đưa về chiều cao 80 pixel. Ảnh từ có giới hạn rộng 384 pixel, ảnh dòng và mỗi dải của ảnh đoạn có giới hạn rộng 1.536 pixel. Chiều rộng được làm phù hợp với hệ số giảm kích thước của mạng để tạo chiều dài chuỗi đặc trưng. Không dùng bản chép để chọn crop hoặc đoán kích thước cần thiết cho dự đoán.',
'Nhãn được chuẩn hóa Unicode NFC và gộp khoảng trắng liên tiếp. Pipeline giữ nguyên chữ hoa, dấu tiếng Việt, chữ số và dấu câu trong phạm vi bảng mã. Không thực hiện loại stopword, stemming hay lemmatization, vì các phép xử lý đó làm thay đổi nội dung cần chép. Bảng ký tự của đợt chạy này có 211 ký hiệu, cộng thêm lớp blank của CTC.',
'Các kiểm tra dữ liệu gồm ảnh giải mã được, nhãn không rỗng, tập khóa label.json phù hợp tệp ảnh, ký tự không nằm ngoài bảng mã và số bước CTC đủ cho nhãn. Kiểm tra checksum và cấu trúc không tương đương với việc con người đã đối chiếu từng bản chép. Sai nhãn còn có thể tồn tại; việc đánh giá phải ghi nhận giới hạn đó thay vì quy toàn bộ sai số cho mô hình.')
caption('Bảng 2.2: Các trường chính trong manifest dữ liệu')
table(['Trường','Kiểu','Vai trò'],[['path','Chuỗi','Đường dẫn ảnh; được thay theo môi trường local/Kaggle.'],['text','Chuỗi Unicode','Nhãn bản chép sau chuẩn hóa NFC và khoảng trắng.'],['kind','word/line/paragraph','Mức dữ liệu dùng để chọn pipeline.'],['document, group','Chuỗi','Nguồn tài liệu và nhóm chung giữa ba mức.'],['split','train/val/test','Vai trò đã khóa trong thực nghiệm.'],['image_sha256','Chuỗi hash','Phát hiện ảnh trùng và truy vết nội dung.']],[3.2,4,8.3])
head('2.4. Sửa lỗi padding và chuẩn hóa theo chiều dài hợp lệ',2)
body('Các ảnh trong cùng batch thường không cùng chiều rộng. Pipeline bổ sung một nền padding tới chiều rộng lớn nhất rồi dùng lengths để chỉ ra số bước hợp lệ của mỗi ảnh. Nếu GroupNorm hoặc các phép trộn đặc trưng nhìn thấy vùng padding như ảnh thật, thay đổi thành phần batch có thể thay đổi thống kê và dự đoán, ngay cả khi trọng số không đổi.',
'Bộ nhận dạng mới tạo mặt nạ không gian cho các lớp CNN và mặt nạ thời gian cho các lớp chuỗi. Masked GroupNorm chỉ tính thống kê trên miền ảnh hợp lệ; các vị trí ngoài chiều dài được đưa về trạng thái không tác động tới chuỗi. Batch được nhóm theo chiều rộng ảnh thực tế để giảm padding; nhãn không được sử dụng để chọn cách ghép batch khi đánh giá.',
'Sau khi chọn checkpoint tốt nhất theo validation, chương trình so sánh dự đoán theo batch thông thường với suy luận batch 1. Nếu có khác biệt, quá trình không đánh dấu kết quả là hoàn tất. Năm mô hình đã đánh giá trong báo cáo đều có batch_single_mismatches bằng 0. Điều này xác nhận tính nhất quán của phép suy luận trong kiểm tra đã thực hiện, không tự nó chứng minh độ chính xác nhận dạng cao.')
head('2.5. Nhận dạng đoạn văn với CTC toàn bản chép',2)
body('Ép cả đoạn nhiều dòng thành một ảnh cao 80 pixel sẽ làm mất cấu trúc đọc và chi tiết nét bút. Pipeline hiện tại xác định các dải chữ theo phép chiếu mực ngang của chính ảnh, chuẩn hóa từng dải rồi chạy cùng một mạng nhận dạng. Logits được ghép theo thứ tự trên xuống dưới, kèm các bước blank và dấu cách ở biên để biểu diễn chuỗi đọc của đoạn.',
'Toàn bộ bản chép đoạn được sử dụng trong một hàm mất mát CTC, không suy diễn nhãn dòng từ nhãn đoạn và không dùng nội dung bản chép để quyết định biên tách. Do đó, gradient của đoạn vẫn cập nhật các tham số mạng nhận dạng trên các dải ảnh. Tuy nhiên, thuật toán tách dải là cố định; hệ thống này chưa phải mô hình học bố cục trang đầu-cuối như các phương pháp attention dọc chuyên biệt.',
'Một số đoạn có nhãn dài vượt khả năng của kernel warp-CTC CUDA trong kiểm tra dung lượng. Project chuyển riêng phép tính CTC cho ảnh đoạn sang CPU và dùng cầu nối autograd để trả đạo hàm về GPU. CNN, phần mô hình hóa chuỗi và optimizer vẫn chạy trên GPU. Cách làm giữ đầy đủ nhãn đoạn nhưng gây chi phí truyền dữ liệu và tính toán; không được diễn giải là mọi phép toán đều chạy trên T4.',
'Việc tách dải có thể bỏ dấu nhỏ, gộp hai dòng gần nhau hoặc tạo sai thứ tự ở ảnh khó. Các lỗi này được tính trong CER/WER của mức paragraph. Hướng phát triển là đánh giá một mô hình tách dòng có học hoặc mô hình bố cục chuyên dụng, dùng cùng split để đo phần sai số thực sự giảm được.')
figure(ASSETS/'pipeline.png','Hình 2.2: Pipeline nhận dạng và ranh giới đánh giá OCR thuần')
head('2.6. Năm kiến trúc được đối chiếu',2)
body('Các kiến trúc chia sẻ bảng mã, phép chuẩn hóa, pipeline đoạn và cách tính chỉ số. Mỗi mô hình được khởi tạo ngẫu nhiên, không nạp trọng số CRNN/SVTR cũ làm khởi đầu của đợt full corpus. Điều này khác với các lần fine-tune thử nghiệm lịch sử trong project và giúp việc đối chiếu của đợt chạy hiện tại rõ ràng hơn.')
caption('Bảng 2.3: Kiến trúc và số tham số của năm mô hình')
arch=[('crnn_lstm_v1','CNN 5 khối; BiLSTM 2 tầng, hidden 128 mỗi chiều; head CTC.'),('crnn_gru_v1','CNN 5 khối; BiGRU 2 tầng, hidden 128 mỗi chiều; head CTC.'),('context_htr_v1','CNN thêm 2 khối dư; BiLSTM; 2 khối visual attention; CTC.'),('cnn_tcn_v1','CNN; 4 khối TCN hai phía, dilation 1/2/4/8; CTC.'),('htr_convtext_v1','CNN–TCN; dự đoán ngữ cảnh 384 chiều, projection/gate; CTC.')]
table(['Mô hình','Thành phần chính','Tham số'],[[NAMES[m],a,f'{records[m]["provenance"]["parameters"]:,}'] for m,a in arch],[3.8,8.8,2.9])
body('CRNN–BiLSTM là đường cơ sở trực tiếp cho mô hình hóa chuỗi hai chiều. CRNN–BiGRU thay LSTM bằng GRU trong khi giữ phần ảnh và cách đánh giá. CNN–TCN loại bỏ mạng hồi quy, thay bằng các phép tích chập một chiều. Cả ba kiến trúc học quan hệ chuỗi từ đặc trưng ảnh và xuất phân phối ký tự bằng head CTC.',
'ContextHTR bổ sung độ sâu thị giác bằng các nhánh residual và trộn thông tin chuỗi bằng hai khối attention sau BiLSTM. Tên “context” ở đây chỉ ngữ cảnh học từ ảnh. Các nhánh residual được khởi tạo để không gây thay đổi đột ngột lúc bắt đầu; trong thực nghiệm full corpus, tất cả tham số sau đó được tối ưu từ cùng quy trình khởi tạo ngẫu nhiên.',
'HTR–ConvText kế thừa phần CNN–TCN và thêm bộ dự đoán ngữ cảnh. Đặc trưng theo thời gian được gộp có mask, chiếu sang 384 chiều và chuẩn hóa. Vector dự đoán được chiếu trở lại 256 chiều, trộn vào đặc trưng chuỗi bằng cổng sigmoid. Mạng có thể sử dụng thông tin toàn ảnh do chính nó dự đoán trong khi vẫn xuất phân phối ký tự CTC.')
head('2.7. Mục tiêu ngữ cảnh phụ trợ của HTR–ConvText',2)
body('Tập mục tiêu ngữ cảnh gồm 185 mô tả tài liệu train được tạo bằng API claude-sonnet-4-6 từ các bản chép thuộc manifest train. Không gửi ảnh tới API trong bước tạo ngữ cảnh này. Các mô tả được mã hóa thành vector chuẩn hóa 384 chiều bằng bộ mã hóa văn bản, theo hướng biểu diễn ngữ nghĩa câu [6]; hash tệp mô tả và vector được lưu trong metadata để đối chiếu khi huấn luyện.',
'Hàm mất mát của ConvText gồm CTC và một thành phần kéo vector dự đoán từ ảnh gần với vector mục tiêu, với trọng số ngữ cảnh 0,05 trong cấu hình đang chạy. Khi suy luận, mô hình tự tạo vector từ ảnh; không nạp vector của đáp án hoặc truy hồi nhãn test. Các mô hình còn lại không dùng các mục tiêu ngữ cảnh này.')
formula('L = LCTC + 0,05 × Lcontext')
body('Thiết kế này là một giả thuyết thực nghiệm: ngữ cảnh tài liệu có thể hỗ trợ biểu diễn ảnh, nhưng cũng có thể quá thô đối với một crop từ riêng lẻ. Mô tả do LLM tạo có thể làm mất chi tiết hoặc nhấn mạnh nội dung không quan sát được trong crop. Vì vậy, chỉ kết quả đối chiếu trên test mới cho biết thiết kế có lợi trong cấu hình này hay không; không suy luận ưu thế chỉ từ việc bổ sung LLM.')
head('2.8. Cấu hình và tổ chức huấn luyện',2)
body('Đợt train full corpus sử dụng seed 20261202, 5 epoch trên toàn bộ 83.614 ảnh từ train, sau đó 60 epoch joint. Mỗi epoch joint đi qua đúng 5.475 ảnh dòng và 860 ảnh đoạn train. Mẫu word vẫn được đánh giá ở validation và test, nhưng không được trộn lại vào gradient của giai đoạn joint. Đặc điểm này giúp giải thích nguy cơ quên đặc trưng word khi tinh chỉnh quá lâu trên line/paragraph.',
'Microbatch word là 16 với tích lũy gradient 3 bước; line là 4, paragraph là 1, giai đoạn joint tích lũy 2 bước. Mất mát được chuẩn hóa theo độ dài nhãn và lấy trọng số theo số mẫu trong từng cửa sổ tích lũy. AMP giảm bộ nhớ; AdamW, gradient clipping và warmup/cosine điều khiển quá trình cập nhật. Các mô hình có số tham số khác nhau, nên cùng số epoch chưa đồng nghĩa cùng chi phí tính toán.')
caption('Bảng 2.4: Cấu hình chung của đợt full corpus')
table(['Hạng mục','Thiết lập'],[['Dữ liệu và ký tự','119.162 ảnh được hạch toán; 211 ký hiệu + blank CTC.'],['Khởi tạo và seed','Trọng số ngẫu nhiên; seed 20261202.'],['Lịch huấn luyện','5 epoch word → 60 epoch joint line + paragraph.'],['Kích thước đầu vào','Cao 80; rộng tối đa 384 (word), 1.536 (line/dải đoạn).'],['Optimizer','AdamW; weight decay 0,0001; clip global norm 5.'],['Learning rate cơ sở','0,0003 ở word; 0,0002 ở joint; warmup/cosine.'],['Microbatch/tích lũy','Word 16/3; line 4, paragraph 1; joint tích lũy 2.'],['Chọn checkpoint','Macro CER validation thấp nhất trong giai đoạn joint.'],['Giải mã để đánh giá','Greedy CTC; không LLM hậu xử lý, không language decoder.'],['Môi trường đám mây','Paddle GPU 3.2.2; hai Tesla T4, mỗi model trên một GPU.']],[5.0,10.5])
body('Pipeline được chuẩn bị và kiểm tra trên GPU RTX 2070 Super tại máy local, sau đó chuyển các phiên chính sang Kaggle T4 để chạy tối đa hai mô hình đồng thời. Mỗi phiên lưu checkpoint sau một epoch đầy đủ, bao gồm trọng số, optimizer, AMP scaler và lịch sử; nếu phải chuyển phiên, mẫu của epoch chưa hoàn thành được chạy lại từ mốc đã lưu.',
'Kaggle có hàng đợi và hạn mức theo tuần, nên thời gian lịch không phản ánh số giờ mô hình thực sự tính toán. Điều phối lưu trạng thái, upload checkpoint riêng tư, ghim version dữ liệu và kiểm tra SHA-256 trước resume. Lỗi upload, DNS hoặc chậm cấp GPU được phân biệt với lỗi mô hình; checkpoint không bị thay bằng một thực nghiệm khác để báo tiến độ cao hơn.')

head('CHƯƠNG 3: THỰC NGHIỆM, ĐÁNH GIÁ VÀ ỨNG DỤNG')
head('3.1. Chỉ số và quy tắc đánh giá',2)
body('Bài toán OCR sinh chuỗi có độ dài thay đổi. Accuracy của một bộ phân loại nhiều lớp không đủ mô tả lỗi chép chữ. Báo cáo dùng Character Error Rate (CER), Word Error Rate (WER), tỷ lệ khớp hoàn toàn và macro CER giữa ba mức dữ liệu. Tất cả chỉ số được tính sau cùng phép chuẩn hóa Unicode/khoảng trắng, không loại bỏ dấu hoặc thay chữ hoa nhằm làm giảm lỗi.',
'CER sử dụng khoảng cách Levenshtein ở mức ký tự. Số lỗi gồm thay thế, xóa và chèn, được cộng trên toàn tập rồi chia cho tổng ký tự tham chiếu. WER áp dụng cùng nguyên lý cho các token được tách bằng khoảng trắng. Trong tiếng Việt, token theo khoảng trắng thường gần với âm tiết; vì vậy WER ở báo cáo này không nên bị hiểu là đánh giá từ vựng sau phân đoạn ngôn ngữ học.')
formula('CER = (Schar + Dchar + Ichar) / Nchar')
formula('WER = (Sword + Dword + Iword) / Nword')
body('Exact match là tỷ lệ ảnh có dự đoán trùng toàn bộ bản chép. Với đoạn dài, chỉ một ký tự sai cũng khiến mẫu không được tính khớp hoàn toàn, nên chỉ số này dễ thấp dù CER có thể chấp nhận được. CER hoặc WER có thể lớn hơn 100% nếu mô hình chèn quá nhiều; không nên thay bằng 100% trừ đi một accuracy không cùng định nghĩa.')
formula('Macro CER = (CERword + CERline + CERparagraph) / 3')
body('Macro CER cho mỗi mức dữ liệu một trọng số bằng nhau, tránh số lượng ảnh từ áp đảo hoàn toàn ảnh dòng và đoạn. Tuy nhiên, cách tổng hợp này cũng có thể chọn một checkpoint có word tốt nhưng line chưa tốt nhất. Checkpoint được chọn duy nhất bằng validation; điểm test chỉ được đọc sau khi lịch train và lựa chọn hoàn tất, không dùng để chọn epoch hoặc đổi siêu tham số.')
head('3.2. Các thực nghiệm đã hoàn tất và lựa chọn checkpoint',2)
body('Báo cáo sử dụng kết quả của năm mô hình đã hoàn tất huấn luyện và được xác minh tới ngày 08/12/2026. Mỗi mô hình đã chạy đủ 5 epoch word và 60 epoch joint, vượt kiểm tra tính nhất quán giữa batch thông thường và batch 1, đồng thời đánh giá đầy đủ ba mức dữ liệu test. Danh sách mô hình, đồ thị và các bảng chỉ số thống nhất theo cùng phạm vi năm thực nghiệm này.')
caption('Bảng 3.1: Lịch huấn luyện đã hoàn tất và checkpoint tốt nhất theo validation')
table(['Mô hình','Word / joint','Epoch chọn','Macro CER val (%)'],[[NAMES[m],'5 / 60',records[m]['best']['epoch'],f'{records[m]["best"]["macro_cer"]*100:.2f}'] for m in MODELS],[4.5,3.2,3.1,4.7])
body('Checkpoint của từng mô hình được chọn độc lập với epoch cuối. Chẳng hạn ContextHTR chọn epoch 9, BiLSTM chọn epoch 28 và ConvText chọn epoch 52. Việc chạy đủ lịch không bắt buộc sử dụng trọng số ở epoch 60 cho bước test. Tất cả số liệu test trong báo cáo được tính từ checkpoint được chọn bằng macro CER validation thấp nhất.')
figure(ASSETS/'learning_curves.png','Hình 3.1: Macro CER validation theo epoch joint của ba mô hình')
head('3.3. Kết quả trên tập test',2)
body('Tập test gồm 18.020 ảnh từ, 1.224 ảnh dòng và 191 ảnh đoạn, theo cùng manifest và quy tắc chuẩn hóa cho các mô hình. Tệp kết quả có số lỗi ký tự, số lỗi token, dự đoán từng ảnh và checksum checkpoint. Bảng 3.2 chỉ sử dụng những model đã có cờ official_test_evaluated và các hash khớp; số liệu không lấy từ bảng tham chiếu CRNN/SVTR cũ của giao diện.')
caption('Bảng 3.2: CER test theo mức dữ liệu và macro CER (%)')
table(['Mô hình','Word','Line','Paragraph','Macro'],[[NAMES[m],*[f'{records[m]["result"]["test_by_kind"][k]["cer"]*100:.2f}' for k in ('word','line','paragraph')],f'{records[m]["result"]["test_macro_cer"]*100:.2f}'] for m in completed],[4.2,2.5,2.5,3.3,3.0])
caption('Bảng 3.3: WER test theo mức dữ liệu (%)')
table(['Mô hình','Word','Line','Paragraph'],[[NAMES[m],*[f'{records[m]["result"]["test_by_kind"][k]["wer"]*100:.2f}' for k in ('word','line','paragraph')]] for m in completed],[5.6,3.3,3.3,3.3])
caption('Bảng 3.4: Tỷ lệ khớp hoàn toàn trên tập test (%)')
table(['Mô hình','Word','Line','Paragraph'],[[NAMES[m],*[f'{records[m]["result"]["test_by_kind"][k]["exact_match"]*100:.2f}' for k in ('word','line','paragraph')]] for m in completed],[5.6,3.3,3.3,3.3])
body('CRNN–BiLSTM đạt test macro CER 12,82%, thấp nhất trong năm mô hình đã hoàn tất; BiGRU đạt 12,89%, chỉ chênh khoảng 0,07 điểm phần trăm. BiLSTM có CER word tốt hơn, trong khi BiGRU có CER line thấp hơn. Khoảng cách nhỏ này không đủ cơ sở để kết luận BiLSTM vượt trội có ý nghĩa thống kê, do mỗi kiến trúc mới được ghi nhận một seed trong đợt chạy này.',
'ContextHTR đạt macro CER 13,44%, đứng sau hai mô hình hồi quy cơ sở ở chỉ số tổng hợp. Nó có CER paragraph thấp nhất trong nhóm hoàn tất, khoảng 14,02%, nhưng word kém hơn BiLSTM. Như vậy, bổ sung residual/attention không tự động cải thiện đồng đều mọi mức dữ liệu; lợi ích phụ thuộc mẫu ảnh và checkpoint được chọn theo macro validation.')
figure(ASSETS/'test_macro.png','Hình 3.2: Test macro CER của năm mô hình đã hoàn tất')
head('3.4. Đối chiếu TCN và mô-đun ngữ cảnh ConvText',2)
body('CNN–TCN đạt CER line 6,94%, thấp nhất trong nhóm đã đánh giá, nhưng macro CER 14,82% vì lỗi word vẫn là 23,37%. HTR–ConvText đạt macro CER 14,84%, với line 6,99%, word 23,49% và paragraph 14,04%. Hai mô hình gần nhau về kết quả tổng hợp; ConvText không vượt TCN ở word/line trong cấu hình này.',
'So sánh này chưa cô lập hoàn toàn tác dụng của LLM context: ConvText có thêm predictor, projection, cổng và số tham số lớn hơn TCN. Dù dùng cùng dữ liệu và lịch, vẫn cần ablation giữ cùng kiến trúc rồi bật/tắt loss ngữ cảnh, thử nhiều seed và khoảng tin cậy trước khi gán nguyên nhân cho một thành phần. Báo cáo chỉ kết luận thiết kế hiện tại chưa đem lại cải thiện macro CER quan sát được.',
'Ngữ cảnh được tạo ở cấp tài liệu có thể quá rộng so với ảnh từ hoặc một dải ngắn. Mục tiêu phụ trợ có nguy cơ hướng mạng vào nội dung quen thuộc thay vì tín hiệu nét chữ. Một hướng nghiên cứu là giảm trọng số hoặc chỉ dùng mục tiêu phù hợp với phạm vi crop, nhưng các thay đổi đó phải được chọn trên validation và đánh giá bằng một thực nghiệm mới, không sửa đợt đang chạy sau khi nhìn test.')
figure(ASSETS/'test_levels.png','Hình 3.3: So sánh CER test riêng cho ảnh từ, dòng và đoạn')
head('3.5. Diễn biến hội tụ và đánh đổi giữa các mức dữ liệu',2)
body('Hình 3.1 trình bày macro CER validation của CRNN–BiLSTM, CRNN–BiGRU và ContextHTR. Sau giai đoạn giảm nhanh ban đầu, chỉ số dao động hoặc cải thiện chậm. Mỗi mô hình giữ checkpoint tốt nhất theo validation, không mặc nhiên sử dụng trọng số của epoch cuối.',
'ContextHTR được chọn tại epoch 9 với macro CER validation 12,30%. Ở epoch 60, CER line còn 4,37% và paragraph còn 10,74%, nhưng CER word tăng lên 26,81%, khiến macro CER thành 13,97%. Giai đoạn joint chỉ học line và paragraph có thể làm suy giảm năng lực word; giả thuyết này cần được kiểm chứng bằng thực nghiệm replay dữ liệu.',
'Giảm train loss không bảo đảm giảm macro validation. Vì thế cần báo chỉ số riêng cho từng loại ảnh. Nếu ứng dụng ưu tiên ảnh dòng, tiêu chí chọn model phải được xác định trước một đợt đánh giá mới, không đổi checkpoint sau khi nhìn kết quả test.',
'Đợt này chưa đo chuẩn hóa tốc độ, độ trễ hoặc bộ nhớ cho năm model. Số tham số trong Bảng 2.3 không đủ để kết luận model nào nhanh nhất; cùng lịch 5+60 epoch cũng không có nghĩa cùng FLOPs hoặc thời gian GPU.')
head('3.6. Ví dụ nhận dạng và nguồn sai số',2)
body('Để gắn chỉ số với đầu ra cụ thể, hai ví dụ dưới đây được trích từ tệp test_results.json của BiLSTM, tức checkpoint được chọn ở epoch 28. Hình ảnh được lấy từ đúng đường dẫn nguồn, bản chép và dự đoán được giữ nguyên. Đây là minh họa được chọn để phân tích, không phải một mẫu ngẫu nhiên đại diện cho toàn bộ test.')
figure(ASSETS/'example-1.png','Hình 3.4: Một dòng test được CRNN–BiLSTM nhận dạng đúng hoàn toàn')
body('Bản chép: “'+good['target']+'”','Dự đoán: “'+good['prediction']+'”',
'Dòng này cho thấy mô hình có thể khôi phục các dấu phụ, dấu thanh và dấu câu trong một câu có nhiều từ. Tuy vậy, một ví dụ khớp hoàn toàn không thể thay thế tỷ lệ exact match trên toàn bộ 1.224 ảnh dòng. Đường dẫn nguồn có thể chứa train_data lịch sử nhưng mẫu được giữ ở test bởi nhóm nguồn đã khóa.')
figure(ASSETS/'example-2.png','Hình 3.5: Ví dụ lỗi dấu thanh trong dự đoán CRNN–BiLSTM')
body('Bản chép: “'+bad['target']+'”','Dự đoán: “'+bad['prediction']+'”',
'Ở ví dụ thứ hai, “bé” bị nhận thành “bế”. Câu vẫn có cấu trúc ngôn ngữ tương đối tự nhiên nhưng không còn trung thực với bản chép. Lỗi này minh họa lý do cần giữ dấu tiếng Việt trong đánh giá và không chỉ dùng độ trôi chảy của câu hoặc độ tương đồng embedding để chọn đầu ra.',
'Các nhóm lỗi cần theo dõi gồm sai dấu thanh/dấu phụ, nhầm nét gần nhau, chèn hoặc xóa khoảng trắng, tên riêng và số, ảnh bị cắt dấu, và sai tách dải ở paragraph. Việc quy lỗi cho một nhóm cụ thể cần căn chỉnh dự đoán với tham chiếu và có thể cần xem lại ảnh; các tỷ lệ theo nhóm chưa được đo đầy đủ nên không được gán số phần trăm tùy ý.')
head('3.7. Giao diện web và luồng nhận dạng',2)
body('Giao diện của project được xây dựng bằng React, TypeScript và Vite; backend Python kết hợp FastAPI/Gradio để phục vụ mô hình nhận dạng. Người dùng chọn loại ảnh, tải tệp, chạy nhận dạng và sao chép văn bản. Đường xử lý gồm kiểm tra ảnh, tiền xử lý theo provenance model, suy luận OCR, tùy chọn chọn ứng viên bằng ngữ cảnh và trả kết quả cho giao diện.',
'Ảnh chụp dưới đây minh họa vùng hiển thị kết quả của ứng dụng local tại thời điểm kiểm tra. Demo còn nạp checkpoint dòng cũ và chưa đồng bộ toàn bộ artifact Kaggle. Các bảng thực nghiệm của báo cáo được lấy từ artifact đã xác minh, không lấy từ trạng thái giao diện. Các checkpoint full corpus chỉ nên được đưa lên web sau khi kiểm tra model_type, alphabet, hash và pipeline đầu vào.')
figure(ROOT/'web-demo-report.jpg','Hình 3.6: Vùng hiển thị kết quả của demo local',width=11)
body('Để triển khai năm mô hình đã đánh giá lên web, cần đóng gói best.pdparams cùng provenance.json và result.json, đối chiếu hash rồi kiểm tra suy luận trên word/line/paragraph. Model chỉ hỗ trợ ảnh dòng không được tự động quảng bá là nhận dạng paragraph hoàn chỉnh. Báo cáo phân biệt kết quả thực nghiệm với trạng thái tích hợp của giao diện tại thời điểm kiểm tra.')
head('3.8. Hạn chế và độ tin cậy của thực nghiệm',2)
body('Thứ nhất, bộ dữ liệu có đặc điểm riêng của quá trình xây dựng UIT-HWDB. Kết quả trên ảnh chuyển từ nét bút hoặc crop đã chuẩn hóa không đại diện đầy đủ cho ảnh điện thoại có bóng, nghiêng phối cảnh, giấy kẻ ô và bố cục đa cột. Cần có tập kiểm tra ngoài nguồn dữ liệu, được khóa độc lập trước khi khẳng định khả năng dùng thực tế.',
'Thứ hai, có một lần chạy seed cho mỗi kiến trúc trong đợt này; chưa có khoảng tin cậy theo nhóm nguồn và chưa có kiểm định độ chênh giữa hai model. Chênh khoảng 0,07 điểm phần trăm giữa BiLSTM và BiGRU được báo như một quan sát, không gán nhãn vượt trội ổn định. Các bảng dùng số làm tròn hai chữ số thập phân, trong khi tệp kết quả giữ giá trị đầy đủ.',
'Thứ ba, các model dùng cùng lịch và tiền xử lý nhưng có số tham số, gradient và chi phí khác nhau. Việc chọn macro CER gây đánh đổi giữa word, line và paragraph; một model có line CER thấp nhất chưa chắc có macro tốt nhất. Pipeline tách dải cố định và CTC đoạn trên CPU cũng là yếu tố cần được tách ra trong đánh giá hiệu năng.',
'Thứ tư, dữ liệu được kiểm tra về cấu trúc và split nhưng không có bằng chứng mọi nhãn đều đã được đối chiếu thủ công với ảnh. Một lỗi nhãn có thể làm tăng CER của dự đoán đúng trên ảnh. Không sửa nhãn test trong quá trình chọn model; nếu phát hiện sai nhãn, cần lập bản ghi và tạo phiên bản benchmark riêng để bảo toàn khả năng so sánh.',
'Cuối cùng, chưa có đánh giá toàn tập chứng minh tầng LLM trên web làm giảm lỗi chép chữ. Mô-đun này có thể chọn sai khi các ứng viên OCR đều thiếu đáp án. Các kết quả hiện tại chứng minh mức hiệu năng của các checkpoint ảnh đã đánh giá, không chứng minh hệ thống hiểu đúng mọi nội dung viết tay hoặc đủ tin cậy cho dữ liệu quan trọng mà không có kiểm tra của người sử dụng.')

head('KẾT LUẬN VÀ HƯỚNG PHÁT TRIỂN')
body('Đề tài đã xây dựng pipeline nhận dạng chữ viết tay tiếng Việt từ ảnh, chuẩn bị toàn bộ snapshot UIT-HWDB ở ba mức từ, dòng và đoạn, đồng thời đối chiếu năm kiến trúc đã hoàn tất huấn luyện và đánh giá. Các thay đổi cốt lõi gồm chuẩn hóa dữ liệu thống nhất, kiểm soát chia nhóm nguồn, sửa ảnh hưởng padding tới chuẩn hóa, huấn luyện CTC với bản chép đoạn đầy đủ và tổ chức checkpoint có khả năng resume trên GPU Kaggle.',
'Cả năm mô hình đã hoàn thành 5 epoch word và 60 epoch joint, sau đó được đánh giá trên cùng các tập test. CRNN–BiLSTM có macro CER test thấp nhất, 12,82%; BiGRU đạt 12,89% với số tham số thấp hơn; CNN–TCN có line CER thấp nhất, 6,94%. Kết quả cho thấy mô hình phức tạp hơn hoặc có mục tiêu LLM phụ trợ không mặc nhiên tốt hơn đường cơ sở. HTR–ConvText đạt 14,84% macro CER test và chưa đem lại cải thiện tổng thể so với TCN trong cấu hình đã chạy.',
'Đóng góp của project nằm ở một quy trình nhận dạng có thể đối chiếu và truy vết, cùng việc phân biệt rõ năng lực OCR thuần với tính năng ngôn ngữ trong demo. Các số liệu được gắn với checkpoint, manifest và cách giải mã, bảo đảm kết luận dựa trên các thực nghiệm đã hoàn tất. Điều này tạo cơ sở cho những thay đổi mô hình tiếp theo và cho việc triển khai có kiểm tra.',
'Hướng tiếp tục trước mắt là đóng gói năm model đã đánh giá, kiểm tra suy luận và đồng bộ chúng với web demo. Các nghiên cứu tiếp theo nên thử replay ảnh word trong giai đoạn joint, ablation cùng kiến trúc cho loss ngữ cảnh, nhiều seed, khoảng tin cậy theo nhóm và tách dòng học được. Mỗi hướng cần giữ cùng split và mô tả chi phí tính toán để kết luận dựa trên phép đo.',
'Về ứng dụng, cần bổ sung tập ảnh thực tế ngoài UIT-HWDB, đánh giá riêng tên người, địa chỉ, số và dấu tiếng Việt, đồng thời thiết kế luồng hiệu đính rõ ràng. Với tầng LLM tùy chọn, tiêu chí là bản chép trung thực; mọi cải thiện cần được đo trước/sau trên một tập cố định và phải giữ đường quay lại OCR gốc khi ngữ cảnh đưa ra gợi ý không chắc chắn.')

head('PHỤ LỤC: TÁI LẬP VÀ ĐỐI CHIẾU KẾT QUẢ')
head('A.1. Cấu trúc thành phần trong project',2)
caption('Bảng A.1: Các thành phần liên quan tới đợt thực nghiệm')
table(['Thành phần','Chức năng'],[['dataset/UIT_HWDB_*','Dữ liệu ảnh và nhãn gốc ở ba mức.'],['training/prepare_full_corpus.py','Tạo manifest, kiểm tra dữ liệu và chia nhóm nguồn chung.'],['training/train_full_corpus.py','Huấn luyện word rồi joint; validation; checkpoint.'],['training/context_htr.py','Kiến trúc ContextHTR và ánh xạ model theo provenance.'],['training/baseline_models.py','Các kiến trúc cơ sở BiLSTM, BiGRU và TCN được đối chiếu.'],['training/convtext_htr.py','ConvText với predictor và gate ngữ cảnh.'],['training/full_corpus_runtime.py','Dataloader, CER/WER và CTC paragraph.'],['training/kaggle/','Đóng gói, chạy hai GPU và điều phối resume.'],['viz/backend/','API suy luận, chọn ứng viên và cấu hình backend.'],['viz/frontend/','Giao diện React/Vite.'],['docs/kaggle_progress_2026-12-07.json','Ảnh chụp trạng thái và kết quả thực nghiệm đã kiểm tra.']],[6.2,9.3])
head('A.2. Hồ sơ kiểm chứng',2)
body('Nguồn số liệu của báo cáo là session-output-029/state.zip trong thư mục kaggle-ocr-six-20261202 ngoài checkout mã nguồn. Mỗi model có provenance.json, history.json, best_metrics.json và latest_state.pdparams; model hoàn tất có thêm result.json và test_results.json. Các tệp này tách khỏi API key và được lưu trong dataset Kaggle riêng tư khi chuyển phiên.',
'Khi đối chiếu, cần kiểm tra số epoch, official_test_evaluated, checkpoint_sha256, selected_epoch và manifest hashes. Cờ llm_context_distillation cho biết ConvText có mục tiêu ngữ cảnh trong train; cờ llm/language_model trong kết quả đánh giá cho biết không có bộ sửa LLM/ngôn ngữ lúc test. Không dùng một cờ llm=false đơn lẻ để kết luận ConvText chưa từng dùng mục tiêu tạo bởi LLM.')
caption('Bảng A.2: Định danh checkpoint được chọn cho các mô hình hoàn tất')
table(['Mô hình','Epoch','SHA-256 rút gọn'],[[NAMES[m],records[m]['result']['selected_epoch'],records[m]['result']['checkpoint_sha256'][:16]+'…'] for m in completed],[5.3,2.2,8.0])
body('Chuỗi hash rút gọn trong bảng giúp nhận diện; việc xác minh phải dùng đủ 64 ký tự từ result.json. Tài liệu đã chốt số liệu cần được lưu theo phiên bản. Khi tái lập hoặc mở rộng các thực nghiệm, cần lưu riêng dữ liệu, cấu hình và kết quả để đối chiếu với năm model trong báo cáo, không trộn validation với test hoặc trộn checkpoint của các lần chạy khác nhau.')

head('TÀI LIỆU THAM KHẢO')
references=[
('[1] N. H. Nguyen, D. T. D. Vo và K. V. Nguyen (2022). UIT-HWDB: Using Transferring Method to Construct A Novel Benchmark for Evaluating Unconstrained Handwriting Image Recognition in Vietnamese. arXiv:2211.05407.','https://arxiv.org/abs/2211.05407'),
('[2] A. Graves, S. Fernández, F. Gomez và J. Schmidhuber (2006). Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks. ICML.','https://www.cs.toronto.edu/~graves/icml_2006.pdf'),
('[3] B. Shi, X. Bai và C. Yao (2015). An End-to-End Trainable Neural Network for Image-based Sequence Recognition and Its Application to Scene Text Recognition. arXiv:1507.05717.','https://arxiv.org/abs/1507.05717'),
('[4] S. Bai, J. Z. Kolter và V. Koltun (2018). An Empirical Evaluation of Generic Convolutional and Recurrent Networks for Sequence Modeling. arXiv:1803.01271.','https://arxiv.org/abs/1803.01271'),
('[5] A. Vaswani và cộng sự (2017). Attention Is All You Need. NeurIPS.','https://arxiv.org/abs/1706.03762'),
('[6] N. Reimers và I. Gurevych (2019). Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP-IJCNLP. Tài liệu nền cho biểu diễn ngữ nghĩa; không dùng để thay bằng chứng ảnh.','https://arxiv.org/abs/1908.10084'),
('[7] PaddlePaddle. Tài liệu cài đặt và API học sâu.','https://www.paddlepaddle.org.cn/install/quick'),
('[8] Repository ORCVietNamese, nhánh BaoLong. Mã nguồn ứng dụng và tài liệu project; kết quả Kaggle được đối chiếu từ artifact local của nhóm.','https://github.com/baolong06/ORCVietNamese/tree/BaoLong'),
('[9] Repository Recognizing-Vietnamese-handwriting của KhoaLeDang2375. Nguồn tham khảo cho các notebook CRNN/SVTR và giao diện ban đầu.','https://github.com/KhoaLeDang2375/Recognizing-Vietnamese-handwriting')]
for text,url in references:
    p=add(text,size=12);p.paragraph_format.first_line_indent=Cm(0);p.paragraph_format.line_spacing=1.2;p.paragraph_format.space_after=Pt(3)
    p=add(url,size=10);p.paragraph_format.first_line_indent=Cm(.4);p.paragraph_format.line_spacing=1.0;p.paragraph_format.space_after=Pt(9)
add('Tài liệu trực tuyến được đối chiếu khi biên soạn; số liệu thực nghiệm chốt ngày 08/12/2026 theo artifact của project.',size=11)

doc.core_properties.title='Ứng dụng thuật toán học máy OCR nhận dạng chữ viết tay tiếng Việt'
doc.core_properties.author='Lương Bảo Long; Lương Trung Chiến'
doc.core_properties.subject='Báo cáo bài tập lớn Trí tuệ nhân tạo – lớp 12424TN'
doc.core_properties.last_modified_by='Lương Bảo Long; Lương Trung Chiến'
doc.core_properties.keywords='OCR; tiếng Việt; UIT-HWDB; CTC; 12424TN'
settings=doc.settings.element
u=settings.find(qn('w:updateFields'))
if u is None:u=OxmlElement('w:updateFields');settings.append(u)
u.set(qn('w:val'),'true')
doc.save(FINAL)
assert hashlib.sha256(REF.read_bytes()).hexdigest()=='6f7873ee674a653b4cb40581f2d91f1cad59b9915895eecdde0022fa3afb42ee'
# python-docx may reserialize namespace declarations even in untouched parts.
# Restore preserve-only parts from the retained package before native field refresh.
with zipfile.ZipFile(REF) as original,zipfile.ZipFile(FINAL) as generated:
    preserved={n:original.read(n) for n in original.namelist()
               if n.startswith(('word/header','word/footer','word/theme/'))
               or n in ['word/styles.xml','word/numbering.xml']}
    pending=FINAL.with_suffix('.package.tmp')
    with zipfile.ZipFile(pending,'w',zipfile.ZIP_DEFLATED) as packed:
        for info in generated.infolist():packed.writestr(info,preserved.get(info.filename,generated.read(info.filename)))
pending.replace(FINAL)
# Verify retained furniture is preserved byte-for-byte before Word field updates.
with zipfile.ZipFile(REF) as a,zipfile.ZipFile(FINAL) as b:
    preserve=[n for n in a.namelist() if n.startswith(('word/header','word/footer','word/theme/')) or n in ['word/styles.xml','word/numbering.xml']]
    changes=[n for n in preserve if a.read(n)!=b.read(n)]
    (ROOT/'preservation_check.json').write_text(json.dumps({'parts_checked':preserve,'changed':changes},indent=2),encoding='utf-8')
    assert not changes,changes
# Apply the user's newer institutional name and supplied logo after preserving
# the original template's formatting and page furniture.
from update_branding import apply_branding
apply_branding(FINAL)
from update_front_matter import apply_front_matter
apply_front_matter(FINAL)
(ROOT/'evidence_snapshot.json').write_text(json.dumps({'models':records,'examples':[good,bad],'summary':SUMMARY},ensure_ascii=False,indent=2),encoding='utf-8')
print('OUTPUT',FINAL,'BYTES',FINAL.stat().st_size,'PARAGRAPHS',len(doc.paragraphs),'TABLES',len(doc.tables),'FIGURES',len(doc.inline_shapes),'RETAINED_PARTS_OK',len(preserve))
