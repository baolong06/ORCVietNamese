import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {Presentation,PresentationFile} from '@oai/artifact-tool';

const ROOT=path.resolve('..');
const SKILL='C:/Users/LuongBaoLong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const PY='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
process.env.RUNTIME_NODE_MODULES='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(SKILL+'/container_tools/native_layout_slots.mjs'));
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const DATA=JSON.parse(await fs.readFile(ROOT+'/experiment/results.json','utf8'));
const FONT='Arial',C={blue:'#1764DC',ink:'#142644',muted:'#526782',pale:'#EAF3FF',line:'#C9DDF5',cyan:'#46A8F0',navy:'#1047A1',red:'#D74C55',green:'#16806F'};
const p=Presentation.create({slideSize:{width:1280,height:720}});
const none={style:'solid',fill:'none',width:0};
let serial=0;
function shape(scope,name,x,y,w,h,fill='none',geometry='rect',line=none){return scope.shapes.add({name,geometry,position:{left:x,top:y,width:w,height:h},fill,line});}
function txt(scope,text,x,y,w,h,size=20,color=C.ink,bold=false,name='Text'){
 const q=shape(scope,name,x,y,w,h);q.text=text;q.text.style={fontFamily:FONT,fontSize:size+'pt',color,bold,insets:0,verticalAlignment:'top',wrap:'word'};return q;
}
function line(scope,x1,y1,x2,y2,color=C.blue,width=2,name='Diagram edge'){
 const x=Math.min(x1,x2),y=Math.min(y1,y2),w=Math.max(.1,Math.abs(x2-x1)),h=Math.max(.1,Math.abs(y2-y1));
 return scope.shapes.add({name,geometry:'custom',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:color,width},customPaths:[{width:w,height:h,commands:[{moveTo:{x:x1-x,y:y1-y}},{lineTo:{x:x2-x,y:y2-y}}]}]});
}
function dot(s,x,y,r,color=C.blue){return shape(s,'Graph vertex '+(++serial),x-r,y-r,r*2,r*2,color,'ellipse');}
function panel(s,heading,body,x,y,w,h=160){
 txt(s,heading,x,y,w,36,22,C.blue,true,'Panel heading');txt(s,body,x,y+46,w,h-46,20);
}
function note(s,cues=[],sources=[]){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
const SRC={
 drive:'Tài liệu học phần Trí tuệ nhân tạo, Nguyễn Hoàng Điệp. https://drive.google.com/drive/folders/1Cfqgkbrz6RqXZ0XgOhjSHwi2Ggm_CRB8',
 dfs:'Slide 02, Search Strategy / Blind Search, slide 21–26. https://drive.google.com/file/d/1wMOcSvKlKstHNGbbzHKGq8aiT097Qe-b/view',
 heur:'Slide 03, Search by Heuristics, slide 6. https://drive.google.com/file/d/1NwRZSmOYnDW5OMuxw8ww9uqYN5eSow7q/view',
 pohl:'Ira Pohl (1967), A method for finding Hamilton paths and Knight’s tours. Communications of the ACM 10(7), 446–449. https://doi.org/10.1145/363427.363463',
 sch:'Allen J. Schwenk (1991), Which Rectangular Chessboards Have a Knight’s Tour? Mathematics Magazine 64(5), 325–332. https://www.math.cmu.edu/~nkomarov/21-110/knighttour.pdf',
 hamilton:'William T. Trotter, Math 3012 Applied Combinatorics, Lecture 8, Georgia Tech, Hamiltonian Paths and Cycles. https://trotter.math.gatech.edu/math-3012/3012-Lecture-8.pdf',
 exp:'Thực nghiệm tự chạy ngày 09/12/2026, knight_tour.py và experiment/results.json đi kèm. Python '+DATA.metadata.python+'. '+DATA.metadata.processor,
 canva:'Tham chiếu thiết kế: Serulian, Xanh Trắng Hiện Đại Báo Cáo Công Việc Bài Thuyết Trình. https://www.canva.com/vi_vn/mau/EAHC_5ZsAIA-xanh-tr-ng-hi-n-i-b-o-c-o-c-ng-vi-c-b-i-thuy-t-tr-nh/'
};
const master=p.masters.add('Blue white body');
shape(master,'Blue white backdrop',0,0,1280,720,'linear(30deg, #FFFFFF 0%, #EAF5FF 55%, #7CB8F5 100%)');
const card=shape(master,'White content frame',28,22,1224,650,'#FFFFFF/94','roundRect',{style:'solid',fill:'#B8D5F5',width:1});card.borderRadius=22;
txt(master,'ĐỒ THỊ HAMILTON VÀ MÃ ĐI TUẦN',64,684,960,18,9.5,C.muted);
addSlideNumber(master,{position:{left:1160,top:682,width:52,height:22},style:{fontFamily:FONT,fontSize:'10pt',color:C.muted,alignment:'right',insets:0}});
const layout=p.layouts.add('Blue white content');layout.setParentLayoutId(master.id);
const kickerSlot=defineLayoutSlot(layout,{name:'Section',type:'body',index:2,position:{left:64,top:42,width:1100,height:25},style:{fontFamily:FONT,fontSize:'11pt',color:C.blue,bold:true,insets:0}});
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:78,width:1150,height:60},style:{fontFamily:FONT,fontSize:'32pt',color:C.ink,bold:true,insets:0}});
const subtitleSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:146,width:1140,height:56},style:{fontFamily:FONT,fontSize:'17pt',color:C.muted,insets:0}});
const coverMaster=p.masters.add('Cover master');
const coverLayout=p.layouts.add('Cover');coverLayout.setParentLayoutId(coverMaster.id);
const coverTitle=defineLayoutSlot(coverLayout,{name:'Title',type:'title',index:0,position:{left:64,top:180,width:780,height:240},style:{fontFamily:FONT,fontSize:'44pt',color:C.blue,bold:true,insets:0}});
const headingLog=[];
function slide(title,subtitle,section,source='',cues=[],sources=[]){
 for(const t of [title,subtitle,section])if(t.endsWith('.'))throw Error('Heading has trailing period: '+t);
 const s=p.slides.add({layoutId:layout.id});fillLayoutSlot(s,kickerSlot,section);fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subtitleSlot,subtitle);
 if(source)txt(s,source,64,638,1136,22,9.5,C.muted,false,'Source footnote');
 note(s,cues,sources);headingLog.push({slide:p.slides.items.length,title,subtitle,section});return s;
}
function table(s,values,x,y,width,height,columns,size=18){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,values,columnWidths:columns});
 t.borders.assign({style:'solid',fill:C.line,width:.7});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?C.blue:r%2?'#F0F6FE':'#FFFFFF';
  cell.text.style={fontFamily:FONT,fontSize:size+'pt',color:r===0?'#FFFFFF':C.ink,bold:r===0,insets:10,verticalAlignment:'middle',alignment:c===0?'left':'center'};
 }
 return t;
}
function board(s,n,x,y,size,{path=[],numbers=false,current=null,highlight=[],failure=false}={}){
 const cell=size/n,step=new Map(path.map((v,i)=>[v,i+1]));
 for(let r=0;r<n;r++)for(let c=0;c<n;c++){
  const v=r*n+c;let fill=(r+c)%2?'#C9E0FA':'#F5F9FF';
  if(highlight.includes(v))fill='#8FC7FF';
  if(failure&&!step.has(v))fill='#F7C3C7';
  shape(s,'Board square '+v,x+c*cell,y+r*cell,cell,cell,fill,'rect',{style:'solid',fill:'#FFFFFF',width:1});
  if(numbers&&step.has(v)){const q=txt(s,String(step.get(v)),x+c*cell,y+r*cell+cell*.25,cell,cell*.58,n>6?14:18,C.ink,false,'Visit order '+v);q.text.alignment='center';}
 }
 if(!numbers&&path.length>1)for(let i=1;i<path.length;i++){
  const a=path[i-1],b=path[i];line(s,x+(a%n+.5)*cell,y+(Math.floor(a/n)+.5)*cell,x+(b%n+.5)*cell,y+(Math.floor(b/n)+.5)*cell,C.blue,1.5);
 }
 if(path.length&&!numbers){const a=path[0];dot(s,x+(a%n+.5)*cell,y+(Math.floor(a/n)+.5)*cell,7,C.green);}
 if(current!==null){const r=Math.floor(current/n),c=current%n;dot(s,x+(c+.5)*cell,y+(r+.5)*cell,cell*.28,C.navy);const q=txt(s,'M',x+c*cell,y+r*cell+cell*.22,cell,cell*.6,20,'#FFFFFF',true);q.text.alignment='center';}
 return {x,y,cell};
}
function graphPoly(s,coords,edges,{close=false,labels=true}={}){
 for(const [a,b] of edges)line(s,...coords[a],...coords[b],C.blue,3);
 if(close)line(s,...coords.at(-1),...coords[0],C.cyan,4);
 coords.forEach(([x,y],i)=>{dot(s,x,y,22);if(labels){const q=txt(s,String.fromCharCode(65+i),x-20,y-14,40,30,18,'#FFFFFF',true);q.text.alignment='center';}});
}
function bullets(s,items,x,y,w,size=20,gap=86){items.forEach((t,i)=>{dot(s,x+5,y+i*gap+12,4,C.blue);txt(s,t,x+24,y+i*gap,w-24,gap-12,size);});}
const summary=(n,a)=>DATA.summary.find(r=>r.board===n&&r.algorithm===a);
const comma=(n,d=2)=>n.toFixed(d).replace('.',',');
const aNames={dfs:'DFS cố định',greedy:'Warnsdorff',ordered:'Warnsdorff + quay lui'};

// 01 Cover
{
 const s=p.slides.add({layoutId:coverLayout.id});
 const bytes=await fs.readFile('cover.png');s.images.add({blob:bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength),contentType:'image/png',alt:'Minh họa quân mã thủy tinh xanh trên bàn cờ',fit:'cover',position:{left:0,top:0,width:1280,height:720}});
 txt(s,'PHẦN 1',64,108,480,34,15,C.blue,true,'Section');
 fillLayoutSlot(s,coverTitle,'ĐỒ THỊ HAMILTON\nVÀ ỨNG DỤNG BÀI TOÁN\nMÃ ĐI TUẦN');
 txt(s,'TRƯỜNG ĐẠI HỌC CÔNG NGHỆ KỸ THUẬT HƯNG YÊN',64,38,1090,28,12,C.ink,true);
 txt(s,'Học phần Trí tuệ nhân tạo',66,435,680,40,21,C.ink);
 txt(s,'Lương Bảo Long và Lương Trung Chiến\nLớp 12424TN',66,520,670,74,17,C.ink);
 txt(s,'Tháng 12 năm 2026',66,638,560,30,13,C.muted).text.italic=true;
 note(s,['Mở đầu bằng câu hỏi: một quân mã có thể đi qua mọi ô của bàn cờ mà không lặp lại ô nào không? Bài trình bày nối mô hình đồ thị với chiến lược tìm kiếm và thực nghiệm.'],[SRC.canva,SRC.drive,'Ảnh bìa là minh họa tạo bằng gpt-image-2, không phải hình chứng minh đường đi.']);
 headingLog.push({slide:1,title:'ĐỒ THỊ HAMILTON VÀ ỨNG DỤNG BÀI TOÁN MÃ ĐI TUẦN'});
}
// 02 Agenda
{
 const s=slide('Nội dung trình bày','Từ mô hình đồ thị đến chương trình tìm đường đi trên bàn cờ','PHẦN 1');
 const items=['Cơ sở lý thuyết','Mô tả bộ dữ liệu','Bài toán ứng dụng','Thuật toán giải','Cài đặt và kết quả','Phân tích, đánh giá'];
 note(s,['Giới thiệu bố cục. Tập trung thời gian giải thích lựa chọn heuristic và cách đọc kết quả có giới hạn tìm kiếm.'],[SRC.drive]);
 items.forEach((a,i)=>{const x=i%2?682:72,y=236+Math.floor(i/2)*126;txt(s,String(i+1).padStart(2,'0'),x,y,70,60,34,C.blue,true);txt(s,a,x+92,y+7,440,55,25,C.ink,true);line(s,x,y+88,x+490,y+88,C.line,1);});
}
// 03 Question
{
 const s=slide('64 ô, một hành trình không lặp','Mục tiêu là đi qua mỗi ô đúng một lần theo nước đi của quân mã','BÀI TOÁN', 'Nguồn: Pohl (1967) và mô hình hóa của nhóm',[
 'Yêu cầu sinh viên tự nêu sự khác nhau giữa đi đủ 64 ô và quay trở lại ô ban đầu. Bước quay về chỉ thuộc phiên bản tour kín.'
 ],[SRC.pohl]);
 board(s,8,100,218,388,{current:0,highlight:[10,17]});
 panel(s,'Đầu vào','Bàn cờ, ô xuất phát và loại hành trình cần tìm.',574,232,580,135);
 panel(s,'Ràng buộc','Đi đúng nước mã. Không ra ngoài bàn cờ. Không thăm lại ô.',574,379,580,151);
 txt(s,'Một lời giải 8×8 gồm 64 ô và 63 bước đi',574,550,580,54,23,C.blue,true);
}
// 04 Hamilton
{
 const s=slide('Đường đi và chu trình Hamilton','Đồ thị Hamilton là đồ thị có chu trình đi qua mọi đỉnh đúng một lần','CƠ SỞ LÝ THUYẾT','Nguồn: Georgia Tech, Math 3012, Lecture 8',[
 'Ở chu trình, viết lại đỉnh đầu ở cuối để thể hiện cạnh khép kín. Việc này không được tính là một lần thăm đỉnh mới.'
 ],[SRC.hamilton]);
 const left=[[140,360],[280,292],[420,360],[420,500],[280,565],[140,500]];
 const right=left.map(([x,y])=>[x+610,y]);
 graphPoly(s,left,[[0,1],[1,2],[2,3],[3,4],[4,5]]);
 graphPoly(s,right,[[0,1],[1,2],[2,3],[3,4],[4,5]],{close:true});
 txt(s,'Đường đi Hamilton',100,210,450,44,23,C.blue,true,'Panel heading');
 txt(s,'A, B, C, D, E, F',130,590,430,34,19);
 txt(s,'Chu trình Hamilton',700,210,450,44,23,C.blue,true,'Panel heading');
 txt(s,'A, B, C, D, E, F, A',730,590,440,34,19);
}
// 05 Euler
{
 const s=slide('Hamilton xét đỉnh, Euler xét cạnh','Hai yêu cầu khác nhau dẫn tới cách tìm kiếm khác nhau','CƠ SỞ LÝ THUYẾT','Nguồn: Georgia Tech, Lecture 8 và ví dụ đồ thị của nhóm',[
 'Hai tam giác chung một đỉnh có chu trình Euler. Nó không có chu trình Hamilton vì phải đi qua đỉnh nối nhiều lần để khép kín cả hai phía.'
 ],[SRC.hamilton]);
 table(s,[['Tiêu chí','Hamilton','Euler'],['Đối tượng cần đi hết','Mọi đỉnh','Mọi cạnh'],['Ràng buộc chính','Mỗi đỉnh một lần','Mỗi cạnh một lần'],['Mã đi tuần','Mỗi ô một lần','Không phải mục tiêu']],74,230,730,300,[245,250,235],18);
 const v=[[1040,390],[900,280],[900,510],[1180,280],[1180,510]];
 graphPoly(s,v,[[0,1],[1,2],[2,0],[0,3],[3,4],[4,0]]);
 txt(s,'Đỉnh nối là điểm bắt buộc\nđể chuyển giữa hai phía',870,553,335,64,17,C.muted);
}
// 06 Graph
{
 const s=slide('Chuyển bàn cờ thành đồ thị','Mỗi ô là một đỉnh, mỗi nước mã hợp lệ là một cạnh vô hướng','CƠ SỞ LÝ THUYẾT','Nguồn: Schwenk (1991), Pohl (1967)',[],[SRC.sch,SRC.pohl]);
 board(s,5,92,220,380,{current:12,highlight:[1,3,5,9,15,19,21,23]});
 panel(s,'Quy tắc tạo cạnh','Hai ô kề trong đồ thị nếu độ lệch hàng, cột là (1, 2) hoặc (2, 1).',558,231,610,145);
 txt(s,'G = (V, E)',558,410,570,56,32,C.blue,true);
 txt(s,'Bàn cờ 8×8: 64 đỉnh, 168 cạnh\nBậc của mỗi đỉnh từ 2 đến 8',558,491,600,88,23);
}
// 07 Parity
{
 const s=slide('Mỗi nước mã đổi màu ô','Tính hai phía tạo ra các điều kiện cần trước khi tìm kiếm','CƠ SỞ LÝ THUYẾT','Nguồn: Pohl (1967), Schwenk (1991)',[
 'Trên 5×5 có 13 ô cùng màu và 12 ô màu kia. Đường đi phủ hết phải bắt đầu và kết thúc ở màu có 13 ô. Đây là điều kiện cần, không phải chứng minh tồn tại cho mọi đồ thị hai phía.'
 ],[SRC.pohl,SRC.sch]);
 board(s,5,102,227,350,{current:0});
 txt(s,'13 ô màu sáng, 12 ô màu xanh',82,597,460,34,18,C.blue,true);
 bullets(s,['Tour kín phải có số ô chẵn vì màu ô luân phiên.','Bàn 5×5 có thể có tour mở, nhưng không có tour kín.','Với tour mở 5×5, ô xuất phát phải thuộc màu có 13 ô.'],550,237,610,21,118);
}
// 08 Schwenk
{
 const s=slide('Khi nào tồn tại tour kín?','Định lý Schwenk áp dụng cho bàn chữ nhật đầy đủ, với m ≤ n','CƠ SỞ LÝ THUYẾT','Nguồn: Schwenk (1991), định lý trang 326',[
 'Phát biểu dạng ngoại lệ: mọi bàn chữ nhật ngoài ba nhóm này đều có tour kín. Không áp dụng nguyên trạng khi có ô cấm hoặc khi cần tour mở.'
 ],[SRC.sch]);
 txt(s,'Không có tour kín nếu gặp một trong các điều kiện',76,220,1110,38,21,C.blue,true,'Panel heading');
 bullets(s,['m và n đều lẻ','m bằng 1, 2 hoặc 4','m = 3 và n thuộc {4, 6, 8}'],90,281,535,23,80);
 table(s,[['Bàn cờ','Tour kín'],['5×5','Không'],['6×6','Có'],['8×8','Có'],['4×8','Không'],['3×10','Có']],710,270,450,329,[225,225],18);
 txt(s,'Điều kiện tồn tại giúp loại sớm trường hợp bất khả thi',90,552,550,70,20,C.muted);
}
// 09 Dataset
{
 const s=slide('Bộ dữ liệu là các ca bàn cờ tự sinh','Không cần ảnh gán nhãn hay dữ liệu huấn luyện cho bài toán tìm kiếm này','MÔ TẢ BỘ DỮ LIỆU','Nguồn: bộ ca kiểm thử và chương trình tự xây dựng',[],[SRC.exp]);
 const kpis=[['125','ô xuất phát khác nhau'],['3','thuật toán so sánh'],['1.125','lượt chạy, mỗi ca lặp 3 lần']];
 kpis.forEach(([v,l],i)=>{const x=80+i*400;shape(s,'Metric header',x,246,350,60,C.blue,'roundRect');txt(s,['DỮ LIỆU','PHƯƠNG PHÁP','SỐ LẦN CHẠY'][i],x+23,264,305,31,17,'#FFFFFF',true,'Panel heading');txt(s,v,x+24,331,330,95,54,C.ink,true);txt(s,l,x+22,436,310,75,22,C.muted);});
 txt(s,'Bàn 5×5, 6×6 và 8×8, lần lượt thử mọi ô xuất phát',90,559,1100,52,23,C.blue,true);
}
// 10 Data representation
{
 const s=slide('Mã hóa bàn cờ và kết quả','Danh sách kề lưu các nước đi hợp lệ, path lưu thứ tự thăm ô','MÔ TẢ BỘ DỮ LIỆU','Nguồn: knight_tour.py và dữ liệu thực nghiệm',[],[SRC.exp]);
 function edges(n){let e=0;for(let r=0;r<n;r++)for(let c=0;c<n;c++)for(const [dr,dc]of[[2,1],[1,2],[-1,2],[-2,1],[-2,-1],[-1,-2],[1,-2],[2,-1]])if(r+dr>=0&&r+dr<n&&c+dc>=0&&c+dc<n)e++;return e/2;}
 table(s,[['Kích thước','Đỉnh','Cạnh','Ô xuất phát'],...[5,6,8].map(n=>[n+'×'+n,String(n*n),String(edges(n)),String(n*n)])],74,240,650,269,[190,130,150,180],19);
 panel(s,'Đánh số đỉnh','id = hàng × số_cột + cột\nChỉ số hàng, cột bắt đầu từ 0.',785,235,420,137);
 panel(s,'Đầu ra một ca','Trạng thái, path, số nút tìm kiếm, số lần quay lui và thời gian.',785,409,420,176);
 txt(s,'Giữ nguyên thứ tự 8 hướng để tái lập cách phá hòa',78,553,650,64,21,C.muted);
}
// 11 Formal search
{
 const s=slide('Phát biểu bài toán dưới dạng tìm kiếm','Mỗi trạng thái phải ghi cả vị trí hiện tại và tập ô đã thăm','BÀI TOÁN ỨNG DỤNG','Nguồn: bài giảng tìm kiếm mù và mô hình hóa của nhóm',[
 'Không thể chỉ đánh dấu visited theo ô hiện tại cho toàn bộ cây tìm kiếm. Cùng vị trí nhưng khác tập ô đã thăm là những trạng thái khác nhau.'
 ],[SRC.dfs,SRC.exp]);
 panel(s,'Trạng thái ban đầu','Quân mã ở ô s. path = [s]. Chỉ đánh dấu ô s đã thăm.',78,231,530,139);
 panel(s,'Phép chuyển trạng thái','Chọn một đỉnh kề chưa thăm, thêm vào path và cập nhật visited.',674,231,530,139);
 panel(s,'Kiểm tra đích','Tour mở: path chứa đủ m×n ô. Tour kín: thêm cạnh nối ô cuối với s.',78,419,530,160);
 panel(s,'Kết quả mong muốn','Một hành trình hợp lệ. Mọi lời giải đầy đủ đều có cùng số bước.',674,419,530,160);
}
// 12 Algorithm compare
{
 const s=slide('Ba chiến lược tìm đường đi','Giữ cùng đồ thị và thứ tự hướng, chỉ thay cách chọn nhánh','THUẬT TOÁN','Nguồn: bài giảng DFS, Pohl (1967) và cài đặt thực nghiệm',[],[SRC.dfs,SRC.pohl,SRC.exp]);
 table(s,[['Phương pháp','Cách chọn ô tiếp','Khi mắc kẹt','Tính đầy đủ'],['DFS cố định','Theo 8 hướng cố định','Quay lui','Có nếu không cắt giới hạn'],['Warnsdorff','Ít lối đi tiếp nhất','Dừng','Không đảm bảo'],['Warnsdorff + quay lui','Xếp nhánh theo bậc còn lại','Thử nhánh kế tiếp','Có nếu không cắt giới hạn']],72,238,1136,300,[220,358,250,308],18);
 txt(s,'Heuristic thay thứ tự duyệt, không thay quy tắc nước đi',80,571,1100,42,23,C.blue,true);
}
// 13 DFS
{
 const s=slide('Quay lui DFS thử từng nhánh đến cùng','Đánh dấu khi đi vào một ô, bỏ đánh dấu khi quay lui','THUẬT TOÁN','Nguồn: Slide 02, DFS và cài đặt của nhóm',[],[SRC.dfs,SRC.exp]);
 const nodes=[[635,285],[380,365],[890,365],[240,490],[500,490],[810,490],[1030,490]];
 for(const[a,b]of[[0,1],[0,2],[1,3],[1,4],[2,5],[2,6]])line(s,...nodes[a],...nodes[b],C.line,3);
 for(let i=0;i<nodes.length;i++)dot(s,...nodes[i],25,i===3?C.red:i>4?C.muted:C.blue);
 nodes.forEach(([x,y],i)=>{const q=txt(s,String(i+1),x-20,y-16,40,35,20,'#FFFFFF',true);q.text.alignment='center';});
 txt(s,'Ngõ cụt',150,540,190,40,20,C.red,true);
 txt(s,'Trở về nút cha, thử nhánh khác',430,556,660,48,23,C.blue,true);
 txt(s,'Thứ tự duyệt minh họa: 1, 2, 4, quay lại 2, rồi 5…',220,211,890,34,19,C.muted);
}
// 14 Warnsdorff
{
 const s=slide('Warnsdorff ưu tiên ô ít lối thoát','Bậc còn lại chỉ đếm những đỉnh kề chưa thăm','THUẬT TOÁN','Nguồn: Pohl (1967), quy tắc Warnsdorff',[
 'Giải thích vì sao đi vào ô bị hạn chế sớm có thể tránh bỏ lại nó về cuối. Một heuristic hợp lý vẫn có thể thất bại khi phá hòa sai.'
 ],[SRC.pohl]);
 const rec=DATA.records.find(r=>r.board===8&&r.algorithm==='ordered'&&r.start===0),prefix=rec.path.slice(0,8),u=prefix.at(-1),seen=new Set(prefix);
 const moves=[[2,1],[1,2],[-1,2],[-2,1],[-2,-1],[-1,-2],[1,-2],[2,-1]];
 const adj=v=>moves.map(([dr,dc])=>[Math.floor(v/8)+dr,v%8+dc]).filter(([r,c])=>r>=0&&r<8&&c>=0&&c<8).map(([r,c])=>r*8+c);
 const choices=adj(u).filter(v=>!seen.has(v)).map(v=>[v,adj(v).filter(w=>!seen.has(w)).length]).sort((a,b)=>a[1]-b[1]);
 board(s,8,88,219,388,{path:prefix,current:u,highlight:choices.map(c=>c[0])});
 txt(s,'d_còn(v) = số hàng xóm chưa thăm',546,230,638,63,25,C.blue,true);
 table(s,[['Ô ứng viên (hàng, cột)','Bậc còn lại'],...choices.slice(0,4).map(([v,d])=>['('+Math.floor(v/8)+', '+v%8+')',String(d)])],546,290,620,220,[435,185],19);
 txt(s,'Chọn bậc nhỏ nhất, phá hòa theo thứ tự hướng cố định',548,559,620,65,20);
}
// 15 pseudocode
{
 const s=slide('Kết hợp Warnsdorff với quay lui','Thử ô ít lối thoát trước, vẫn giữ các nhánh còn lại để phục hồi','THUẬT TOÁN','Nguồn: cài đặt tham khảo knight_tour.py',[],[SRC.exp]);
 shape(s,'Code backdrop',74,217,724,401,'#EEF5FF','roundRect');
 const code=['SEARCH(u):','  nếu đủ số ô: kiểm tra điều kiện đích','  C = các ô kề u chưa thăm','  sắp C tăng theo bậc còn lại','  với từng v trong C:','    đánh dấu v, thêm v vào path','    nếu SEARCH(v) thành công: trả về ĐÚNG','    bỏ v khỏi path, bỏ đánh dấu v','  trả về SAI'];
 code.forEach((t,i)=>txt(s,t,94,239+i*38,694,35,16.5,i===0?C.blue:C.ink,i===0));
 panel(s,'Bất biến','path không lặp ô. Mọi cặp ô liên tiếp là nước mã hợp lệ.',849,240,348,151);
 panel(s,'Giới hạn thực nghiệm','Dừng một ca DFS khi đạt 20.000 nút. Báo “hết ngân sách”, không kết luận vô nghiệm.',849,421,348,184);
}
// 16 implementation
{
 const s=slide('Cài đặt bằng Python thuần','Danh sách kề, mảng visited và ngăn xếp đệ quy đủ cho bản minh họa','CÀI ĐẶT','Nguồn: chương trình thực nghiệm của nhóm',[],[SRC.exp]);
 panel(s,'graph(m, n)','Sinh danh sách kề từ đúng 8 độ lệch của quân mã.',78,232,510,127);
 panel(s,'solve(adj, start, algorithm)','DFS cố định, tham lam Warnsdorff hoặc DFS có sắp nhánh.',78,402,510,151);
 panel(s,'valid(path, adj, start)','Kiểm tra đủ ô, không lặp, đúng nước đi và điều kiện khép kín.',681,232,515,151);
 shape(s,'CLI backdrop',682,433,512,129,C.pale,'roundRect');
 txt(s,'python knight_tour.py\n  --output results',704,458,470,88,20,C.blue,true);
 txt(s,'Sinh kết quả JSON, bảng CSV và hành trình để vẽ',81,576,1110,42,21,C.muted);
}
// 17 Protocol
{
 const s=slide('Thiết kế thực nghiệm có thể tái lập','Đánh giá tour mở trên mọi ô xuất phát của ba kích thước bàn cờ','KẾT QUẢ THỰC NGHIỆM','Nguồn: thực nghiệm tự chạy ngày 09/12/2026',[],[SRC.exp]);
 table(s,[['Thiết lập','Giá trị'],['Số ca xuất phát','25 + 36 + 64 = 125'],['Số thuật toán và lặp','3 thuật toán, mỗi ca chạy 3 lần'],['Ngân sách DFS','20.000 nút / ca / lần chạy'],['Đo thời gian','Trung vị 3 lần, chỉ đo solve()'],['Kiểm tra lời giải','Hàm valid() độc lập sau mỗi lần tìm thấy']],74,226,1136,336,[365,771],19);
 txt(s,'Cùng thứ tự hướng và quy tắc phá hòa, chạy CPU cục bộ',80,589,1100,38,20,C.blue,true);
}
// 18 Results chart
{
 const s=slide('Sắp nhánh cải thiện tỷ lệ tìm thấy lời giải','Tỷ lệ thành công dưới giới hạn 20.000 nút, mỗi kích thước thử mọi ô','KẾT QUẢ THỰC NGHIỆM','Nguồn: thực nghiệm nhóm, 25 / 36 / 64 ô xuất phát, tour mở',[
 'Kết quả 5×5 chịu ràng buộc màu xuất phát nên mẫu số gồm cả các ca bất khả thi. Không so sánh phần trăm giữa kích thước như một thước đo độ khó thuần túy.'
 ],[SRC.exp]);
 const chart=s.charts.add('bar',{position:{left:78,top:230,width:770,height:376},categories:['5×5','6×6','8×8'],series:['dfs','greedy','ordered'].map((a,i)=>({name:aNames[a],values:[5,6,8].map(n=>Number((summary(n,a).found/(n*n)).toFixed(12))),fill:[C.navy,C.cyan,C.blue][i],valuesFormatCode:'0%'})),barOptions:{direction:'column',grouping:'clustered',gapWidth:85},hasLegend:true,legend:{position:'bottom',textStyle:{typeface:FONT,fontSize:'13pt'}},xAxis:{textStyle:{typeface:FONT,fontSize:'17pt',fill:C.ink}},yAxis:{min:0,max:1,majorUnit:.25,numberFormatCode:'0%',textStyle:{typeface:FONT,fontSize:'13pt'},majorGridlines:{style:'solid',fill:C.line,width:1}},dataLabels:{showValue:true,showSeriesName:false,showCategoryName:false,showPercent:false,showLegendKey:false,numberFormatCode:'0%',numberFormatSourceLinked:false,position:'outEnd',textStyle:{typeface:FONT,fontSize:'12pt',fill:C.ink}},chartFill:'none',plotAreaFill:'none'});
 panel(s,'Bàn 8×8','DFS cố định: 0/64\nWarnsdorff: 63/64\nCó quay lui: 64/64',905,252,300,205);
 txt(s,'0/64 nghĩa là chưa tìm thấy trong giới hạn, không phải vô nghiệm',904,486,295,117,18,C.red);
}
// 19 Effort
{
 const s=slide('Chi phí tìm kiếm trên bàn 8×8','Trung vị trên 64 ô xuất phát, thời gian chỉ gồm hàm solve()','KẾT QUẢ THỰC NGHIỆM','Nguồn: thực nghiệm nhóm trên CPU cục bộ, Python '+DATA.metadata.python,[],[SRC.exp]);
 table(s,[['Thuật toán','Tìm thấy','Nút trung vị','Thời gian (ms)'],...['dfs','greedy','ordered'].map(a=>{const g=summary(8,a);return[aNames[a],g.found+'/64',String(g.median_nodes).replace('20000','20.000'),comma(g.median_ms,3)];})],74,253,1136,233,[365,210,260,301],20);
 panel(s,'Cách đọc số đo','DFS bị cắt ở 20.000 nút. Số đo này không phải thời gian tìm ra lời giải.',84,518,1070,103);
}
// 20 open tour
{
 const rec=DATA.records.find(r=>r.board===8&&r.algorithm==='ordered'&&r.start===0);
 const s=slide('Một hành trình phủ đủ 64 ô','Các số trên bàn cờ biểu diễn thứ tự thăm ô, bắt đầu từ góc trên trái','KẾT QUẢ THỰC NGHIỆM','Nguồn: hành trình thật từ Warnsdorff + quay lui, ca 8×8, start = 0',[],[SRC.exp]);
 board(s,8,85,217,403,{path:rec.path,numbers:true});
 panel(s,'Kiểm tra tự động','Đủ 64 ô khác nhau. Toàn bộ 63 cặp liên tiếp đều là nước mã hợp lệ.',565,236,625,154);
 panel(s,'Tiêu chí của ca thử','Chỉ yêu cầu đường đi phủ hết. Điều kiện quay về ô đầu không thuộc bộ đo tour mở.',565,431,625,164);
}
// 21 failure
{
 const fail=DATA.records.find(r=>r.board===8&&r.algorithm==='greedy'&&r.status!=='found');
 const s=slide('Warnsdorff vẫn có thể mắc kẹt','Một ca thực tế cho thấy lựa chọn cục bộ chưa đủ để bảo đảm lời giải','PHÂN TÍCH KẾT QUẢ','Nguồn: ca thất bại thật của Warnsdorff trên bàn 8×8',[
 'Các ô đỏ chưa được thăm. Mô hình tham lam không quay lại quyết định trước. Thay thứ tự phá hòa có thể thay đổi ô thất bại và tỷ lệ thành công.'
 ],[SRC.pohl,SRC.exp]);
 board(s,8,88,220,393,{path:fail.path,numbers:true,failure:true});
 const rr=Math.floor(fail.start/8),cc=fail.start%8;
 panel(s,'Ca quan sát','Ô xuất phát ('+rr+', '+cc+'), chỉ số từ 0. Đi được '+fail.path.length+'/64 ô rồi hết nước hợp lệ.',557,231,633,155);
 panel(s,'Cách khắc phục','Giữ các lựa chọn đã bỏ qua và quay lui khi gặp ngõ cụt. Trong bộ 8×8 này, cả 64 ca đều tìm được.',557,424,633,177);
}
// 22 Closed tour
{
 const path=DATA.closed8.path;
 const s=slide('Tour kín cần thêm cạnh cuối về đầu','Đây là một ca chạy riêng với điều kiện closed = True','KẾT QUẢ THỰC NGHIỆM','Nguồn: closed8 trong results.json, đã kiểm tra độc lập',[
 'Màu xanh lá đánh dấu ô đầu, màu đỏ đánh dấu ô cuối. Cạnh nối nét cyan biểu diễn nước quay về, không phải thêm một ô mới.'
 ],[SRC.sch,SRC.exp]);
 const b=board(s,8,89,222,389,{path});const last=path.at(-1),first=path[0];
 dot(s,b.x+(last%8+.5)*b.cell,b.y+(Math.floor(last/8)+.5)*b.cell,7,C.red);
 line(s,b.x+(last%8+.5)*b.cell,b.y+(Math.floor(last/8)+.5)*b.cell,b.x+(first%8+.5)*b.cell,b.y+(Math.floor(first/8)+.5)*b.cell,C.cyan,4);
 panel(s,'64 đỉnh, 64 cạnh của hành trình','Ô cuối nối được về ô đầu bằng một nước mã. Mỗi ô vẫn xuất hiện một lần trong danh sách path.',555,240,630,174);
 panel(s,'Phạm vi kết luận','Một lời giải xác nhận tồn tại cho ca này. Định lý Schwenk cung cấp kết luận cho cả lớp bàn chữ nhật.',555,451,630,148);
}
// 23 parity results
{
 const s=slide('Bàn 5×5 cho thấy vai trò của lý thuyết','13/25 ca thành công phù hợp với điều kiện cần về màu ô xuất phát','PHÂN TÍCH KẾT QUẢ','Nguồn: Pohl (1967) và toàn bộ 25 ca 5×5 của nhóm',[],[SRC.pohl,SRC.exp]);
 const rows=DATA.records.filter(r=>r.board===5&&r.algorithm==='ordered');
 for(const r of rows){const x=100+(r.start%5)*69,y=245+Math.floor(r.start/5)*69;shape(s,'5x5 start outcome '+r.start,x,y,65,65,r.status==='found'?C.blue:'#E8EDF4');const q=txt(s,r.status==='found'?'✓':'×',x,y+14,65,44,23,r.status==='found'?'#FFFFFF':'#7B8EA7',true);q.text.alignment='center';}
 panel(s,'13 ô màu nhiều hơn','Cả 13 ô xuất phát của màu có 13 ô đều tìm được tour mở trong cấu hình này.',561,244,620,151);
 panel(s,'12 ô màu còn lại','Đường đi Hamilton phủ 25 ô phải bắt đầu và kết thúc cùng màu, nên 12 vị trí này không thể là điểm đầu.',561,425,620,174);
}
// 24 evaluation
{
 const s=slide('Đánh giá và hướng ứng dụng','Ưu tiên lời giải đúng, phép đo rõ và giới hạn được công bố','PHÂN TÍCH, ĐÁNH GIÁ','Nguồn: kết quả thực nghiệm và phân tích của nhóm',[],[SRC.exp,SRC.hamilton]);
 panel(s,'Ưu điểm','Dữ liệu nhỏ, mô hình hóa rõ. Heuristic giảm số nhánh cần thử và kiểm tra được từng hành trình.',80,232,516,160);
 panel(s,'Giới hạn','Chỉ thử bàn vuông không có ô cấm. Phá hòa cố định. Thời gian phụ thuộc máy và tải hệ thống.',678,232,516,160);
 panel(s,'Ứng dụng trực tiếp','Dạy đồ thị, minh họa không gian trạng thái, kiểm thử chiến lược tìm kiếm và tạo câu đố.',80,428,516,171);
 panel(s,'Hướng mở rộng','Bàn có ô cấm, nhiều ô xuất phát, ràng buộc quay về và kiểm tra tính liên thông để cắt nhánh.',678,428,516,171);
}
// 25 Complexity
{
 const s=slide('Độ phức tạp và tài nguyên','Đặt V = m×n, mỗi ô có tối đa 8 láng giềng','PHÂN TÍCH, ĐÁNH GIÁ','Nguồn: phân tích trực tiếp cài đặt knight_tour.py',[
 'O(8^V) là một cận trên thô của cây tìm kiếm quay lui. Đồ thị nước mã có bậc bị chặn nên lưu danh sách kề tốn O(V). Không suy ra mọi bàn chữ nhật đều cần thời gian mũ, vì có thuật toán xây dựng riêng cho những lớp bàn cờ.'
 ],[SRC.exp,SRC.sch]);
 panel(s,'Sinh đồ thị','O(V + E). Với nước mã, E ≤ 4V nên kích thước danh sách kề tăng tuyến tính theo số ô.',80,237,516,160);
 panel(s,'Warnsdorff tham lam','O(V) với tối đa 8 ứng viên mỗi bước và phép đếm bậc trực tiếp như cài đặt.',678,237,516,160);
 panel(s,'Quay lui','Trường hợp xấu tăng theo số mũ. Một cận trên thô là O(8^V), dù heuristic thường giảm nhánh thực tế.',80,431,516,172);
 panel(s,'Bộ nhớ','O(V) cho đồ thị bậc bị chặn, visited, path và ngăn xếp đệ quy.',678,431,516,172);
}
// 26 conclusion
{
 const s=slide('Kết luận','Đồ thị cung cấp mô hình, heuristic định hướng và quay lui phục hồi lựa chọn','TỔNG KẾT', 'Nguồn: tổng hợp lý thuyết và thực nghiệm của nhóm',[
 'Khép lại bằng ba ý: phải mô hình hóa đúng, heuristic không phải chứng minh, và mọi kết quả cần được xác minh. Có thể mời lớp đề xuất cách chọn hướng khi hai ô có cùng bậc.'
 ],[SRC.exp,SRC.pohl,SRC.sch]);
 const points=[['01','Mã đi tuần là tìm đường đi Hamilton trên đồ thị nước mã.'],['02','Tour mở và tour kín có điều kiện đích khác nhau.'],['03','Trên 8×8, Warnsdorff có quay lui đạt 64/64 ô xuất phát.'],['04','Hết ngân sách tìm kiếm chưa đủ để kết luận không có lời giải.']];
 points.forEach(([n,t],i)=>{const y=232+i*91;txt(s,n,82,y,77,56,30,C.blue,true);txt(s,t,188,y+4,982,68,23);});
}
// 27 references
{
 const s=slide('Tài liệu tham khảo','Tài liệu học phần, bài báo gốc và mã thực nghiệm đi kèm','TÀI LIỆU');
 const refs=[
 ['1','Nguyễn Hoàng Điệp. Tài liệu học phần Trí tuệ nhân tạo','Đề cương, Slide 02 về DFS và Slide 03 về heuristic trong Drive đã cung cấp'],
 ['2','Ira Pohl (1967). A method for finding Hamilton paths and Knight’s tours','Communications of the ACM 10(7), 446–449. DOI: 10.1145/363427.363463'],
 ['3','Allen J. Schwenk (1991). Which Rectangular Chessboards Have a Knight’s Tour?','Mathematics Magazine 64(5), 325–332. Định lý về tour kín trên bàn chữ nhật'],
 ['4','William T. Trotter. Math 3012 Applied Combinatorics, Lecture 8','Georgia Tech. Định nghĩa đường đi, chu trình Hamilton và đồ thị hai phía'],
 ['5','Thực nghiệm tự chạy ngày 09/12/2026','knight_tour.py, results.json, summary.csv. 125 ô xuất phát, 3 thuật toán']
 ];
 refs.forEach(([n,t,b],i)=>{const y=222+i*78;txt(s,n,75,y,45,40,22,C.blue,true);txt(s,t,134,y,1060,31,17.5,C.ink,true);txt(s,b,134,y+34,1060,37,15,C.muted);});
 note(s,['Các liên kết đầy đủ nằm trong ghi chú của các slide tương ứng. Không trình bày chương trình minh họa như một phần mềm đã triển khai của học phần.'],[SRC.drive,SRC.dfs,SRC.heur,SRC.pohl,SRC.sch,SRC.hamilton,SRC.exp,SRC.canva]);
}

if(p.slides.items.length!==27)throw Error('Wrong slide count');
await fs.writeFile('heading-log.json',JSON.stringify(headingLog,null,2));
await fs.writeFile('sources.json',JSON.stringify(SRC,null,2));
console.log('Created',p.slides.items.length,'slides');
await fs.mkdir('renders',{recursive:true});
for(const[i,s]of p.slides.items.entries()){
 const file='renders/slide-'+String(i+1).padStart(2,'0');
 const png=await p.export({slide:s,format:'png',scale:1.25});
 await fs.writeFile(file+'.png',new Uint8Array(await png.arrayBuffer()));
 const lay=await s.export({format:'layout'});await fs.writeFile(file+'.json',await lay.text());
 console.log('Rendered',i+1);
}
const candidate=path.resolve('candidate.pptx');
await(await PresentationFile.exportPptx(p)).save(candidate);
const result=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,
 finalPath:ROOT+'/final/Phan_1_Do_thi_Hamilton_Ma_di_tuan_trinh_chieu.pptx',pythonExecutable:PY,
 integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--validate-bullet-geometry',
             ...[5,8,10,12,14,17,19].flatMap(n=>['--require-native-table-slide',String(n)])],
 fontPolicy:{basis:'design',families:[FONT]},
 requiredNativeTableOwnerSlides:[5,8,10,12,14,17,19],requiredNativeChartOwnerSlides:[18],
 materializeLiteralChartWorkbooks:true,
 chartSources:{'ppt/slides/charts/chart1.xml':'Thực nghiệm ngày 09/12/2026, experiment/results.json. Tỷ lệ found trên mọi ô xuất phát: 25, 36, 64. Ba thuật toán, giới hạn DFS 20000 nút. Tỷ lệ làm tròn 12 chữ số thập phân để tương thích Excel, nhãn hiển thị phần trăm nguyên.'},
 verifyArtifactToolImport:true,receiptPath:ROOT+'/build/validation-delivery.json'});
console.log(JSON.stringify(result));
