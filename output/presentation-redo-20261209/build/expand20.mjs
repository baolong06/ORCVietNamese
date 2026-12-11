import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';

const ROOT=path.resolve('..');
const SOURCE='C:/Users/LuongBaoLong/Desktop/Slide_Hamilton_va_OCR_20261209/Bao_cao_Tri_tue_nhan_tao_Hamilton_va_OCR_dong_bo.pptx';
const SKILL='C:/Users/LuongBaoLong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const PY='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
process.env.RUNTIME_NODE_MODULES='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(SKILL+'/container_tools/native_layout_slots.mjs'));
const H=JSON.parse(await fs.readFile(ROOT+'/hamilton-evidence.json','utf8'));
const O=JSON.parse(await fs.readFile(ROOT+'/ocr-evidence.json','utf8'));
const TRACE=JSON.parse(await fs.readFile(ROOT+'/trace.json','utf8'));
const PAPER=JSON.parse(await fs.readFile(ROOT+'/sources/paper-results.json','utf8'));
const p=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
p.slides.keep([0]);
const F='Arial',C={blue:'#1764DC',dark:'#142644',muted:'#536881',pale:'#EEF5FF',line:'#C9DDF5',cyan:'#47A8EF',red:'#C7404C',green:'#167C68'};
const none={style:'solid',fill:'none',width:0};let serial=0;
function rect(s,name,x,y,w,h,fill='none',round=0,border='none'){
 const q=s.shapes.add({name,geometry:round?'roundRect':'rect',position:{left:x,top:y,width:w,height:h},fill,line:{style:'solid',fill:border,width:border==='none'?0:1}});
 if(round)q.borderRadius=round;return q;
}
function text(s,t,x,y,w,h,size=20,color=C.dark,bold=false,name='Text',align='left'){
 const q=rect(s,name,x,y,w,h);q.text=t;q.text.style={fontFamily:F,fontSize:size+'pt',color,bold,insets:0,wrap:'word',verticalAlignment:'top',alignment:align};return q;
}
function line(s,x1,y1,x2,y2,color=C.blue,width=2){
 const x=Math.min(x1,x2),y=Math.min(y1,y2),w=Math.max(.1,Math.abs(x2-x1)),h=Math.max(.1,Math.abs(y2-y1));
 return s.shapes.add({name:'Connection',geometry:'custom',position:{left:x,top:y,width:w,height:h},fill:'none',line:{style:'solid',fill:color,width},customPaths:[{width:w,height:h,commands:[{moveTo:{x:x1-x,y:y1-y}},{lineTo:{x:x2-x,y:y2-y}}]}]});
}
function arrow(s,x1,y1,x2,y2,color=C.blue){
 line(s,x1,y1,x2,y2,color,2);const a=Math.atan2(y2-y1,x2-x1),d=10;
 line(s,x2,y2,x2-d*Math.cos(a-.5),y2-d*Math.sin(a-.5),color,2);
 line(s,x2,y2,x2-d*Math.cos(a+.5),y2-d*Math.sin(a+.5),color,2);
}
function label(s,title,body,x,y,w,h=150){text(s,title,x,y,w,37,22,C.blue,true,'Panel heading');text(s,body,x,y+47,w,h-47,20);}
function note(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}
function pill(s,t,x,y,w,color=C.blue){rect(s,'Step band',x,y,w,43,color,7);text(s,t,x+10,y+8,w-20,29,17,'#FFFFFF',true,'Panel heading');}
function table(s,values,x,y,w,h,widths,size=18){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width:w,height:h,columnWidths:widths,values});
 t.borders.assign({style:'solid',fill:C.line,width:.7});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const q=t.getCell(r,c);q.fill=r===0?C.blue:r%2?C.pale:'#FFFFFF';q.text.style={fontFamily:F,fontSize:size+'pt',color:r===0?'#FFFFFF':C.dark,bold:r===0,insets:4,alignment:c===0?'left':'center',verticalAlignment:'middle'};
 }
 return t;
}
async function pic(s,name,x,y,w,h,alt){const b=await fs.readFile(ROOT+'/assets/'+name);return s.images.add({blob:b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),contentType:'image/png',alt,fit:'contain',position:{left:x,top:y,width:w,height:h}});}
function board(s,n,x,y,size,{path=[],numbers=false,fail=false,head=null}={}){
 for(let i=1;i<path.length;i++){const dr=Math.abs(Math.floor(path[i]/n)-Math.floor(path[i-1]/n)),dc=Math.abs(path[i]%n-path[i-1]%n);if(!((dr===1&&dc===2)||(dr===2&&dc===1)))throw Error('Invalid knight path '+path);}
 const cell=size/n,steps=new Map(path.map((v,i)=>[v,i+1]));
 for(let r=0;r<n;r++)for(let c=0;c<n;c++){
  const v=r*n+c;rect(s,'Square '+v,x+c*cell,y+r*cell,cell,cell,fail&&!steps.has(v)?'#F4C4C8':(r+c)%2?'#CEE2FA':'#F4F8FF',0,'#FFFFFF');
  if(numbers&&steps.has(v))text(s,String(steps.get(v)),x+c*cell,y+r*cell+cell*.27,cell,cell*.6,n===8?13:17,C.dark,false,'Visit order '+v,'center');
 }
 if(!numbers)for(let j=1;j<path.length;j++){
  const a=path[j-1],b=path[j];line(s,x+(a%n+.5)*cell,y+(Math.floor(a/n)+.5)*cell,x+(b%n+.5)*cell,y+(Math.floor(b/n)+.5)*cell,C.blue,2);
 }
 if(head!==null){const r=Math.floor(head/n),c=head%n;const q=s.shapes.add({name:'Knight',geometry:'ellipse',fill:C.blue,line:none,position:{left:x+(c+.2)*cell,top:y+(r+.2)*cell,width:cell*.6,height:cell*.6}});text(s,'M',x+c*cell,y+(r+.22)*cell,cell,cell*.6,18,'#FFFFFF',true,'Knight label','center');}
}
const SRC={
 pohl:'Ira Pohl (1967). A method for finding Hamilton paths and Knight’s tours. Communications of the ACM 10(7), 446–449. https://doi.org/10.1145/363427.363463',
 hamilton:'William T. Trotter, Georgia Tech, Math 3012 Lecture 8. Hamiltonian paths and cycles. https://trotter.math.gatech.edu/math-3012/3012-Lecture-8.pdf',
 ownH:'Thực nghiệm của nhóm: output/hamilton-slides-20261209/knight_tour.py và experiment/results.json. 125 điểm đầu, 3 thuật toán, mỗi ca lặp 3 lần, Python 3.12.16, giới hạn hai bản DFS 20.000 nút',
 uit:'Nguyen, Vo, Nguyen (2022). UIT-HWDB: Using Transferring Method to Construct A Novel Benchmark for Evaluating Unconstrained Handwriting Image Recognition in Vietnamese. arXiv:2211.05407. https://arxiv.org/pdf/2211.05407',
 ctc:'Graves et al. (2006). Connectionist Temporal Classification. ICML, 369–376. https://www.cs.toronto.edu/~graves/icml_2006.pdf',
 release:'UIT-HWDB official release: 110745 word,7273 line,1144 paragraph. https://github.com/nghiangh/UIT-HWDB-dataset',
 ownO:'Project models/full-corpus-20261208: protocol.json, provenance.json, result.json, test_results.json. Sáu checkpoint chọn bằng validation, greedy CTC, không LLM hậu xử lý',
 trace:'Luồng tensor thật của CRNN–BiLSTM, checkpoint joint epoch28, SHA256 19e5e7fe94b0afc54e441b1ff0f1faba0bd4bad96eee876b5c786c749d3de8f9. build/trace_model.py và trace.json ngày 09/12/2026'
};
const m=p.masters.add('Explanatory blue white master');
rect(m,'Blue white background',0,0,1280,720,'linear(25deg, #FFFFFF 0%, #EDF5FF 60%, #91C2F5 100%)');
rect(m,'White content',27,22,1226,649,'#FFFFFF/96',20,'#C9DDF5');
text(m,'BÀI TẬP LỚN TRÍ TUỆ NHÂN TẠO',63,684,1000,18,9.5,C.muted);
addSlideNumber(m,{position:{left:1160,top:682,width:52,height:22},style:{fontFamily:F,fontSize:'10pt',color:C.muted,alignment:'right',insets:0}});
const L=p.layouts.add('Problem to evidence');L.setParentLayoutId(m.id);
const K=defineLayoutSlot(L,{name:'Section',type:'body',index:2,position:{left:64,top:42,width:1140,height:27},style:{fontFamily:F,fontSize:'11pt',color:C.blue,bold:true,insets:0}});
const T=defineLayoutSlot(L,{name:'Title',type:'title',index:0,position:{left:64,top:80,width:1140,height:61},style:{fontFamily:F,fontSize:'32pt',color:C.dark,bold:true,insets:0}});
const U=defineLayoutSlot(L,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:148,width:1140,height:54},style:{fontFamily:F,fontSize:'17pt',color:C.muted,insets:0}});
const outline=[];
function slide(t,u,k,source,cues,refs){
 for(const a of [t,u,k])if(a.endsWith('.'))throw Error('Heading punctuation');
 const s=p.slides.add({layoutId:L.id});fillLayoutSlot(s,K,k);fillLayoutSlot(s,T,t);fillLayoutSlot(s,U,u);
 text(s,source,64,640,1136,23,9.5,C.muted,false,'Source footnote');note(s,cues,refs);outline.push({slide:p.slides.items.length,title:t,subtitle:u,section:k});return s;
}

// 1. Existing common cover, with a simple oral roadmap in the notes.
note(p.slides.items[0],[
 'Đi theo cùng mạch cho hai đề tài: đặt vấn đề, giải pháp, dữ liệu, luồng xử lý và kết quả paper. Sau đó đối chiếu thực nghiệm của nhóm với giới hạn tương ứng. Phần 1 dùng Pohl 1967, phần 2 dùng UIT-HWDB 2022. Hai bài toán dùng thước đo khác nhau, không so trực tiếp 64/64 với CER.'
],[SRC.pohl,SRC.uit]);

// HAMILTON: problem -> solution -> input -> execution -> paper -> group.
{
 const fail=H.original_experiment.records.find(r=>r.board===8&&r.algorithm==='greedy'&&r.status==='dead_end');
 const s=slide('Mã đi tuần khó ở quyết định nào?','Tìm 63 bước đi hợp lệ để thăm đủ 64 ô, mỗi ô đúng một lần','PHẦN 1 / 01 ĐẶT VẤN ĐỀ',
 'Nguồn: định nghĩa Hamilton và một ca Warnsdorff mắc kẹt thật của nhóm',[
  'Hình là ca 8×8 khởi đầu ở (2,4), chỉ số từ 0. Warnsdorff tham lam dừng sau 60 ô, còn 4 ô đỏ chưa đi. Không có nước hợp lệ ở vị trí cuối không chứng minh bàn vô nghiệm, mà cho thấy quyết định trước có thể làm mất lời giải. Hamilton xét phủ đỉnh, Euler xét phủ cạnh. Bản tour mở dùng 63 cạnh, bản tour kín cần thêm cạnh từ ô cuối về đầu.'
 ],[SRC.hamilton,SRC.pohl,SRC.ownH]);
 board(s,8,82,224,384,{path:fail.path,numbers:true,fail:true});
 text(s,'Một ca thực tế chỉ đi được 60/64 ô',80,610,510,28,17,C.red,true);
 label(s,'Mô hình hóa bằng đồ thị','Ô cờ là đỉnh. Hai ô nối cạnh khi chênh hàng/cột là (1,2) hoặc (2,1).',550,224,640,140);
 label(s,'Vì sao thử tuần tự quá tốn?','Mỗi bước có tối đa 8 lựa chọn. Quyết định sớm có thể để lại ô không còn đường tới.',550,388,640,146);
 text(s,'Cần chọn nhánh để có thể phủ đủ bàn cờ',550,555,640,65,23,C.blue,true);
}

{
 const s=slide('Bài toán Hamilton nhìn từ đồ thị','Mã đi tuần là bài toán tìm một Hamilton path trên đồ thị nước mã','PHẦN 1 / 02 CƠ SỞ LÝ THUYẾT',
 'Nguồn: định nghĩa Hamilton path và mô hình hóa knight graph',[ 
  'Đổi bàn cờ thành đồ thị giúp tách phần luật khỏi phần tìm kiếm. Mỗi ô là một đỉnh V, mỗi nước mã là một cạnh E. Một lời giải mở là dãy v0 đến v63 sao cho mỗi đỉnh xuất hiện đúng một lần và hai đỉnh kề nhau nối bằng nước mã. Nếu yêu cầu quay về ô đầu thì thêm điều kiện cạnh cuối–đầu, tạo chu trình Hamilton.',
  'Mã đi tuần chỉ là một bài toán cụ thể trên knight graph. Tên Hamilton không có nghĩa mọi đồ thị hoặc mọi bàn cờ đều có lời giải; bộ giải vẫn phải kiểm tra hành trình cuối cùng.'
 ],[SRC.hamilton,SRC.pohl]);
 board(s,5,86,231,286,{path:[0,7,14,23,16,5],numbers:false,head:0});
 text(s,'5 nước mã trên bàn 5×5',72,535,330,30,18,C.blue,true,'Panel heading','center');
 label(s,'Đỉnh V','25 ô cờ, mỗi ô tương ứng một đỉnh.',460,230,324,140);
 label(s,'Cạnh E','Nối hai ô khi chênh hàng/cột là (1,2) hoặc (2,1).',460,405,324,155);
 label(s,'Điều kiện Hamilton','|path| = |V|, không lặp đỉnh, mọi cặp liên tiếp thuộc E.',850,230,340,155);
 label(s,'Đầu ra cần kiểm chứng','Dãy ô theo thứ tự đi, đủ 25 ô và không trùng.',850,405,340,155);
 text(s,'Tìm đường trên đồ thị → rồi xác minh lại hành trình',460,590,730,38,22,C.blue,true);
}

{
 const tie=H.tie_example,cs=tie.candidates;
 const s=slide('Ưu tiên ô khó đi, xử lý hòa có thông tin','Warnsdorff chọn bậc còn lại nhỏ nhất, Pohl xét thêm một mức khi hòa','PHẦN 1 / 03 GIẢI PHÁP',
 'Nguồn: Pohl (1967), phần Generalization and Analysis; ví dụ điểm tính từ bàn cờ',[
  'Bậc còn lại là số ô kề chưa thăm. Ở ví dụ sau hai ô 0,17, hai ứng viên 2,32 có cùng bậc3. Minh họa theo mô tả Pohl: cộng số đường tiếp ở mức sau và chọn tổng nhỏ hơn. Các tổng14 và17 được tính trên trạng thái này, không phải bảng số của paper. Dù heuristic hợp lý, Pohl không chứng minh quy tắc luôn giải mọi đồ thị. Chương trình nhóm dùng phương án khác để phục hồi: Warnsdorff xếp nhánh cộng DFS quay lui, chưa tái hiện nguyên vẹn phá hòa nhiều mức của Pohl.'
 ],[SRC.pohl,SRC.ownH]);
 pill(s,'1. Ưu tiên bậc còn lại nhỏ nhất',78,225,510);
 text(s,'d(v) = số ô kề v chưa thăm',92,286,500,44,24,C.blue,true);
 text(s,'Đi vào ô ít lối thoát trước để tránh bỏ lại một vùng bị cô lập về cuối.',92,349,492,98,22);
 text(s,'2. Nếu bằng nhau, nhìn thêm một mức',92,499,500,70,22,C.dark,true,'Panel heading');
 text(s,'Ví dụ tự tính: ở ô 17, đã đi 0 và 17',683,225,515,42,20,C.muted);
 table(s,[['Ứng viên','d(v)','Tổng mức sau'],['Ô 2  (0,2)','3','14'],['Ô 32 (4,0)','3','17']],682,293,516,205,[201,104,211],18);
 text(s,'Chọn ô 2 trong ví dụ này',689,533,500,43,24,C.blue,true);
 text(s,'Nhóm bổ sung quay lui để thử nhánh khác khi đi vào ngõ cụt',92,588,1110,36,19,C.muted);
}
{
 const s=slide('Dữ liệu đầu vào gồm bàn cờ và điểm bắt đầu','Không cần tập huấn luyện, mỗi cấu hình là một bài toán tìm kiếm','PHẦN 1 / 04 CA DỮ LIỆU',
 'Nguồn: ca thí nghiệm được mô tả trong Pohl (1967) và giao thức tự chạy của nhóm',[
  'Paper xét mọi điểm đầu 8×8 dưới năm thứ tự hướng cố định cho Warnsdorff ban đầu, sau đó đánh giá bản phá hòa mức2, và báo tìm được tour20×20,40×40. Nhóm có bộ125 điểm đầu trên5×5,6×6,8×8, ba thuật toán và mỗi ca lặp3lần. Đây là cấu hình đồ thị sinh từ luật, không phải dataset học máy. Phải giữ ô hiện tại, tập đã thăm và đường đi, vì chỉ biết vị trí hiện tại chưa đủ xác định trạng thái.'
 ],[SRC.pohl,SRC.ownH]);
 label(s,'Thiết kế trong paper','Bàn 8×8, thử mọi ô xuất phát. Warnsdorff ban đầu được thử với 5 thứ tự hướng.',82,228,520,164);
 label(s,'Biểu diễn một ca','Input: n = 8, start = 0\nState: current, visited, path\nOutput: hành trình hoặc trạng thái dừng',82,424,520,172);
 pill(s,'Bộ kiểm thử của nhóm',682,226,512);
 table(s,[['Bàn cờ','Đỉnh / cạnh','Điểm đầu'],['5×5','25 / 48','25'],['6×6','36 / 80','36'],['8×8','64 / 168','64']],682,294,512,260,[176,184,152],18);
 text(s,'125 điểm đầu, 3 thuật toán, 3 lần lặp',684,581,512,38,18,C.blue,true);
}
{
 const rec=H.original_experiment.records.find(r=>r.board===8&&r.algorithm==='ordered'&&r.start===0);
 const s=slide('Một bàn cờ đi qua bộ giải như thế nào?','Theo dấu một ca 8×8, ô xuất phát 0, từ tạo đồ thị đến xác minh lời giải','PHẦN 1 / 05 LUỒNG HOẠT ĐỘNG',
 'Nguồn: trace giải thuật từ knight_tour.py, dữ liệu thật của nhóm',[
  'Với thứ tự hướng cố định MOVES, ô0 có láng giềng17,10. Cả hai có bậc5, nhóm chọn17 do thứ tự cố định. Tiếp tục lập ứng viên, xếp bậc, đánh dấu và đệ quy. Nếu nhánh thất bại, pop đường đi và bỏ visited rồi thử nhánh kế. Giới hạn 20000nút tạo trạng thái budget riêng, không báo vô nghiệm. Hàm valid xác minh đủ ô, uniqueness và mỗi cặp đúng nước mã. Ma trận bên phải là đường đi thực tế của ca này. Chỉ tour kín mới cần kiểm tra cạnh cuối về đầu.'
 ],[SRC.ownH]);
 const x=81,w=669,ys=[224,311,398,485];
 const steps=[['1','Sinh danh sách kề','adj[0] = [17,10], mỗi cạnh là một nước mã'],['2','Lọc và xếp ứng viên','Bỏ ô đã thăm, ưu tiên bậc còn lại nhỏ'],['3','Đi tiếp hoặc quay lui','Thêm ô vào path, phục hồi nếu gặp ngõ cụt'],['4','Xác minh đầu ra','64 ô khác nhau, 63 nước đi hợp lệ']];
 steps.forEach(([n,t,b],i)=>{text(s,n,x,ys[i],48,55,29,C.blue,true);text(s,t,x+70,ys[i],w-70,35,21,C.dark,true,'Panel heading');text(s,b,x+70,ys[i]+40,w-70,42,18,C.muted);if(i<3)arrow(s,x+20,ys[i]+57,x+20,ys[i]+78);});
 board(s,8,807,226,384,{path:rec.path,numbers:true});
 text(s,'Hành trình hợp lệ của ca start = 0',807,612,384,25,15,C.blue,true);
}

{
 const s=slide('Khi tham lam mắc kẹt, quay lui làm gì?','Giữ heuristic để xếp nhánh, nhưng cho phép phục hồi quyết định trước đó','PHẦN 1 / 06 QUAY LUI',
 'Nguồn: mã knight_tour.py và kết quả chạy của nhóm',[ 
  'Quay lui không xóa heuristic: nó dùng d(v) để thử nhánh có vẻ an toàn trước. Nếu nhánh hiện tại không còn ứng viên hoặc chạm giới hạn, pop ô cuối, bỏ đánh dấu visited và thử ứng viên tiếp theo. Đây là DFS có thứ tự, nên tìm kiếm có hướng thay vì duyệt mù.',
  'Trong code nhóm, trạng thái trả về gồm status, path, nodes và backtracks. Hết ngân sách nodes là trạng thái bị cắt, không được diễn giải thành bài toán vô nghiệm. Với ca thành công, valid() kiểm tra đủ ô, không lặp và mọi cạnh đều là nước mã.'
 ],[SRC.ownH,SRC.pohl]);
 pill(s,'DFS có thứ tự',81,226,280);
 const code=['search(u):','  if len(path) == N: return True','  for v in ordered_unvisited(u):','    mark(v); path.append(v)','    if search(v): return True','    path.pop(); unmark(v)','  return False'];
 code.forEach((t,i)=>text(s,t,90,286+i*38,535,32,18,i===0||i===1||i===6?C.blue:C.dark,i===0||i===6,'Code line'));
 board(s,8,800,243,362,{path:H.original_experiment.closed8.path.slice(0,6),numbers:true,head:40});
 text(s,'6 ô đầu của một trace hợp lệ',785,615,415,28,17,C.blue,true,'Panel heading','center');
 text(s,'Giới hạn 20.000 nút, sau đó trả trạng thái hết ngân sách',90,597,650,38,17,C.muted);
}

{
 const s=slide('Pohl báo cáo kết quả gì trong paper?','So sánh quy tắc Warnsdorff ban đầu và cách phá hòa xét thêm một mức','PHẦN 1 / 07 KẾT QUẢ PAPER',
 'Nguồn: Pohl, Communications of the ACM 10(7), 1967, tr. 446–449',[
  'Đây là kết quả tác giả công bố, không phải chạy lại của nhóm. Paper viết Warnsdorff ban đầu thất bại12lần khi thử mọi ô8×8 dưới5thứtựhướng, trung vị3thấtbại/mỗithứtự. Bản pháhòamức2 thànhcông từ mọiô8×8 trong các thínghiệm tácgiả báo. Paper cũng tìmđược hànhtrình20×20 và40×40, nhưng không lấy thời gian máyB5500 so với Pythonhiệnnay. Tácgiả nêu phảnvídụ cho việc áp dụng heuristic trênđồthịtổngquát, nên thànhcông thựcnghiệm không phải bảochứng toán học cho mọitrườnghợp.'
 ],[SRC.pohl]);
 table(s,[['Trong thí nghiệm của tác giả','Kết quả được báo cáo'],['Warnsdorff, 5 thứ tự hướng','Tổng cộng 12 lần thất bại trên 8×8'],['Phá hòa xét thêm 1 mức','Tìm tour từ mọi ô của bàn 8×8'],['Thử trên bàn lớn','Tạo được tour 20×20 và 40×40']],78,238,1124,263,[494,630],21);
 label(s,'Ý nghĩa','Chất lượng quyết định khi hòa ảnh hưởng trực tiếp khả năng tìm được lời giải.',87,538,1070,86);
}
{
 const rows=['dfs','greedy','ordered'].map(a=>H.original_experiment.summary.find(r=>r.board===8&&r.algorithm===a));
 const s=slide('Nhóm kiểm chứng và bổ sung quay lui','Cùng 64 điểm đầu của bàn 8×8, ngân sách DFS là 20.000 nút mỗi ca','PHẦN 1 / 08 THỰC NGHIỆM NHÓM',
 'Nguồn: kết quả tự chạy của nhóm ngày 09/12/2026, Python 3.12.16 trên CPU',[
  'Hai hướng mở rộng khác nhau: paper pháhòa bằng nhìnthêm, nhóm giữ pháhòa thứtựcốđịnh nhưng thêm DFSquaylui. Kếtquả không chứngminh nhóm táihiện chínhxác Pohl. Thờigian là trungvị3lần choca rồi trungvịtrên64ca. Chỉ đo solve, không tính dựngđồthị. 0/64DFScốđịnh là mọi ca hếtngânsách, không kếtluận vô nghiệm. Tỷlệ thànhcông không thể so vớiCER củaOCR. Chuyển sang phần2: vớiảnhviếttay, khó tự viết bộluật tríchxuất ký tự nên học từdữliệu.'
 ],[SRC.ownH,SRC.pohl]);
 const names=['DFS cố định','Warnsdorff','Warnsdorff + quay lui'];
 table(s,[['Bản nhóm cài đặt','Tìm thấy','Nút trung vị','Thời gian (ms)'],...rows.map((r,i)=>[names[i],r.found+'/64',r.median_nodes===20000?'20.000':String(r.median_nodes),r.median_ms.toFixed(3).replace('.',',')])],78,237,1124,248,[370,205,245,304],20);
 text(s,'Heuristic định hướng, quay lui phục hồi quyết định trước đó',86,527,1105,48,24,C.blue,true);
 text(s,'Giới hạn: hết ngân sách chưa chứng minh vô nghiệm. Tiếp theo: học từ ảnh.',86,590,1105,35,18,C.red);
}


// OCR: problem -> solution -> data -> image trace -> decode/train -> paper -> group.
{
 const s=slide('Vì sao ảnh chữ Việt vẫn dễ đọc sai?','Mục tiêu: chuyển ảnh viết tay thành văn bản Unicode đúng nội dung trên giấy','PHẦN 2 / 01 ĐẶT VẤN ĐỀ',
 'Nguồn: UIT-HWDB, mục III và V-E; một lỗi dấu thật của CRNN–BiLSTM trong project',[
  'OCR offline nhận ảnh pixel, trong khi VNonDB ban đầu là dữliệuonline tọađộnétviết. BàiUIT nói khó khăn chính từdấutiếngViệt, nétnguệchngoạc vàsốítxuấthiện. Ví dụproject groundtruthbé nhưng dựđoánbế, cần bảo toàn dấu chứ không chỉ tạo câu trôichảy. Cácmẫuảnh dùngởđây thuộc heldouttest theo nhómnguồn dù đườngdẫn lịch sử nằmtrain_data. Không dùngLLMhậuxửlý cho vídụ.'
 ],[SRC.uit,SRC.ownO]);
 await pic(s,'error.png',80,229,1120,1120*166/2048,'Ảnh test có lỗi dấu thật');
 text(s,'Nhãn đúng: “cậu bé…”',86,349,525,43,25,C.dark,true);
 text(s,'Dự đoán: “cậu bế…”',680,349,520,43,25,C.red,true);
 label(s,'Khó từ hình ảnh','Nét nối, chữ nguệch ngoạc và dấu nhỏ khiến hình dạng các ký tự gần giống nhau.',86,440,508,158);
 label(s,'Khó từ dữ liệu','Thiếu ảnh viết tay tiếng Việt đủ tự nhiên. Ảnh dựng đen–trắng có thể quá đơn giản.',680,440,520,158);
}
{
 const s=slide('OCR viết tay gồm những lớp nào?','Từ ảnh pixel đến chuỗi ký tự: nhìn hình, học ngữ cảnh, rồi giải mã','PHẦN 2 / 02 CƠ SỞ LÝ THUYẾT',
 'Nguồn: Graves et al. (2006), mô hình CTC; kiến trúc CRNN–BiLSTM của project',[ 
  'OCR offline nhận cả ảnh đã viết xong. Mạng CNN học các nét cục bộ, mô hình tuần tự như BiLSTM ghép thông tin trái–phải và phải–trái, head tuyến tính dự đoán phân phối ký hiệu theo chiều ngang. Vì chiều dài ảnh và chuỗi nhãn khác nhau, CTC cho phép học mà không cần gán tọa độ từng ký tự.',
  'Mục tiêu của project là transcription trung thành với chữ trên giấy. LLM nếu có mục tiêu phụ trong HTR–ConvText chỉ tạo context ở lúc train; inference và chấm điểm vẫn dựa trên ảnh, model và CTC decoder.'
 ],[SRC.ctc,SRC.ownO,SRC.trace]);
 const items=[['Ảnh','pixel 2D','dấu, nét, nền'],['CNN','đặc trưng','mẫu nét cục bộ'],['BiLSTM','chuỗi 1D','ngữ cảnh hai chiều'],['CTC','chuỗi chữ','gộp lặp, bỏ blank']];
 items.forEach(([a,b,c],i)=>{const x=79+i*286;rect(s,'OCR layer',x,250,240,137,i===3?'#DDEEFF':C.pale,12,C.line);text(s,a,x+12,265,216,34,23,C.blue,true,'Panel heading','center');text(s,b,x+12,311,216,28,19,C.dark,true,'Text','center');text(s,c,x+12,346,216,27,16,C.muted,false,'Text','center');if(i<3)arrow(s,x+244,318,x+278,318);});
 text(s,'CTC học căn chỉnh, không cần gán vị trí từng ký tự',86,430,1100,42,22,C.blue,true,'Panel heading','center');
 label(s,'Thách thức tiếng Việt','Giữ đúng ký tự và dấu, vì “bé” và “bế” khác nghĩa.',88,505,500,125);
 label(s,'Đích của hệ thống','Chuyển ảnh sang Unicode đúng nội dung trên giấy.',684,505,500,125);
}

{
 const s=slide('Giải pháp bắt đầu từ dữ liệu tự nhiên hơn','Paper đề xuất Transferring method, nhóm dùng ảnh–nhãn đó để học nhận dạng','PHẦN 2 / 03 GIẢI PHÁP',
 'Nguồn: UIT-HWDB, mục IV-A, Algorithm 1; sơ đồ tạo dữ liệu người dùng cung cấp',[
  'Không gọi UIT-HWDB làpaperđềxuất mộtmôhìnhOCRmới: đónggópchính làcách chuyển online sangoffline vàbenchmark. VNOnDB giữtọađộ/phongcáchviết vànhãn tiếngViệt. IAM dùngđểướclượng phânphốicườngđộ nét/nền. Chuẩnhóavề[0,1], xấpxỉ Beta, lấymẫurồi nhân255. Nhãnvăn bảntừVNOnDB đượcsoát vàsửanhãnsai. Cácnhánh cùng tạocặpảnh-nhãnUIT. Nhóm khôngnhậnlà tựsinh lại corpus, mà sửdụng bảnpháthành.'
 ],[SRC.uit,SRC.release]);
 const boxes=[
  [78,226,270,90,'VNOnDB','Tọa độ nét viết'],[412,226,300,90,'Dựng hình chữ','Giữ phong cách người thật'],
  [78,361,270,90,'IAM','Ảnh viết tay thực tế'],[412,361,300,90,'Nét và nền','Xấp xỉ Beta(α, β)'],
  [791,282,226,112,'Ảnh tổng hợp','Lấy mẫu màu, cường độ'],[1064,307,148,101,'UIT-HWDB','Ảnh và nhãn'],
  [78,513,294,88,'Nhãn gốc VNOnDB','Ground-truth text'],[492,513,312,88,'Kiểm tra, sửa nhãn','Đối chiếu với ảnh']
 ];
 for(const[x,y,w,h,t,b]of boxes){rect(s,'Dataset step',x,y,w,h,w<240?C.blue:C.pale,10,C.line);text(s,t,x+12,y+12,w-24,34,w<160?18:20,w<240?'#FFFFFF':C.dark,true,'Panel heading','center');text(s,b,x+12,y+50,w-24,h-53,16,w<240?'#FFFFFF':C.muted,false,'Text','center');}
 arrow(s,348,271,412,271);arrow(s,348,406,412,406);arrow(s,712,271,791,318);arrow(s,712,406,791,363);arrow(s,1017,338,1064,338);
 arrow(s,372,557,492,557);line(s,804,557,1137,557);arrow(s,1137,557,1137,408);
}
{
 const S=O.protocol.dataset_summary;
 const s=slide('Từ bộ dữ liệu của paper đến tập học của nhóm','Ảnh tổng hợp từ nét viết thật, nhãn là bản chép tiếng Việt','PHẦN 2 / 04 BỘ DỮ LIỆU',
 'Nguồn: paper UIT-HWDB, kho phát hành chính thức và protocol.json của project',[
  'Paper2022 báo hai phầnword110745,line7273, khôngbảngparagraphbenchmark. Khopháthànhhiệncóthêm1144ảnhđoạn. Nhómdùng đủ119162ảnh. Bảngnày làsplitcủaproject, khácsplitoriginalpaper. Mọicropcùngnhómnguồn nằmchungtập, testgiữriêng, nhómnguồnkhôngphải xácnhậnđộclậpngườiviết. Khôngtuyênbốnhãntấtcảđãđọcbằngmắt. Chọncheckpointbằngvalidation trướcchấmtest.'
 ],[SRC.uit,SRC.release,SRC.ownO]);
 table(s,[['Mức ảnh','Train','Validation','Test','Tổng'],...['word','line','paragraph'].map((k,i)=>[['Từ','Dòng','Đoạn'][i],...['train','val','test'].map(a=>S.split_counts[a][k].toLocaleString('de-DE')),S.total_by_kind[k].toLocaleString('de-DE')])],78,235,1124,262,[232,223,223,223,223],20);
 label(s,'Nguồn gốc','Paper đánh giá ảnh từ/dòng. Kho phát hành có thêm ảnh đoạn.',87,518,510,112);
 label(s,'Giao thức nhóm','119.162 ảnh, chia theo nhóm nguồn. Test không đi vào quá trình học.',685,518,510,112);
}

{
 const s=slide('Một mẫu ảnh dòng và nhãn tương ứng','Ví dụ test thật của nhóm, dùng nhãn để chấm điểm sau khi model nhận dạng','PHẦN 2 / 05 MẪU DỮ LIỆU',
 'Nguồn: mẫu line test và trace CRNN–BiLSTM ngày 09/12/2026',[
  'Mẫu này là ảnh line train_data/1/9.jpg theo đường dẫn lịch sử của bộ dữ liệu. Manifest hiện tại đặt nó trong test theo nhóm nguồn, nên tên thư mục train_data không có nghĩa nhóm đã dùng nó để huấn luyện checkpoint này.',
  'Ground-truth đầy đủ là “thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.”. Model nhận ảnh, xuất bản chép, rồi evaluator so với nhãn. Các trường thực tế trong manifest gồm path, kind, text, document, group và image_sha256. Nhóm dùng group để giữ các crop cùng nguồn trong một partition.'
 ],[SRC.ownO,SRC.trace]);
 await pic(s,'input.png',84,227,1110,99,'Mẫu line test thật 2048x181');
 text(s,'Nhãn: '+TRACE.text,88,343,1100,58,21,C.dark,true);
 table(s,[['Thông tin','Mẫu đang minh họa'],['Mức nhận dạng','line, ảnh một dòng'],['Đường dẫn rút gọn','train_data/1/9.jpg'],['Partition hiện tại','test, theo manifest chia nhóm nguồn']],80,410,1120,170,[380,740],18);
 text(s,'Tên thư mục gốc được giữ nguyên. Manifest quyết định mẫu thuộc train, validation hay test.',88,607,1100,30,16,C.muted);
}

{
 const s=slide('Theo dấu một ảnh: pixel thành đặc trưng','Các kích thước dưới đây lấy trực tiếp từ CRNN–BiLSTM đã triển khai','PHẦN 2 / 06 LUỒNG ẢNH',
 'Nguồn: trace mô hình thật ngày 09/12/2026, checkpoint chọn tại joint epoch 28',[
  'Đây làtraceproject chứkhôngtracenguyêngốcTransformerOCRcủapaper. Ảnh2048x181, xửlý safe_gray rồi resizegiữtỷlệcao80 rộng908 làmtrònbộisố4. Chuẩnhóacườngđộ1-p/127.5 tạo tensor[1,1,80,908]. CNN5khối tríchđặctrưng, giảmngang4lần thành227bướcmỗibước256chiều. Heatmap làtensorCNNthật, chỉminhhọa giátrịđặctrưng khônglàbảnđồvịtríkýtự. BiLSTM xửlý227vector cảhaichiều vàgiữnguyêndài227. Linearhead sinh212logits mỗi bước:211kýhiệu+blank.'
 ],[SRC.trace,SRC.ownO]);
 pill(s,'1. Nhận ảnh gốc',79,225,327);pill(s,'2. Chuẩn hóa ảnh',476,225,327);pill(s,'3. CNN và BiLSTM',873,225,327);
 await pic(s,'input.png',82,306,321,321*181/2048,'Ảnh gốc 2048x181');
 await pic(s,'normalized.png',480,306,319,319*80/908,'Ảnh xám thực sự đưa vào mạng');
 await pic(s,'features.png',877,297,319,96,'Heatmap từ 227x256 giá trị đặc trưng CNN thực tế');
 arrow(s,414,334,463,334);arrow(s,812,334,860,334);
 text(s,'2048 × 181 pixel',83,417,320,40,24,C.blue,true);
 text(s,'908 × 80 pixel',482,417,320,40,24,C.blue,true);
 text(s,'227 × 256 đặc trưng',876,417,323,40,24,C.blue,true);
 text(s,'Đọc ảnh chữ viết tay, chưa có nhãn tham chiếu khi nhận dạng.',83,477,321,103,20);
 text(s,'Chuyển xám, crop có kiểm soát, giữ tỷ lệ và đổi cường độ về [−1,1].',482,477,321,124,20);
 text(s,'CNN học nét bút. BiLSTM ghép ngữ cảnh hai chiều giữa các vùng ảnh.',876,477,321,124,20);
}
{
 const s=slide('Từ xác suất ký tự đến văn bản cuối','CTC học căn chỉnh từ nhãn chuỗi, khi chạy sẽ gộp lặp và bỏ blank','PHẦN 2 / 07 GIẢI MÃ CTC',
 'Nguồn: Graves et al. (2006), trace top-1 thật và giao thức huấn luyện project',[
  'Top1 thật đầu chuỗi cót1h1blank15à1n2h2. Dòngtrênminhhọa cácnhómlogitđãđếmframe, khôngphảichènkýtựtùyý. GreedyCTC chọnargmax212lớp mỗibước, gộplặpliềnnhautrướcrồibỏblank. Cóthểmộtkýtựxuấthiệnlạisau blank thìgiữlại. Khôngcầnbóctách/gánnhãn vịtrítừngký tự. Tập211alphabetgồmdấucách, chữ,số,dấucâu. Khi train, lossCTC tổng xácsuấtcáccănc hỉnhphùhợpnhãn. Word5epoch rồi line/para60joint, chọnmacrovalidation. HTRConvText cómục tiêungữcảnh từLLMchỉtrain nhưng mọiđiểmtestOCRthuần.'
 ],[SRC.ctc,SRC.trace,SRC.ownO]);
 pill(s,'4. Head dự đoán 212 lớp ở 227 vị trí',78,225,1124);
 text(s,'Các nhóm top-1 đầu chuỗi thật',87,284,1090,34,19,C.muted);
 const tokens=[['t','1 frame'],['h','1 frame'],['blank','15 frame'],['à','1 frame'],['n n','2 frame'],['h h','2 frame']];
 tokens.forEach(([t,b],i)=>{const x=86+i*188;rect(s,'CTC group',x,330,159,89,t==='blank'?'#E7EDF5':C.pale,8);text(s,t,x+10,340,139,38,t==='blank'?21:25,t==='blank'?C.muted:C.blue,true,'Token','center');text(s,b,x+8,384,143,27,14,C.muted,false,'Frame count','center');});
 text(s,'Gộp lặp, bỏ blank',87,452,485,39,22,C.dark,true);arrow(s,535,470,616,470);text(s,'“thành”',660,444,500,62,33,C.blue,true);
 text(s,'Đầu ra đầy đủ: '+TRACE.text,87,521,1100,58,20,C.dark);
 text(s,'Khi học: ảnh + nhãn → CTC loss → cập nhật trọng số. Khi nhận dạng: chỉ cần ảnh.',87,595,1100,30,16,C.muted);
}

{
 const s=slide('Sáu mô hình khác nhau ở đâu?','Cùng giao thức dữ liệu và CTC, khác ở các khối xử lý đặc trưng','PHẦN 2 / 08 KIẾN TRÚC VÀ CÀI ĐẶT',
 'Nguồn: result.json và checkpoint của full-corpus-20261208',[ 
  'Sáu model dùng cùng protocol word → line/paragraph, cùng alphabet và greedy CTC để so sánh công bằng trong project. Khác biệt chính nằm ở bộ xử lý chuỗi sau CNN: BiLSTM, BiGRU, ContextHTR, TCN, ConvText và Transformer. ContextHTR bổ sung residual CNN và attention sau BiLSTM. ConvText dự đoán vector context 384 chiều từ ảnh và ghép có gate.',
  'HTR–ConvText có thêm mục tiêu context được tạo từ LLM ở giai đoạn train. Mục tiêu này không biến model thành hệ thống nhìn ảnh bằng LLM: khi inference, model chỉ nhận ảnh; khi chấm test, không gọi API. CNN–Transformer cũng là tên nội bộ của project, không đồng nhất với TransformerOCR trong paper.'
 ],[SRC.ownO,'Mã kiến trúc: training/train_htr.py, baseline_models.py, context_htr.py, convtext_htr.py',SRC.uit,SRC.trace]);
 table(s,[['Mô hình','Các khối chính','Cấu hình'],['CRNN–BiLSTM','CNN + BiLSTM','2 tầng, 128 mỗi chiều'],['CRNN–BiGRU','CNN + BiGRU','2 tầng, 128 mỗi chiều'],['ContextHTR','CNN dư + BiLSTM + attention','2 khối attention, 4 head'],['CNN–TCN','CNN + TCN','4 khối, dilation 1/2/4/8'],['HTR–ConvText*','TCN + dự đoán ngữ cảnh','vector 384 chiều, có gate'],['CNN–Transformer','CNN + Transformer encoder','4 khối, 4 head, 256 chiều']],78,218,1124,333,[310,435,379],17.5);
 text(s,'* ConvText dùng mục tiêu LLM khi train, suy luận không gọi LLM.',86,579,1100,35,18,C.red,true);
}

{
 const s=slide('Paper UIT-HWDB đánh giá mô hình nào?','Bảng IV của paper, CER và WER trên test word/line, đơn vị %','PHẦN 2 / 09 KẾT QUẢ PAPER',
 'Nguồn: Nguyen et al. (2022), Table IV, trang PDF 4, mục V-D và V-E',[
  'BảngchépđúngbảngIVpaper vàđốichiếutrực quanPDFtrang4. Đây là5baselinecủatácgiả:CRNN,BiCRNN,NRTR,TransformerOCR,AED. TransformerOCRtốt nhấtCER/WERởcảword/line. Paper nêuchữnguệchngoạc vàsốítxuấthiện làlỗithườnggặp, gợiý dùngngữcảnhcâucho trườnghợpkhó. KhôngđánhtênCNNTransformercủanhómthànhTransformerOCRpaper, hai kiếntrúc/cấu hình khácnhau. OriginalpaperđặttênmetricDamerau–Levenshtein, projectdùngLevenshtein, thêmkhácbiệtgiaothức. KhôngxếphạngprojectvượtpaperchỉtừCERtrênsplitkhác.'
 ],[SRC.uit]);
 const rows=[['Baseline paper','CER từ','WER từ','CER dòng','WER dòng'],...PAPER.rows.map(r=>[r[0],...r.slice(1).map(v=>v.toFixed(2).replace('.',','))])];
 const tab=table(s,rows,78,231,1124,303,[344,195,195,195,195],19);
 for(let c=0;c<5;c++){tab.getCell(4,c).fill='#DDEEFF';tab.getCell(4,c).text.bold=true;}
 text(s,'TransformerOCR tốt nhất: CER từ 5,29%, CER dòng 11,42%',87,559,1100,42,23,C.blue,true);
 text(s,'Vẫn khó với chữ nguệch ngoạc và số ít xuất hiện trong dữ liệu học',87,606,1100,29,17,C.muted);
}

{
 const s=slide('CER và WER tính lỗi như thế nào?','S là thay thế, D là xóa, I là chèn. N là số ký tự hoặc số từ trong nhãn','PHẦN 2 / 10 THƯỚC ĐO ĐÁNH GIÁ',
 'Nguồn: evaluator project và định nghĩa CER/WER trong UIT-HWDB',[
  'CER (%) bằng (S+D+I)/N ký tự nhân 100. WER dùng cùng công thức ở cấp từ. Với nhãn bé và dự đoán bế sau chuẩn hóa Unicode NFC, có một thay thế trong hai ký tự, nên CER 50% và WER 100%. Đây là ví dụ minh họa, không phải điểm của corpus.',
  'Ví dụ bàn học có bảy ký tự tính cả dấu cách. Dự đoán bànhọc thiếu một dấu cách nên CER là 1/7, khoảng 14,29%. Ở cấp từ, cần một thay thế và một xóa trên hai từ, WER 100%. Macro CER của nhóm là trung bình đều CER word/line/paragraph. Paper và project khác split, kiến trúc và edit distance nên không xếp hạng trực tiếp.'
 ],[SRC.ownO,SRC.uit]);
 label(s,'CER (%)','(S + D + I) / N ký tự × 100',85,235,520,118);
 label(s,'WER (%)','(S + D + I) / N từ × 100',85,371,520,118);
 label(s,'Macro CER của nhóm','(CER từ + CER dòng + CER đoạn) / 3',85,510,520,120);
 table(s,[['Nhãn / dự đoán','CER','WER'],['“bé” / “bế”','50,00%','100,00%'],['“bàn học” / “bànhọc”','14,29%','100,00%']],680,260,514,218,[248,133,133],17);
 text(s,'Lỗi khoảng trắng tác động mạnh đến WER',686,515,504,95,19,C.blue,true,'Panel heading');
}

{
 const names={crnn_lstm_v1:'CRNN–BiLSTM',crnn_gru_v1:'CRNN–BiGRU',context_htr_v1:'ContextHTR',cnn_tcn_v1:'CNN–TCN',htr_convtext_v1:'HTR–ConvText*',cnn_transformer_v1:'CNN–Transformer'};
 const order=Object.keys(names),fmt=v=>(100*v).toFixed(2).replace('.',',');
 const s=slide('Kết quả project và điều rút ra','Sáu mô hình, 5 epoch ảnh từ rồi 60 epoch dòng/đoạn, test bằng OCR thuần','PHẦN 2 / 11 THỰC NGHIỆM NHÓM',
 'Nguồn: checkpoint/test của project. *ConvText có mục tiêu LLM khi train, không gọi LLM khi chấm test.',[
  'Cáccon sốtừsixcheckpoint đãđối chiếuSHAtrongsessionoutput031. MacroCERlàtrungbìnhđềuba mứcword/line/paragraph, khôngCERgộpmẫu. Bảnpaperkhôngcóbảngparagraphvàsplitkhácnênkhôngkhẳngđịnhvượtpaper. NhómdefaultBiLSTM,TCNtốt nhấtriêngline. ConvTextTCN+headngữcảnhLLMtraintarget chưađạtmứcBiLSTM, khôngtuyênbốLLMcảithiệnnhân quả. Pipelineparagraph táchdảichữtừảnh rồighéplogitsCTC, chưa học bố cục. Demođãdùng6models. Kếtchung: Hamiltonphảikiểmtralờigiải vàgiớihạn; OCRphảikiểmtratest vàlỗidấu. Thêmảnhchụpthật,nhiềuseed vàràsoátnhãn làhướngtiếp.'
 ],[SRC.ownO,SRC.uit,SRC.trace]);
 const rows=[['Mô hình nhóm','CER từ','CER dòng','CER đoạn','Macro CER'],...order.map(m=>{const r=O.models[m].result;return[names[m],...['word','line','paragraph'].map(k=>fmt(r.test_by_kind[k].cer)),fmt(r.test_macro_cer)];})];
 const tab=table(s,rows,78,221,1124,294,[344,195,195,195,195],17.5);
 for(let c=0;c<5;c++){tab.getCell(1,c).fill='#DDEEFF';tab.getCell(1,c).text.bold=true;}
 text(s,'BiLSTM tốt nhất macro CER, TCN tốt nhất ảnh dòng (CER: %)',85,545,1105,33,19,C.blue,true);
 text(s,'Khác tập test và giao thức nên chưa kết luận vượt paper. Cần thử thêm ảnh chụp mới.',85,584,1105,42,17,C.red);
}

// Presenter cues are authored independently from visible copy and retain full
// qualifications, so the short slides remain usable in a technical defense.
const cueOverrides={
 2:[
  'Cho người nghe quan sát bốn ô đỏ: một cách chọn nước đi hợp lệ ở từng bước vẫn có thể dừng sau 60 ô. Đây là ca xuất phát (2,4), tính từ 0, của Warnsdorff tham lam trong chương trình nhóm.',
  'Đường đi Hamilton thăm mỗi đỉnh đúng một lần. Với tour mở trên 8×8, cần 63 nước đi và 64 ô. Tour kín cần thêm một cạnh từ ô cuối về đầu. Không tìm được sau một nhánh không chứng minh bài toán vô nghiệm.'
 ],
 3:[
  'Bậc còn lại d(v) chỉ đếm hàng xóm chưa thăm. Sau khi đi qua 0 và 17, hai ô 2 và 32 đều có d(v)=3. Nếu chỉ dùng bậc, chúng hòa điểm. Minh họa theo mô tả Pohl: cộng số lối đi ở mức kế tiếp, nhận 14 và 17, nên chọn ô 2.',
  'Ví dụ này do nhóm tự tính trên đồ thị, không phải một bảng trong paper. Paper của Pohl xét thêm mức để phá hòa. Bản nhóm đo trong thực nghiệm dùng cách khác: thứ tự hướng cố định khi hòa, nhưng giữ các nhánh để quay lui. Không trình bày hai cách như cùng một thuật toán.'
 ],
 4:[
  'Trong paper, tác giả thử Warnsdorff từ mọi ô 8×8 với năm thứ tự hướng cố định, rồi thử cách phá hòa nhìn thêm một mức. Tác giả còn báo tạo được tour 20×20 và 40×40. Đây là các trường hợp kiểm thử, không phải dữ liệu để train.',
  'Bộ nhóm gồm 25+36+64=125 điểm đầu. Ba thuật toán và ba lần lặp tạo 1.125 lượt solve chính. Trạng thái phải lưu cả vị trí, đường đi và tập ô đã thăm. Cùng một ô nhưng tập đã thăm khác nhau là trạng thái khác nhau.'
 ],
 5:[
  'Theo thứ tự MOVES của chương trình, adj[0]=[17,10]. Hai ứng viên đều có bậc còn lại 5 nên nhóm chọn 17 theo thứ tự cố định. Ở mỗi bước tiếp theo, lọc ứng viên, sắp theo bậc, đánh dấu và đi sâu.',
  'Khi một nhánh thất bại, bỏ ô cuối khỏi path và xóa visited để thử nhánh khác. Hàm valid kiểm tra đủ 64 ô không trùng và mọi cặp liên tiếp đúng nước mã. Với tour kín, phải kiểm tra thêm cạnh nối về ô đầu. Hết 20.000 nút là trạng thái hết ngân sách riêng.'
 ],
 6:[
  'Các kết quả trên do Ira Pohl báo cáo năm 1967. Quy tắc ban đầu thất bại tổng cộng 12 lần khi thử mọi ô 8×8 dưới năm thứ tự hướng. Paper ghi trung vị ba lần thất bại theo mỗi thứ tự.',
  'Phá hòa nhìn thêm một mức tìm được tour từ mọi ô 8×8 trong các thí nghiệm được báo cáo, và tác giả tìm được tour 20×20, 40×40. Tác giả cũng thảo luận phản ví dụ trên đồ thị tổng quát, nên thành công thực nghiệm không phải chứng minh heuristic luôn đúng. Không so thời gian B5500 trong paper với Python trên máy hiện tại.'
 ],
 7:[
  'Bản nhóm thử gồm DFS cố định, Warnsdorff tham lam và Warnsdorff có quay lui. Đây là đối chiếu riêng, không phải tái hiện chính xác phép phá hòa mức hai của Pohl.',
  'Mỗi ca lấy trung vị ba lần chạy, rồi lấy trung vị trên 64 điểm đầu. Chỉ đo solve(), không tính tạo đồ thị hoặc vẽ. DFS cố định hết ngân sách ở mọi ca 8×8, vì vậy 11,982 ms là thời gian đến lúc cắt, không phải thời gian tìm lời giải. Chuyển sang OCR: thay vì biết luật chuyển ô, mô hình cần học quan hệ ảnh và ký tự.'
 ],
 8:[
  'Ví dụ lấy từ line test của CRNN–BiLSTM. Nhãn là “cậu bé năm xưa, với bao nghị lực và quyết tâm, đã chiến thắng”, nhưng model đổi “bé” thành “bế”. Dấu rất nhỏ vẫn có thể làm đổi nghĩa, nên câu trôi chảy chưa chứng minh bản chép chính xác.',
  'Paper UIT-HWDB nêu thách thức từ dấu tiếng Việt, chữ nguệch ngoạc và số ít xuất hiện. Ảnh dựng chỉ bằng nét đen và nền trắng có thể bỏ qua biến thiên thực tế. Đường dẫn lịch sử của ảnh có train_data, nhưng mẫu được giữ trong test theo cách chia nhóm nguồn hiện hành.'
 ],
 9:[
  'Đóng góp chính của paper là Transferring method để tạo dataset offline và benchmark. VNOnDB cung cấp tọa độ các nét viết của người thật và ground-truth tiếng Việt. Nối tọa độ để dựng chữ, giữ hình dạng nét và phong cách viết.',
  'IAM cung cấp thống kê cường độ nét và nền. Tác giả chuẩn hóa về [0,1], xấp xỉ các phân phối Beta, lấy mẫu rồi đưa về thang 0–255. Nhãn nguồn đi qua nhánh kiểm tra và sửa nhãn. Nhóm sử dụng dataset đã phát hành, không nhận là đã tự tạo lại toàn bộ corpus.'
 ],
 10:[
  'Paper công bố 110.745 ảnh từ và 7.273 ảnh dòng. Kho phát hành chính thức có thêm 1.144 ảnh đoạn. Snapshot project sử dụng tổng cộng 119.162 ảnh. Bảng train/validation/test là giao thức của nhóm, không phải bảng chia tập gốc trong paper.',
  'Giữ các crop cùng nhóm nguồn trong cùng partition để hạn chế rò rỉ nội dung. Nhóm nguồn chưa phải xác nhận độc lập người viết. Chọn checkpoint bằng validation, sau đó chấm test. Kiểm tra số lượng và hash không có nghĩa toàn bộ nhãn đã được soát bằng mắt.'
 ],
 11:[
  'Các tensor trên lấy từ checkpoint CRNN–BiLSTM của project, không phải từ TransformerOCR trong paper. Ảnh gốc 2048×181 được chuyển xám, crop an toàn rồi resize giữ tỷ lệ về 908×80, chiều rộng làm tròn thành bội số 4. Chuẩn hóa bằng 1−pixel/127,5 tạo tensor [1,1,80,908].',
  'CNN giảm chiều ngang bốn lần, cho [1,227,256]. Heatmap là các giá trị thật của tensor CNN, không phải bản đồ định vị ký tự. BiLSTM đọc chuỗi đặc trưng hai chiều, giữ 227 vị trí. Linear head sinh [1,227,212], gồm 211 ký hiệu và CTC blank.'
 ],
 12:[
  'Các nhóm argmax đầu chuỗi thật là t một frame, h một frame, blank 15 frame, à một frame, n hai frame và h hai frame. Greedy CTC gộp nhãn lặp kề nhau trước, sau đó bỏ blank, tạo “thành”. Hai lần cùng ký tự có blank ở giữa vẫn có thể tạo hai ký tự.',
  'Khi train, CTC cộng xác suất các căn chỉnh hợp nhãn chuỗi, không cần vị trí từng ký tự. Project train 5 epoch ảnh từ rồi 60 epoch joint dòng/đoạn, chọn macro CER validation. HTR–ConvText có mục tiêu ngữ cảnh do LLM tạo chỉ từ tập train, nhưng mọi điểm test trong bài đo OCR thuần.'
 ],
 13:[
  'Bảng này chép Table IV của paper, đã đối chiếu PDF trang 4. Năm baseline của tác giả là CRNN, BiCRNN, NRTR, TransformerOCR và AED. TransformerOCR có CER/WER thấp nhất ở cả từ và dòng trong bảng.',
  'Paper phân tích lỗi số ít xuất hiện và chữ nguệch ngoạc, gợi ý khai thác ý nghĩa câu cho trường hợp khó. CNN–Transformer của nhóm không phải TransformerOCR trong paper. Paper mô tả metric dựa trên Damerau–Levenshtein, còn project dùng Levenshtein. Cùng tên CER chưa đủ để coi hai kết quả là so sánh đồng điều kiện.'
 ],
 14:[
  'Số liệu thuộc sáu checkpoint đã hoàn tất full corpus, được chọn bằng validation rồi chấm test. Macro CER là trung bình đều của CER từ, dòng và đoạn, không phải CER gộp tất cả mẫu. BiLSTM tốt nhất tổng thể, TCN thấp nhất riêng ảnh dòng.',
  'ConvText dùng mục tiêu phụ ngữ cảnh khi train, nhưng không gọi API khi suy luận hoặc tính điểm. Nó chưa vượt BiLSTM ở macro CER, nên chưa chứng minh lợi ích nhân quả của ngữ cảnh. Pipeline ảnh đoạn tách dải chữ theo ảnh, chưa phải mô hình học bố cục trang.',
  'Không khẳng định nhóm vượt paper vì tập test và giao thức khác nhau. Một seed, ảnh tổng hợp và lỗi dấu vẫn giới hạn kết luận. Kết chung: tìm kiếm cần kiểm tra lời giải và ngân sách, học máy cần kiểm tra tập test và lỗi thực tế. Hướng tiếp theo là ảnh chụp mới, nhiều seed và rà nhãn bằng ảnh.'
 ]
};
const refOverrides={2:[SRC.hamilton,SRC.pohl,SRC.ownH],3:[SRC.pohl,SRC.ownH],4:[SRC.pohl,SRC.ownH],5:[SRC.ownH],6:[SRC.pohl],7:[SRC.ownH,SRC.pohl],8:[SRC.uit,SRC.ownO],9:[SRC.uit,SRC.release],10:[SRC.uit,SRC.release,SRC.ownO],11:[SRC.trace,SRC.ownO],12:[SRC.ctc,SRC.trace,SRC.ownO],13:[SRC.uit],14:[SRC.ownO,SRC.uit,SRC.trace]};
const indexMap={2:2,3:4,4:5,5:6,6:8,7:9,8:10,9:12,10:13,11:15,12:16,13:18,14:20};
for(const [i,cues] of Object.entries(cueOverrides)){const target=indexMap[i]??Number(i);note(p.slides.items[target-1],cues,refOverrides[i]);}
if(p.slides.items.length!==20)throw Error('Expected 20-slide rebuilt presentation');
await fs.writeFile('outline.json',JSON.stringify(outline,null,2));
await fs.writeFile(ROOT+'/sources/citations.json',JSON.stringify(SRC,null,2));
await fs.mkdir('renders',{recursive:true});
for(const[i,s]of p.slides.items.entries()){
 const r=await p.export({slide:s,format:'png',scale:1.25});await fs.writeFile('renders/slide-'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await r.arrayBuffer()));
}
const candidate=path.resolve('candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const owners=[4,5,8,9,13,14,17,18,19,20];
const r=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,
 finalPath:ROOT+'/final/Hamilton_va_OCR_Chi_tiet_20_slide_v3.pptx',pythonExecutable:PY,
 integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--expected-slide-count','20','--validate-bullet-geometry','--cover-role','preserve',...owners.flatMap(n=>['--require-native-table-slide',String(n)])],
 sourcePresentationPath:SOURCE,maxTotalSlideCount:20,fontPolicy:{basis:'design',families:[F]},
 requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],verifyArtifactToolImport:true,receiptPath:ROOT+'/build/validation-20-v3.json'});
console.log('Finalized',r.finalPath);





