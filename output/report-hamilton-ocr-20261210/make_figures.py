from pathlib import Path
import sys,json,math,importlib.util
ROOT=Path(__file__).resolve().parent;PROJECT=ROOT.parents[1]
sys.path.insert(0,str(PROJECT/'output/report-ocr-12424tn/deps'))
from PIL import Image,ImageDraw,ImageFont
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.font_manager import fontManager
sys.stdout.reconfigure(encoding='utf-8')
A=ROOT/'assets';A.mkdir(exist_ok=True)
E=json.loads((PROJECT/'output/report-ocr-12424tn/evidence_snapshot.json').read_text(encoding='utf-8'))
H=json.loads((PROJECT/'output/presentation-redo-20261209/hamilton-evidence.json').read_text(encoding='utf-8'))
for f in ['times.ttf','timesbd.ttf','timesi.ttf']:fontManager.addfont('C:/Windows/Fonts/'+f)
plt.rcParams.update({'font.family':'Times New Roman','font.size':12,'axes.spines.top':False,'axes.spines.right':False})
BLUE='#244c78';MUTED='#526475';PALE='#eaf1f7';RED='#ad3c40';GREEN='#237b63'
def font(n=40,bold=False):return ImageFont.truetype('C:/Windows/Fonts/'+('timesbd.ttf' if bold else 'times.ttf'),n)
def canvas(w=1800,h=900):
 im=Image.new('RGB',(w,h),'white');return im,ImageDraw.Draw(im)
def txt(d,xy,t,n=40,color='black',bold=False,anchor='mm'):d.multiline_text(xy,t,font=font(n,bold),fill=color,anchor=anchor,align='center',spacing=12)
def box(d,b,title,body='',fill=PALE):
 d.rounded_rectangle(b,14,fill,outline=BLUE,width=3);x=(b[0]+b[2])/2;y=(b[1]+b[3])/2
 txt(d,(x,y-25 if body else y),title,42,BLUE,True)
 if body:txt(d,(x,y+38),body,34,MUTED)
def arrow(d,points,color=BLUE,width=5):
 d.line(points,fill=color,width=width);a,b=points[-2:];ang=math.atan2(b[1]-a[1],b[0]-a[0]);r=18
 d.polygon([b,(b[0]-r*math.cos(ang-.5),b[1]-r*math.sin(ang-.5)),(b[0]-r*math.cos(ang+.5),b[1]-r*math.sin(ang+.5))],fill=color)
def board(d,n,x,y,size,path=None,numbers=True,fail=False,high=None):
 cell=size/n;steps={v:i+1 for i,v in enumerate(path or [])};high=high or {}
 for r in range(n):
  for c in range(n):
   v=r*n+c;fill=high.get(v,('#efd1d2' if fail and v not in steps else PALE if (r+c)%2 else '#fff'))
   d.rectangle((x+c*cell,y+r*cell,x+(c+1)*cell,y+(r+1)*cell),fill=fill,outline='#9caec0',width=2)
   if numbers:txt(d,(x+(c+.5)*cell,y+(r+.5)*cell),str(steps[v]) if path and v in steps else ('' if path else str(v)),int(cell*.39),BLUE,v in high)
 return cell
def save(im,name):im.save(A/name)
spec=importlib.util.spec_from_file_location('knight',PROJECT/'output/hamilton-slides-20261209/knight_tour.py');K=importlib.util.module_from_spec(spec);spec.loader.exec_module(K)
# Legal knight moves, not decorative connections.
im,d=canvas(1800,850);cell=board(d,8,50,45,720,numbers=False);u=27;adj=K.graph(8,8)
for v in adj[u]:
 cx=50+(v%8+.5)*cell;cy=45+(v//8+.5)*cell
 d.ellipse((cx-23,cy-23,cx+23,cy+23),fill=GREEN)
cx=50+(u%8+.5)*cell;cy=45+(u//8+.5)*cell;d.ellipse((cx-28,cy-28,cx+28,cy+28),fill=BLUE);txt(d,(cx,cy),'M',33,'white',True)
txt(d,(1260,180),'Luật đi của quân mã',54,BLUE,True);txt(d,(1260,350),'Chênh 2 hàng, 1 cột\nhoặc 1 hàng, 2 cột',45)
txt(d,(1260,570),'Ô xanh: các nước đi hợp lệ\nTừ một ô có nhiều nhất 8 lựa chọn',39,MUTED);save(im,'h-moves.png')
im,d=canvas(1800,850);board(d,3,60,80,650,numbers=False,high={4:'#efd1d2'})
for v in range(9):txt(d,(60+(v%3+.5)*650/3,80+(v//3+.5)*650/3),str(v),55,RED if v==4 else BLUE,True)
center=(1250,420);pts={i:(center[0]+270*math.cos(-math.pi/2+2*math.pi*j/8),center[1]+270*math.sin(-math.pi/2+2*math.pi*j/8)) for j,i in enumerate([0,5,6,1,8,3,2,7])};pts[4]=(1670,170)
for u,neighbors in enumerate(K.graph(3,3)):
 for v in neighbors:
  if u<v:d.line([pts[u],pts[v]],fill='#8ea9bf',width=5)
for v,(x,y) in pts.items():d.ellipse((x-35,y-35,x+35,y+35),fill=RED if v==4 else BLUE);txt(d,(x,y),str(v),42,'white',True)
txt(d,(900,805),'Ô giữa không nối với ô nào, nên bàn 3×3 không có hành trình đầy đủ.',38,BLUE);save(im,'h-graph3.png')
im,d=canvas(1800,880);U={0,17};high={0:'#bbb',17:BLUE,2:'#c8e4d9',32:'#f2dfb7'};cell=board(d,8,35,45,730,numbers=False,high=high)
for r in range(8):
 for c in range(8):
  v=r*8+c;val='đã đi' if v in U else str(sum(w not in U for w in adj[v]))
  txt(d,(35+(c+.5)*cell,45+(r+.5)*cell),val,30,'white' if v==17 else BLUE,v in (2,32))
txt(d,(1280,120),'Hai lựa chọn cùng bậc 3',51,BLUE,True)
box(d,(870,235,1690,385),'Ô 2 (hàng 0, cột 2)','Tổng số lối đi ở mức sau: 14')
box(d,(870,450,1690,600),'Ô 32 (hàng 4, cột 0)','Tổng số lối đi ở mức sau: 17')
txt(d,(1280,735),'Theo cách xét của Pohl, chọn ô 2.',43,GREEN,True)
txt(d,(400,829),'Số trong ô: số nước đi đến ô chưa thăm',32,MUTED);save(im,'h-tie.png')
im,d=canvas(1800,1080)
items=[('Bàn cờ và ô xuất phát','Tạo danh sách các nước đi'),('Chọn ô chưa thăm','Sắp xếp theo bậc còn lại'),('Đi tiếp','Đánh dấu ô, ghi vào hành trình'),('Đã đi đủ các ô?','Kiểm tra lời giải trước khi trả kết quả')]
for i,(t,b) in enumerate(items):
 y=55+i*240;box(d,(100,y,1120,y+165),t,b)
 if i<3:arrow(d,[(610,y+165),(610,y+235)])
box(d,(1260,390,1730,590),'Không còn ô đi','Quay về ô trước')
arrow(d,[(1120,455),(1260,455)]);arrow(d,[(1495,390),(1495,310),(1120,310)])
txt(d,(1485,745),'Giới hạn tìm kiếm:\n20.000 nút\n\nHết giới hạn khác với\nkhông tồn tại lời giải.',36,RED);save(im,'h-flow.png')
im,d=canvas(1800,900);rec=H['original_experiment']['closed8'];board(d,8,55,50,770,rec['path'])
txt(d,(1320,160),'Một hành trình kín tìm được',49,BLUE,True)
txt(d,(1320,360),'64 ô khác nhau\nMọi bước đúng nước mã\nÔ cuối đi được về ô đầu',42)
txt(d,(1320,630),f"Đã xét {rec['nodes']} nút\nQuay lui {rec['backtracks']} lần",43,GREEN,True)
txt(d,(1320,820),'Ví dụ riêng, giới hạn 200.000 nút',31,MUTED);save(im,'h-tour.png')
fig,ax=plt.subplots(figsize=(8,4.4));colors=['#96a6b5','#638eab','#2c6b5b'];x=list(range(3));w=.24
for i,(a,label,c) in enumerate(zip(['dfs','greedy','ordered'],['DFS cố định','Warnsdorff','Warnsdorff + quay lui'],colors)):
 vals=[next(r for r in H['original_experiment']['summary'] if r['board']==n and r['algorithm']==a) for n in [5,6,8]]
 bars=ax.bar([v+(i-1)*w for v in x],[r['found']/r['cases']*100 for r in vals],w,label=label,color=c)
 for bar,r in zip(bars,vals):ax.text(bar.get_x()+w/2,bar.get_height()+1.6,f"{r['found']}/{r['cases']}",ha='center',fontsize=10)
ax.set_xticks(x,['Bàn 5×5','Bàn 6×6','Bàn 8×8']);ax.set_ylabel('Tỷ lệ tìm được trong giới hạn (%)');ax.set_ylim(0,117);ax.legend(frameon=False,ncol=3,fontsize=10,loc='upper center',bbox_to_anchor=(.5,1.12));ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);fig.tight_layout();fig.savefig(A/'h-success.png',dpi=260);plt.close(fig)
im,d=canvas(1800,960)
for b,t,body in [((30,60,440,210),'VNOnDB','Tọa độ nét viết'),((550,60,1010,210),'Dựng hình chữ','Giữ phong cách người viết'),((30,340,440,490),'IAM','Ảnh chữ viết tay thực tế'),((550,340,1010,490),'Ước lượng nét và nền','Phân phối Beta'),((1140,190,1770,365),'Sinh ảnh tổng hợp','Lấy mẫu cường độ'),((30,680,550,830),'Nhãn gốc VNOnDB','Văn bản tương ứng'),((690,680,1230,830),'Kiểm tra và sửa nhãn','Đối chiếu với ảnh'),((1370,670,1770,830),'UIT-HWDB','Ảnh và nhãn')]:box(d,b,t,body)
for pts in [[(440,135),(550,135)],[(440,415),(550,415)],[(1010,135),(1090,135),(1090,235),(1140,235)],[(1010,415),(1090,415),(1090,320),(1140,320)],[(550,755),(690,755)],[(1230,755),(1370,755)],[(1455,365),(1455,670)]]:arrow(d,pts)
save(im,'o-transfer.png')
assets=PROJECT/'output/presentation-redo-20261209/assets'
for f in ['input.png','normalized.png','features.png','error.png']:Image.open(assets/f).save(A/f)
im,d=canvas(1800,890)
for x,title,f in [(35,'Ảnh gốc: 2048×181','input.png'),(645,'Sau xử lý: 908×80','normalized.png'),(1255,'Đặc trưng: 227×256','features.png')]:
 txt(d,(x+250,110),title,39,BLUE,True);src=Image.open(A/f).convert('RGB');src.thumbnail((510,210));im.paste(src,(int(x+(510-src.width)/2),260))
for x in [565,1175]:arrow(d,[(x,350),(x+60,350)])
txt(d,(295,620),'Một dòng chữ viết tay',36);txt(d,(905,620),'Ảnh xám, chiều cao 80\nChiều rộng theo tỷ lệ',36);txt(d,(1510,620),'CNN tạo chuỗi đặc trưng\nBiLSTM xử lý hai chiều',36)
txt(d,(900,820),'Kích thước ảnh và đặc trưng lấy từ lần chạy CRNN–BiLSTM trên mẫu minh họa.',32,MUTED);save(im,'o-trace.png')
im,d=canvas(1800,600);tokens=[('t','1 vị trí'),('h','1 vị trí'),('blank','15 vị trí'),('à','1 vị trí'),('n n','2 vị trí'),('h h','2 vị trí')]
for i,(t,c) in enumerate(tokens):box(d,(35+i*295,70,300+i*295,250),t,c)
txt(d,(520,390),'Gộp ký tự lặp, bỏ blank',48,BLUE,True);arrow(d,[(1030,390),(1180,390)]);txt(d,(1440,390),'thành',78,GREEN,True);save(im,'o-ctc.png')
im,d=canvas(1800,900)
for i,(title,body) in enumerate([('Học ảnh từ','5 lượt toàn bộ tập huấn luyện'),('Học ảnh dòng và đoạn','60 lượt, tiếp tục cùng trọng số'),('Chọn trọng số','CER kiểm định trung bình thấp nhất'),('Đánh giá cuối','Ảnh kiểm tra, greedy CTC')]):
 y=35+i*215;box(d,(150,y,1330,y+145),title,body)
 if i<3:arrow(d,[(740,y+145),(740,y+210)])
txt(d,(1550,400),'Tập kiểm tra\nkhông tham gia\ncập nhật trọng số\nhay chọn mô hình.',36,RED);save(im,'o-train.png')
names={'crnn_lstm_v1':'CRNN–BiLSTM','crnn_gru_v1':'CRNN–BiGRU','context_htr_v1':'ContextHTR','cnn_tcn_v1':'CNN–TCN','htr_convtext_v1':'HTR–ConvText'}
cols=['#294d77','#50818c','#99714c','#6e6f97','#859345'];models=list(names)
fig,ax=plt.subplots(figsize=(8,4.8))
for m,c in zip(models,cols):
 hs=[h for h in E['models'][m]['history'] if h['stage']=='joint'];ax.plot([h['epoch'] for h in hs],[h['macro_cer']*100 for h in hs],color=c,label=names[m],linewidth=1.4)
ax.set_xlabel('Lượt học ảnh dòng và đoạn');ax.set_ylabel('CER trung bình trên tập kiểm định (%)');ax.set_ylim(10,27);ax.grid(alpha=.2);ax.legend(frameon=False,ncol=2,fontsize=10);fig.tight_layout();fig.savefig(A/'o-learning.png',dpi=260);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,3.8));vals=[E['models'][m]['result']['test_macro_cer']*100 for m in models]
bars=ax.barh(list(names.values()),vals,color=cols);ax.invert_yaxis();ax.set_xlabel('CER trung bình trên tập kiểm tra (%)');ax.set_xlim(0,17);ax.grid(axis='x',alpha=.2);ax.set_axisbelow(True)
for b,v in zip(bars,vals):ax.text(v+.15,b.get_y()+b.get_height()/2,f'{v:.2f}%',va='center')
fig.tight_layout();fig.savefig(A/'o-macro.png',dpi=260);plt.close(fig)
fig,ax=plt.subplots(figsize=(8,4.5));w=.24
for j,(k,lab,c) in enumerate([('word','Từ','#294d77'),('line','Dòng','#50818c'),('paragraph','Đoạn','#99714c')]):
 ax.bar([i+(j-1)*w for i in range(5)],[E['models'][m]['result']['test_by_kind'][k]['cer']*100 for m in models],w,label=lab,color=c)
ax.set_xticks(range(5),[n.replace('–','–\n') for n in names.values()]);ax.set_ylabel('CER trên tập kiểm tra (%)');ax.set_ylim(0,28);ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True);ax.legend(frameon=False,ncol=3);fig.tight_layout();fig.savefig(A/'o-levels.png',dpi=260);plt.close(fig)
print('Created',len(list(A.glob('*.png'))),'figures')
