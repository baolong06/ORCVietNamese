import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';

const ROOT=path.resolve('..');
const SOURCE='C:/Users/LuongBaoLong/Desktop/Slide_Hamilton_va_OCR_20261209/Thuyet_trinh_Hamilton_va_OCR_14_slide.pptx';
const SKILL='C:/Users/LuongBaoLong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const PY='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
process.env.RUNTIME_NODE_MODULES='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const p=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
if(p.slides.items.length!==14)throw Error('Unexpected source deck');
const FONT='Arial',C={blue:'#1764DC',ink:'#142644',muted:'#526782',pale:'#EAF3FF',line:'#C9DDF5',red:'#D74C55'};
const none={style:'solid',fill:'none',width:0};
const baseLayout=p.slides.items[1].layout;
const log=[];

function textShape(scope,text,name,x,y,w,h,size=20,color=C.ink,bold=false){
 const s=scope.shapes.add({name,geometry:'textbox',position:{left:x,top:y,width:w,height:h},fill:'none',line:none});
 s.text=text;s.text.style={fontFamily:FONT,fontSize:size+'pt',color,bold,insets:0,verticalAlignment:'top',wrap:'word'};return s;
}
function exact(slide,text){
 const matches=slide.shapes.items.filter(s=>String(s.text)===text);
 if(matches.length!==1)throw Error('Expected one shape for '+text+', got '+matches.length);
 return matches[0];
}
function role(slide,name){
 const matches=slide.shapes.items.filter(s=>s.name===name);
 if(matches.length!==1)throw Error('Expected one '+name);
 return matches[0];
}
function style(s,position,size,color,bold=false){s.position=position;s.text.style={fontFamily:FONT,fontSize:size+'pt',color,bold,insets:0,verticalAlignment:'top',wrap:'word'};}
function replace(slide,old,next){const s=exact(slide,old);s.text=next;return s;}
function note(s,cues,sources){s.speakerNotes.text=makeSpeakerNotesParagraphs({cues,sources});}

// One repeated footer identity on all original masters. Only the common body
// master is used by slides 2–14 after the layout change below.
for(const m of p.masters.items){
 for(const s of m.shapes.items){
  const t=String(s.text);
  if(['ĐỒ THỊ HAMILTON VÀ MÃ ĐI TUẦN','OCR CHỮ VIẾT TAY TIẾNG VIỆT'].includes(t)){
   s.text='BÀI TẬP LỚN TRÍ TUỆ NHÂN TẠO';
   style(s,{left:64,top:684,width:960,height:18},9.5,C.muted);
  }
 }
}

// Shared cover, using the original full-canvas illustration in place.
{
 const s=p.slides.items[0];
 const kicker=role(s,'Section');kicker.text='BÁO CÁO BÀI TẬP LỚN';
 style(kicker,{left:64,top:102,width:730,height:36},14,C.blue,true);
 const title=role(s,'Title');title.text='TRÍ TUỆ\nNHÂN TẠO';
 style(title,{left:64,top:162,width:760,height:164},48,C.blue,true);
 const sub=exact(s,'Học phần Trí tuệ nhân tạo');sub.name='Subtitle';sub.text='Tìm kiếm trên đồ thị và học máy';
 style(sub,{left:66,top:342,width:735,height:44},21,C.ink);
 textShape(s,'01', 'Topic number',67,410,63,42,24,C.blue,true);
 textShape(s,'Đồ thị Hamilton và bài toán mã đi tuần','Panel heading',146,413,670,58,20,C.ink,true);
 textShape(s,'02','Topic number',67,487,63,42,24,C.blue,true);
 textShape(s,'Học máy OCR chữ viết tay tiếng Việt','Panel heading',146,490,670,58,20,C.ink,true);
 const authors=exact(s,'Lương Bảo Long và Lương Trung Chiến\nLớp 12424TN');
 style(authors,{left:66,top:578,width:700,height:63},16,C.ink);
 const date=exact(s,'Tháng 12 năm 2026');style(date,{left:66,top:659,width:560,height:28},12,C.muted);date.text.italic=true;
 note(s,[
  'Bài trình bày gồm hai ứng dụng của Trí tuệ nhân tạo: tìm kiếm theo ràng buộc trên đồ thị và học nhận dạng từ dữ liệu ảnh. Phần 1 trình bày Hamilton/mã đi tuần, phần 2 trình bày dự án OCR tiếng Việt. Hai phần dùng thước đo riêng phù hợp với mục tiêu, không so trực tiếp tỷ lệ lời giải với CER.'
 ],[
  'Tài liệu học phần Trí tuệ nhân tạo, Nguyễn Hoàng Điệp. https://drive.google.com/drive/folders/1Cfqgkbrz6RqXZ0XgOhjSHwi2Ggm_CRB8',
  'Tham chiếu thiết kế: Serulian, Xanh Trắng Hiện Đại Báo Cáo Công Việc, Canva EAHC_5ZsAIA. Ảnh quân mã là minh họa tạo bằng AI, không phải sơ đồ chứng minh toán học'
 ]);
}

const sections=[
 'PHẦN 1 / CƠ SỞ LÝ THUYẾT',
 'PHẦN 1 / DỮ LIỆU VÀ BÀI TOÁN',
 'PHẦN 1 / THUẬT TOÁN',
 'PHẦN 1 / CÀI ĐẶT',
 'PHẦN 1 / KẾT QUẢ',
 'CHUYỂN TIẾP / TỪ TÌM KIẾM ĐẾN HỌC MÁY',
 'PHẦN 2 / BÀI TOÁN ỨNG DỤNG',
 'PHẦN 2 / NGUỒN GỐC DỮ LIỆU',
 'PHẦN 2 / BỘ DỮ LIỆU',
 'PHẦN 2 / LÝ THUYẾT VÀ THUẬT TOÁN',
 'PHẦN 2 / HUẤN LUYỆN VÀ TRIỂN KHAI',
 'PHẦN 2 / KẾT QUẢ',
 'TỔNG KẾT / ĐÁNH GIÁ HAI ĐỀ TÀI'
];
for(let i=1;i<14;i++){
 const s=p.slides.items[i];s.setLayout(baseLayout);
 const title=role(s,'Title'),subtitle=role(s,'Subtitle'),section=role(s,'Section');
 section.text=sections[i-1];
 style(section,{left:64,top:42,width:1115,height:27},11,C.blue,true);
 style(title,{left:64,top:78,width:1150,height:60},32,C.ink,true);
 style(subtitle,{left:64,top:146,width:1140,height:56},17,C.muted);
 for(const el of s.shapes.items){
  if(el.name==='Source footnote')style(el,{left:64,top:639,width:1136,height:22},9.5,C.muted);
 }
}

// Unify compact Vietnamese terminology where it does not change evidence.
replace(p.slides.items[2],'Kích thước bàn, ô bắt đầu, path và tập visited.','Kích thước bàn, ô bắt đầu, đường đi và tập ô đã thăm.');
replace(p.slides.items[2],'Tự sinh các bàn cờ và thử mọi ô xuất phát, không cần dữ liệu huấn luyện','Tự sinh bàn cờ và thử mọi ô xuất phát, giữ cùng điều kiện cho ba thuật toán');
replace(p.slides.items[4],'Python thuần với danh sách kề, mảng visited và ngăn xếp đệ quy','Python thuần với danh sách kề, tập ô đã thăm và ngăn xếp đệ quy');

// Short conclusion to Part 1, followed by a substantive bridge into OCR.
{
 const s=p.slides.items[6];
 role(s,'Title').text='Từ tìm kiếm đến học từ dữ liệu';
 role(s,'Subtitle').text='Hai cách tiếp cận cho hai loại đầu vào và mục tiêu khác nhau';
 replace(s,'Ưu điểm','Mã đi tuần');
 replace(s,'Mô hình đồ thị rõ, dễ kiểm tra. Warnsdorff giảm mạnh số nút tìm kiếm trong bộ thử này.','Biết luật nước đi và trạng thái. Thuật toán tìm hành trình thỏa ràng buộc.');
 replace(s,'Giới hạn','OCR chữ viết tay');
 replace(s,'Chỉ thử bàn vuông không ô cấm. Kết quả phụ thuộc cách phá hòa và giới hạn tìm kiếm.','Ảnh và nhãn là ví dụ học. Mô hình cần nhận dạng đúng nét bút và dấu tiếng Việt.');
 replace(s,'Kết luận','Kết quả Phần 1');
 replace(s,'Kết hợp heuristic và quay lui hiệu quả hơn DFS cố định trong thực nghiệm này.','Warnsdorff có quay lui tìm được 64/64 ca 8×8 trong bộ thử đã công bố.');
 const next=replace(s,'Tiếp theo: Phần 2, học máy','Phần 2: học máy OCR chữ viết tay tiếng Việt');
 style(next,{left:85,top:579,width:1100,height:47},23,C.blue,true);
 const source=role(s,'Source footnote');source.text='Nguồn: thực nghiệm mã đi tuần và dự án OCR của nhóm';
 note(s,[
  'Phần 1 dùng luật chuyển trạng thái và kiểm tra lời giải. Phần 2 học ánh xạ ảnh sang văn bản từ các cặp ảnh–nhãn. Cả hai đều cần kiểm chứng, nhưng tiêu chí khác nhau: lời giải hợp lệ cho mã đi tuần, sai số ký tự trên test cho OCR. Thứ tự phá hòa và ngân sách vẫn giới hạn kết luận 64/64 của bộ tìm kiếm.'
 ],[
  'Thực nghiệm knight_tour.py, 125 điểm xuất phát trên 5×5, 6×6 và 8×8, 3 lần lặp, ngân sách DFS 20.000 nút mỗi ca',
  'Project OCR: models/full-corpus-20261208/protocol.json và các test_results.json'
 ]);
}

// OCR opening now uses the same typography, title hierarchy and folio as peers.
{
 const s=p.slides.items[7];
 role(s,'Title').text='OCR nhận dạng chữ viết tay tiếng Việt';
 role(s,'Subtitle').text='Đầu vào là ảnh chữ viết tay, đầu ra là văn bản Unicode';
 const img=s.images.items[0];
 if(!img)throw Error('OCR input example missing');
 img.position={left:75,top:264,width:1125,height:1125*181/2048};
 const inputLabel=textShape(s,'Ảnh đầu vào','Panel heading',78,217,1110,34,20,C.blue,true);
 const pred=exact(s,'thành phòng tuyến bảo vệ, kiểm soát và làm chủ vùng biển.');
 textShape(s,'Văn bản nhận dạng','Panel heading',78,429,1110,36,22,C.blue,true);
 style(pred,{left:78,top:482,width:1125,height:65},23,C.ink);
 const purpose=exact(s,'Ứng dụng: số hóa ghi chép và hỗ trợ nhập liệu');
 style(purpose,{left:78,top:576,width:1125,height:44},20,C.muted);
 textShape(s,'Nguồn: một ảnh line test và đầu ra OCR thuần của CRNN–BiLSTM','Source footnote',64,639,1136,22,9.5,C.muted);
}

replace(p.slides.items[8],'Kết hợp nét viết của người thật, màu nét/nền và ground-truth tiếng Việt','Kết hợp nét viết của người thật, cường độ nét/nền và nhãn tiếng Việt');
replace(p.slides.items[8],'Ground-truth text','Nhãn văn bản gốc');
replace(p.slides.items[8],'Màu / cường độ, Beta(α, β)','Phân phối Beta(α, β)');
replace(p.slides.items[9],'Dữ liệu sử dụng trong project','Bộ dữ liệu và cách chia tập');
replace(p.slides.items[9],'Chia theo nhóm nguồn, giữ test tách khỏi quá trình học','Chia theo nhóm nguồn, giữ tập kiểm thử tách khỏi quá trình học');
replace(p.slides.items[10],'ContextHTR: residual và attention\nHTR–ConvText: mục tiêu ngữ cảnh khi train','ContextHTR: residual và attention\nHTR–ConvText: mục tiêu ngữ cảnh khi học');
replace(p.slides.items[11],'60 epoch joint','60 epoch dòng/đoạn');
replace(p.slides.items[11],'Sáu mô hình khởi tạo từ đầu, chạy trên Kaggle T4','Sáu mô hình khởi tạo từ đầu, huấn luyện trên Kaggle T4');
replace(p.slides.items[11],'Điểm test phản ánh OCR thuần, không dùng LLM sửa đầu ra','Điểm kiểm thử phản ánh OCR thuần, không dùng LLM sửa đầu ra');
replace(p.slides.items[12],'Kết quả test của sáu mô hình','Kết quả kiểm thử của sáu mô hình');
replace(p.slides.items[12],'BiLSTM tốt nhất tổng thể: 12,82%. TCN tốt nhất ảnh dòng: 6,94%.','BiLSTM tốt nhất tổng thể: 12,82%. TCN tốt nhất ảnh dòng: 6,94%');

// One closing slide that retains the actual OCR error and evaluates both topics.
{
 const s=p.slides.items[13];
 role(s,'Title').text='Đánh giá chung và kết luận';
 role(s,'Subtitle').text='Kết quả cần đi cùng điều kiện thử nghiệm và kiểm tra lỗi thực tế';
 const img=s.images.items[0];img.position={left:77,top:217,width:1120,height:1120*166/2048};
 const gt=replace(s,'Ground truth: “cậu bé…”','Nhãn đúng: “cậu bé…”');style(gt,{left:84,top:321,width:535,height:42},21,C.ink,true);
 const pred=exact(s,'Dự đoán: “cậu bế…”');style(pred,{left:681,top:321,width:520,height:42},21,C.red,true);
 const heads=s.shapes.items.filter(q=>q.name==='Panel heading');
 const h1=exact(s,'Giới hạn');h1.text='Mã đi tuần';style(h1,{left:84,top:400,width:515,height:36},22,C.blue,true);
 const h2=exact(s,'Hướng cải thiện');h2.text='OCR chữ viết tay';style(h2,{left:681,top:400,width:515,height:36},22,C.blue,true);
 const b1=replace(s,'Một seed, ảnh tổng hợp và lỗi dấu còn tồn tại. Chưa thể suy rộng sang mọi ảnh chụp thực tế.','Heuristic kết hợp quay lui đạt 64/64 ca 8×8. Kết quả phụ thuộc bộ thử và ngân sách tìm kiếm.');
 style(b1,{left:84,top:449,width:515,height:111},20,C.ink);
 const b2=replace(s,'Rà nhãn bằng ảnh, kiểm thử ảnh chụp mới và tăng cường dữ liệu phù hợp với nét chữ, nền giấy.','BiLSTM có macro CER 12,82%. Lỗi dấu còn tồn tại, cần kiểm thử thêm trên ảnh chụp mới.');
 style(b2,{left:681,top:449,width:515,height:111},20,C.ink);
 textShape(s,'Hướng phát triển: tối ưu tìm kiếm và tăng khả năng tổng quát của OCR','Panel heading',84,585,1110,42,19,C.blue,true);
 const src=role(s,'Source footnote');src.text='Nguồn: thực nghiệm mã đi tuần, bộ test OCR và tài liệu tham khảo trong Notes';
 note(s,[
  'Kết luận Hamilton: thứ tự nhánh có tác động lớn, Warnsdorff tham lam không bảo đảm thành công, quay lui hỗ trợ phục hồi. Kết luận OCR: cần học từ ảnh–nhãn và đo lỗi ký tự trên test. Hai kết quả dùng thước đo khác nhau, không so trực tiếp 64/64 với CER. Ví dụ OCR còn nhầm “bé” thành “bế”.',
  'Giới hạn OCR: một seed, ảnh tổng hợp dựa trên nét thật và thống kê IAM, chia theo nhóm nguồn chứ chưa xác minh độc lập người viết. Chưa chứng minh hoạt động tốt trên mọi tài liệu thực tế. ConvText có mục tiêu ngữ cảnh khi train nhưng điểm test không dùng LLM hậu xử lý, chưa có cải thiện vượt BiLSTM.',
  'Hướng tiếp theo: bổ sung kiểm tra tính liên thông và bàn có ô cấm cho tìm kiếm, rà nhãn và đánh giá ảnh chụp thực tế/nhiều seed cho OCR. Kết thúc, mời thầy cô đặt câu hỏi.'
 ],[
  'Thực nghiệm mã đi tuần: knight_tour.py và results.json, ngày 09/12/2026',
  'Nguyen, Vo, Nguyen (2022), UIT-HWDB, mục IV-A. https://arxiv.org/abs/2211.05407',
  'Project OCR: checkpoint và test_results.json của sáu mô hình tại models/full-corpus-20261208',
  'Ira Pohl (1967), A method for finding Hamilton paths and Knight’s tours. https://doi.org/10.1145/363427.363463'
 ]);
}

for(let i=0;i<p.slides.items.length;i++){
 const s=p.slides.items[i];
 for(const name of ['Title','Subtitle','Section']){
  const q=role(s,name);if(String(q.text).endsWith('.'))throw Error('Trailing heading period');
 }
 log.push({slide:i+1,title:String(role(s,'Title').text),section:String(role(s,'Section').text),layout:s.layout.name});
}
await fs.mkdir('renders',{recursive:true});
for(const[i,s]of p.slides.items.entries()){
 const r=await p.export({slide:s,format:'png',scale:1.25});
 await fs.writeFile('renders/slide-'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await r.arrayBuffer()));
}
await fs.writeFile('outline.json',JSON.stringify(log,null,2));
const candidate=path.resolve('candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
const owners=[3,4,6,10,13];
const r=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,
 finalPath:ROOT+'/final/Bao_cao_Tri_tue_nhan_tao_Hamilton_va_OCR_dong_bo.pptx',pythonExecutable:PY,
 integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',
 layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',
 layoutArgs:['--expected-slide-size-emu','12192000,6858000','--expected-slide-count','14','--validate-bullet-geometry',
             '--cover-role','preserve',...owners.flatMap(n=>['--require-native-table-slide',String(n)])],
 sourcePresentationPath:SOURCE,maxTotalSlideCount:14,
 fontPolicy:{basis:'design',families:[FONT]},requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],
 verifyArtifactToolImport:true,receiptPath:ROOT+'/build/validation-final.json'});
console.log('Validated unified deck:',r.finalPath);
