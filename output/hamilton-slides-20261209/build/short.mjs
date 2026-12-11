import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const ROOT=path.resolve('..');
const SKILL='C:/Users/LuongBaoLong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const PY='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
process.env.RUNTIME_NODE_MODULES='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
const {fillLayoutSlot}=await import(pathToFileURL(SKILL+'/container_tools/native_layout_slots.mjs'));
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const DATA=JSON.parse(await fs.readFile(ROOT+'/experiment/results.json','utf8'));
const FONT='Arial',C={blue:'#1764DC',ink:'#142644',muted:'#526782',pale:'#EAF3FF',line:'#C9DDF5',cyan:'#46A8F0',navy:'#1047A1',red:'#D74C55',green:'#16806F'};
const SOURCE='C:/Users/LuongBaoLong/Desktop/Slide_Hamilton_Ma_di_tuan_20261209/Phan_1_Do_thi_Hamilton_Ma_di_tuan.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
const layout=p.slides.items[1].layout;
const slots=layout.placeholders.getAll();
const titleSlot=slots.find(s=>s.placeholderIndex===0),subtitleSlot=slots.find(s=>s.placeholderIndex===1),kickerSlot=slots.find(s=>s.placeholderIndex===2);
p.slides.keep([0]);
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

// 1. Retain the original cover and its image, layout and type.
note(p.slides.items[0],[
 'Mở đầu ngắn bằng câu hỏi: làm sao cho quân mã đi qua mọi ô mà không lặp? Phần này giới thiệu mô hình và so sánh thuật toán, trước khi chuyển sang học máy.'
],[SRC.canva,SRC.drive]);

// 2. Theory and graph model.
{
 const s=slide('Hamilton và mô hình mã đi tuần','Mỗi ô là một đỉnh, mỗi nước mã hợp lệ là một cạnh','CƠ SỞ LÝ THUYẾT','Nguồn: Georgia Tech, Lecture 8 và Pohl (1967)',[
  'Đường đi Hamilton thăm mỗi đỉnh đúng một lần. Chu trình Hamilton có thêm cạnh nối đỉnh cuối về đỉnh đầu. Hình bên trái là các nước đi hợp lệ từ tâm bàn 5×5.'
 ],[SRC.hamilton,SRC.pohl]);
 const x=95,y=229,size=340,cell=size/5,targets=[1,3,5,9,15,19,21,23];
 board(s,5,x,y,size,{highlight:targets});
 for(const v of targets)line(s,x+2.5*cell,y+2.5*cell,x+(v%5+.5)*cell,y+(Math.floor(v/5)+.5)*cell,C.blue,1.4);
 dot(s,x+2.5*cell,y+2.5*cell,cell*.28,C.navy);
 const marker=txt(s,'M',x+2*cell,y+2*cell+cell*.22,cell,cell*.6,20,'#FFFFFF',true);marker.text.alignment='center';
 panel(s,'Đường đi Hamilton','Đi qua mọi đỉnh đúng một lần. Bài toán mã đi tuần yêu cầu thăm mọi ô theo nước mã.',526,224,660,133);
 panel(s,'Tour mở và tour kín','Tour mở cần một đường đi Hamilton. Tour kín có thêm nước đi từ ô cuối về ô đầu.',526,376,660,133);
 txt(s,'Bàn 8×8: 64 đỉnh, 168 cạnh',526,552,660,48,24,C.blue,true);
}
// 3. Dataset and task definition.
{
 const s=slide('Dữ liệu và bài toán ứng dụng','Tự sinh các bàn cờ và thử mọi ô xuất phát, không cần dữ liệu huấn luyện','DỮ LIỆU VÀ BÀI TOÁN','Nguồn: knight_tour.py và kết quả thực nghiệm ngày 09/12/2026',[
  'Tổng cộng 125 vị trí xuất phát. Trạng thái gồm ô hiện tại và tập ô đã thăm. Một vị trí nhưng khác tập visited là một trạng thái khác. Bộ so sánh chính chỉ yêu cầu tour mở.'
 ],[SRC.drive,SRC.exp]);
 table(s,[['Bàn cờ','Số ô','Ca xuất phát'],['5×5','25','25'],['6×6','36','36'],['8×8','64','64']],78,242,560,260,[195,160,205],19);
 txt(s,'125 ca xuất phát',92,545,530,48,28,C.blue,true);
 panel(s,'Đầu vào và trạng thái','Kích thước bàn, ô bắt đầu, path và tập visited.',704,233,488,129);
 panel(s,'Mục tiêu và ràng buộc','Phủ mọi ô đúng một lần. Mỗi bước phải đúng nước mã và nằm trong bàn.',704,393,488,156);
 txt(s,'Ba thuật toán, mỗi ca lặp 3 lần',705,568,483,44,19,C.muted);
}
// 4. Three algorithms with one compact explanation.
{
 const s=slide('So sánh ba chiến lược tìm kiếm','Warnsdorff ưu tiên ô có ít nước đi tiếp tới các ô chưa thăm','THUẬT TOÁN','Nguồn: bài giảng DFS, Pohl (1967) và cài đặt của nhóm',[
  'Warnsdorff chỉ sắp thứ tự thử nhánh. Bản tham lam có thể mắc kẹt. Khi kết hợp quay lui, chương trình thử nhánh khác nếu nhánh đang đi thất bại. Tính đầy đủ của quay lui đòi hỏi không cắt ngân sách.'
 ],[SRC.dfs,SRC.heur,SRC.pohl,SRC.exp]);
 table(s,[['Thuật toán','Chọn ô tiếp theo','Khi mắc kẹt'],['DFS cố định','Theo thứ tự 8 hướng','Quay lui'],['Warnsdorff','Bậc còn lại nhỏ nhất','Dừng'],['Warnsdorff + quay lui','Xếp nhánh theo bậc còn lại','Thử nhánh khác']],76,235,1128,273,[330,470,328],20);
 txt(s,'Ý tưởng: xử lý ô ít lối thoát trước để tránh bỏ lại ngõ cụt',83,546,1105,45,22,C.blue,true);
 txt(s,'Heuristic giúp định hướng, nhưng không bảo đảm bản tham lam luôn tìm được',83,591,1105,35,18,C.muted);
}
// 5. Installation and a real route, combined.
{
 const s=slide('Cài đặt và kiểm tra lời giải','Python thuần với danh sách kề, mảng visited và ngăn xếp đệ quy','CÀI ĐẶT','Nguồn: chương trình và hành trình 8×8 tự chạy',[
  'Chỉ cần Python 3.11 trở lên, không có thư viện ngoài. Chạy python knight_tour.py --output results. Sau khi tìm thấy, valid() kiểm tra đủ ô, không trùng và mọi cặp liên tiếp đúng nước mã. Bảng bên phải là hành trình thật, các số là thứ tự thăm ô.'
 ],[SRC.exp]);
 shape(s,'Code backdrop',77,226,633,294,C.pale,'roundRect');
 const code=['SEARCH(u):','  nếu đủ số ô: trả về thành công','  xếp ô kề chưa thăm theo Warnsdorff','  thử v, đánh dấu và gọi SEARCH(v)','  nếu thất bại: bỏ dấu và thử ô khác'];
 code.forEach((t,i)=>txt(s,t,98,246+i*48,591,43,18,i===0?C.blue:C.ink,i===0));
 panel(s,'Kiểm tra độc lập','Đủ 64 ô khác nhau và 63 nước mã hợp lệ.',82,548,620,75);
 const rec=DATA.records.find(r=>r.board===8&&r.algorithm==='ordered'&&r.start===0);
 board(s,8,792,224,389,{path:rec.path,numbers:true});
}
// 6. Results, exact counts and timing in one native table.
{
 const s=slide('Kết quả thực nghiệm trên bàn 8×8','Thử đủ 64 ô xuất phát, tour mở, giới hạn DFS 20.000 nút mỗi ca','KẾT QUẢ','Nguồn: thực nghiệm ngày 09/12/2026, Python '+DATA.metadata.python+', CPU cục bộ',[
  'Thời gian là trung vị trên 64 ca. Mỗi ca lấy trung vị ba lần chạy, chỉ đo solve(), không tính sinh đồ thị hay vẽ hình. DFS bị cắt nên không được suy diễn số đo này thành thời gian tìm lời giải. Một ca Warnsdorff dừng sau 60 ô, tại start (2,4) theo chỉ số từ 0.'
 ],[SRC.exp]);
 table(s,[['Thuật toán','Tìm thấy','Nút trung vị','Thời gian (ms)'],...['dfs','greedy','ordered'].map(a=>{const g=summary(8,a);return[aNames[a],g.found+'/64',g.median_nodes===20000?'20.000':String(g.median_nodes),comma(g.median_ms,3)];})],77,238,1127,252,[360,215,250,302],20);
 txt(s,'Warnsdorff có quay lui tìm được lời giải ở cả 64 ô xuất phát',82,535,1100,56,23,C.blue,true);
 txt(s,'DFS hết ngân sách là chưa tìm thấy trong giới hạn, không phải vô nghiệm',82,596,1100,33,18,C.red);
}
// 7. Evaluation and transition to the next part.
{
 const s=slide('Đánh giá và chuyển sang phần học máy','Tìm kiếm giải bài toán bằng luật và không gian trạng thái được mô tả rõ','ĐÁNH GIÁ','Nguồn: tổng hợp thực nghiệm và tài liệu học phần',[
  'Chốt hai ý: heuristic cải thiện thứ tự thử nhánh, quay lui giúp phục hồi quyết định. Kết quả 64/64 chỉ thuộc cấu hình bàn 8×8 đã thử. Chuyển sang phần học máy, nơi trọng tâm là học từ dữ liệu thay vì duyệt theo các luật chuyển trạng thái cố định.'
 ],[SRC.drive,SRC.exp,SRC.hamilton,SRC.pohl,SRC.sch]);
 panel(s,'Ưu điểm','Mô hình đồ thị rõ, dễ kiểm tra. Warnsdorff giảm mạnh số nút tìm kiếm trong bộ thử này.',84,235,514,160);
 panel(s,'Giới hạn','Chỉ thử bàn vuông không ô cấm. Kết quả phụ thuộc cách phá hòa và giới hạn tìm kiếm.',683,235,512,160);
 txt(s,'Kết luận',85,438,1100,42,24,C.blue,true,'Panel heading');
 txt(s,'Kết hợp heuristic và quay lui hiệu quả hơn DFS cố định trong thực nghiệm này.',85,491,1100,73,24);
 txt(s,'Tiếp theo: Phần 2, học máy',85,579,1100,47,26,C.blue,true,'Panel heading');
}

if(p.slides.items.length!==7)throw Error('Short presentation must have seven slides including the cover');
await fs.mkdir('short-renders',{recursive:true});
for(const[i,s]of p.slides.items.entries()){
 const r=await p.export({slide:s,format:'png',scale:1.25});
 await fs.writeFile('short-renders/slide-'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await r.arrayBuffer()));
}
await fs.writeFile('short-outline.json',JSON.stringify(headingLog,null,2));
const candidate=path.resolve('short-candidate.pptx');
await(await PresentationFile.exportPptx(p)).save(candidate);
const tableOwners=[3,4,6];
const r=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,
 finalPath:ROOT+'/final/Phan_1_Do_thi_Hamilton_Ma_di_tuan_7_slide.pptx',
 pythonExecutable:PY,
 integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--expected-slide-count','7','--validate-bullet-geometry',
             '--cover-role','preserve',...tableOwners.flatMap(n=>['--require-native-table-slide',String(n)])],
 sourcePresentationPath:SOURCE,maxTotalSlideCount:7,
 fontPolicy:{basis:'design',families:[FONT]},
 requiredNativeTableOwnerSlides:tableOwners,requiredNativeChartOwnerSlides:[],
 verifyArtifactToolImport:true,receiptPath:ROOT+'/build/short-validation.json'});
console.log('Validated',r.finalPath,'slides',p.slides.items.length);

