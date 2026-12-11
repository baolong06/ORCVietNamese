import fs from 'node:fs/promises';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const ROOT=path.resolve('..');
const SKILL='C:/Users/LuongBaoLong/.codex/plugins/cache/openai-primary-runtime/presentations/26.1130.11929/skills/presentations';
const PY='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/python/python.exe';
process.env.RUNTIME_NODE_MODULES='C:/Users/LuongBaoLong/.cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules';
process.env.RUNTIME_NODE=process.execPath;
const {defineLayoutSlot,fillLayoutSlot,addSlideNumber}=await import(pathToFileURL(SKILL+'/container_tools/native_layout_slots.mjs'));
const {makeSpeakerNotesParagraphs,finalizePresentation}=await import(pathToFileURL(SKILL+'/container_tools/artifact_tool_utils.mjs'));
const EVIDENCE=JSON.parse(await fs.readFile(ROOT+'/evidence.json','utf8'));
const FONT='Arial',C={blue:'#1764DC',ink:'#142644',muted:'#526782',pale:'#EAF3FF',line:'#C9DDF5',cyan:'#46A8F0',navy:'#1047A1',red:'#D74C55',green:'#16806F'};
const SOURCE='C:/Users/LuongBaoLong/Desktop/Slide_Hamilton_Ma_di_tuan_20261209/Phan_1_Do_thi_Hamilton_Ma_di_tuan_7_slide.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(SOURCE));
if(p.slides.items.length!==7)throw Error('Source deck changed');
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
function table(s,values,x,y,width,height,columns,size=18){
 const t=s.tables.add({rows:values.length,columns:values[0].length,left:x,top:y,width,height,values,columnWidths:columns});
 t.borders.assign({style:'solid',fill:C.line,width:.7});
 for(let r=0;r<values.length;r++)for(let c=0;c<values[0].length;c++){
  const cell=t.getCell(r,c);cell.fill=r===0?C.blue:r%2?'#F0F6FE':'#FFFFFF';
  cell.text.style={fontFamily:FONT,fontSize:size+'pt',color:r===0?'#FFFFFF':C.ink,bold:r===0,insets:10,verticalAlignment:'middle',alignment:c===0?'left':'center'};
 }
 return t;
}

const SRC={
 paper:'Nguyen, Vo, Nguyen (2022). UIT-HWDB: Using Transferring Method to Construct A Novel Benchmark for Evaluating Unconstrained Handwriting Image Recognition in Vietnamese. Section IV-A, Algorithm 1. https://arxiv.org/abs/2211.05407',
 data:'Kho dữ liệu chính thức UIT-HWDB, bảng thống kê word/line/paragraph. https://github.com/nghiangh/UIT-HWDB-dataset',
 ctc:'Graves et al. (2006). Connectionist Temporal Classification: Labelling Unsegmented Sequence Data with Recurrent Neural Networks, sections 2–4. https://www.cs.toronto.edu/~graves/icml_2006.pdf',
 project:'Project Recognizing-Vietnamese-handwriting, models/full-corpus-20261208/protocol.json và từng result.json, provenance.json, test_results.json. Sáu checkpoint đã được đối chiếu SHA256 với kết quả test ngày 09/12/2026',
 implementation:'Mã nguồn project: training/context_htr.py, baseline_models.py, convtext_htr.py, train_full_corpus.py, paragraph_ctc.py và viz/backend/server.py. Đây là các cài đặt gọn để đối chiếu, không khẳng định tái hiện nguyên vẹn các kiến trúc trong bài báo',
 user:'Sơ đồ và mô tả tạo UIT-HWDB do người dùng cung cấp trong yêu cầu ngày 09/12/2026. Đã đối chiếu với Section IV-A và Algorithm 1 của bài báo gốc'
};
const OCR_MASTER=p.masters.add('OCR blue white master');
shape(OCR_MASTER,'Blue white backdrop',0,0,1280,720,'linear(30deg, #FFFFFF 0%, #EAF5FF 55%, #7CB8F5 100%)');
const frame=shape(OCR_MASTER,'White content frame',28,22,1224,650,'#FFFFFF/94','roundRect',{style:'solid',fill:'#B8D5F5',width:1});frame.borderRadius=22;
txt(OCR_MASTER,'OCR CHỮ VIẾT TAY TIẾNG VIỆT',64,684,960,18,9.5,C.muted);
addSlideNumber(OCR_MASTER,{position:{left:1160,top:682,width:52,height:22},style:{fontFamily:FONT,fontSize:'10pt',color:C.muted,alignment:'right',insets:0}});
const layout=p.layouts.add('OCR blue white content');layout.setParentLayoutId(OCR_MASTER.id);
const kickerSlot=defineLayoutSlot(layout,{name:'Section',type:'body',index:2,position:{left:64,top:42,width:1100,height:25},style:{fontFamily:FONT,fontSize:'11pt',color:C.blue,bold:true,insets:0}});
const titleSlot=defineLayoutSlot(layout,{name:'Title',type:'title',index:0,position:{left:64,top:78,width:1150,height:60},style:{fontFamily:FONT,fontSize:'32pt',color:C.ink,bold:true,insets:0}});
const subtitleSlot=defineLayoutSlot(layout,{name:'Subtitle',type:'subtitle',index:1,position:{left:64,top:146,width:1140,height:56},style:{fontFamily:FONT,fontSize:'17pt',color:C.muted,insets:0}});
const openingMaster=p.masters.add('OCR opening without page number');
shape(openingMaster,'Blue white backdrop',0,0,1280,720,'linear(30deg, #FFFFFF 0%, #EAF5FF 55%, #7CB8F5 100%)');
const openingFrame=shape(openingMaster,'White content frame',28,22,1224,650,'#FFFFFF/94','roundRect',{style:'solid',fill:'#B8D5F5',width:1});openingFrame.borderRadius=22;
txt(openingMaster,'OCR CHỮ VIẾT TAY TIẾNG VIỆT',64,684,960,18,9.5,C.muted);
const divider=p.layouts.add('OCR section opening');divider.setParentLayoutId(openingMaster.id);
const headingLog=[];
function slide(title,subtitle,section,source,cues,sources){
 for(const t of [title,subtitle,section])if(t.endsWith('.'))throw Error('Heading punctuation');
 const s=p.slides.add({layoutId:layout.id});fillLayoutSlot(s,kickerSlot,section);fillLayoutSlot(s,titleSlot,title);fillLayoutSlot(s,subtitleSlot,subtitle);
 if(source)txt(s,source,64,639,1136,22,9.5,C.muted,false,'Source footnote');
 note(s,cues,sources);headingLog.push({combined:p.slides.items.length,title,subtitle});return s;
}
async function picture(s,file,x,y,w,h,alt){
 const b=await fs.readFile(ROOT+'/assets/'+file);return s.images.add({blob:b.buffer.slice(b.byteOffset,b.byteOffset+b.byteLength),contentType:'image/png',position:{left:x,top:y,width:w,height:h},fit:'contain',alt});
}
function arrow(s,x1,y1,x2,y2){
 const a=Math.atan2(y2-y1,x2-x1),dx=Math.cos(a),dy=Math.sin(a);
 line(s,x1,y1,x2-8*dx,y2-8*dy,C.blue,2);
 const q=shape(s,'Flow arrow',x2-12*dx-7,y2-12*dy-7,14,14,C.blue,'triangle');
 q.position={left:x2-12*dx-7,top:y2-12*dy-7,width:14,height:14,rotation:a*180/Math.PI+90};
}
function box(s,title,sub,x,y,w,h=84,blue=false){
 shape(s,'Dataset flow box',x,y,w,h,blue?C.blue:C.pale,'roundRect',{style:'solid',fill:C.line,width:1});
 const q=txt(s,title,x+12,y+13,w-24,34,19,blue?'#FFFFFF':C.ink,true,'Panel heading');q.text.alignment='center';
 if(sub){const t=txt(s,sub,x+12,y+49,w-24,h-54,16,blue?'#FFFFFF':C.muted);t.text.alignment='center';}
}
const modelNames={crnn_lstm_v1:'CRNN–BiLSTM',crnn_gru_v1:'CRNN–BiGRU',context_htr_v1:'ContextHTR',cnn_tcn_v1:'CNN–TCN',htr_convtext_v1:'HTR–ConvText',cnn_transformer_v1:'CNN–Transformer'};
const percent=x=>(100*x).toFixed(2).replace('.',',')+'%';
const number=x=>x.toLocaleString('de-DE');

// 8 / 1. Introduce Part 2 and the application with a real held-out example.
{
 const s=p.slides.add({layoutId:divider.id});
 txt(s,'PHẦN 2',64,55,1090,35,15,C.blue,true,'Section');
 txt(s,'ỨNG DỤNG THUẬT TOÁN HỌC MÁY\nOCR NHẬN DẠNG CHỮ VIẾT TAY\nTIẾNG VIỆT',64,117,1140,226,36,C.blue,true,'Title');
 txt(s,'Đầu vào là ảnh chữ viết tay, đầu ra là văn bản Unicode',67,344,1134,43,23,C.ink,false,'Subtitle');
 await picture(s,'good.png',75,409,1125,98,'Ảnh dòng test thật của project');
 txt(s,EVIDENCE.good_example.prediction,78,536,1125,56,21,C.ink);
 txt(s,'Ứng dụng: số hóa ghi chép và hỗ trợ nhập liệu',78,600,1125,33,18,C.muted);
 note(s,[
  'OCR là viết tắt của Optical Character Recognition. Đầu vào offline là ảnh, khác với dữ liệu tọa độ online của VNOnDB được dùng khi xây dựng dataset. Ví dụ trên là bản OCR thuần của CRNN–BiLSTM, không dùng LLM sửa lại. Ảnh nằm trong train_data theo cấu trúc nguồn cũ nhưng được giữ trong test của cách chia theo nhóm nguồn hiện tại.'
 ],[SRC.project,'Ví dụ test của crnn_lstm_v1: '+EVIDENCE.good_example.image]);
 headingLog.push({combined:8,title:'Ứng dụng thuật toán học máy OCR nhận dạng chữ viết tay tiếng Việt'});
}
// 9 / 2. Recreate the supplied construction diagram with native shapes.
{
 const s=slide('UIT-HWDB được tạo từ VNOnDB và IAM','Kết hợp nét viết của người thật, màu nét/nền và ground-truth tiếng Việt','NGUỒN GỐC BỘ DỮ LIỆU',
 'Nguồn: Nguyen và cộng sự (2022), mục IV-A, Algorithm 1, Transferring method',[
  'VNOnDB cung cấp tọa độ nét viết và nhãn. Nối các điểm để dựng hình chữ, giữ hình dạng và phong cách viết tự nhiên. IAM là nguồn thống kê cường độ nét và nền, không phải nguồn nhãn tiếng Việt. Chuẩn hóa mức xám về [0,1], xấp xỉ bằng Beta(alpha,beta), lấy mẫu rồi đưa về thang 0–255. Nhãn văn bản gốc đi theo nhánh kiểm tra và sửa nhãn riêng. Đây là phương pháp tạo dataset của tác giả UIT-HWDB, project này sử dụng bộ dữ liệu đã phát hành.'
 ],[SRC.paper,SRC.data,SRC.user]);
 box(s,'VNOnDB','Tọa độ nét viết',75,225,270,90);
 box(s,'Dựng hình chữ','Giữ phong cách người viết',400,225,295,90);
 box(s,'IAM','Ảnh viết tay thực tế',75,359,270,90);
 box(s,'Ước lượng nét và nền','Màu / cường độ, Beta(α, β)',400,359,295,90);
 box(s,'Ảnh tổng hợp','Lấy mẫu màu nét và nền',778,293,242,112,true);
 box(s,'UIT-HWDB','Ảnh và nhãn',1060,315,152,106,true);
 box(s,'Ground-truth text','Nhãn từ VNOnDB',75,515,300,90);
 box(s,'Kiểm tra, sửa nhãn','Đối chiếu văn bản và ảnh',499,515,308,90);
 arrow(s,345,270,400,270);arrow(s,345,404,400,404);
 arrow(s,695,270,778,325);arrow(s,695,404,778,371);arrow(s,1020,349,1060,349);
 arrow(s,375,560,499,560);
 line(s,807,560,1137,560,C.blue,2);arrow(s,1137,560,1137,421);
}
// 10 / 3. Actual release/project corpus and partitions.
{
 const s=slide('Dữ liệu sử dụng trong project','119.162 ảnh thuộc ba mức: từ, dòng và đoạn văn','MÔ TẢ BỘ DỮ LIỆU',
 'Nguồn: kho UIT-HWDB và giao thức chia dữ liệu full corpus của project',[
  'Các tổng số ba mức được kho dataset công bố và khớp snapshot local. Cách chia train/validation/test trong bảng là giao thức riêng của project, không phải bảng benchmark gốc trong paper. Các crop cùng nhóm nguồn được giữ chung một partition. Nhóm nguồn là nhóm tài liệu trong dữ liệu, không phải một xác nhận độc lập người viết. Test không đi vào tối ưu hoặc chọn checkpoint. Kiểm tra số lượng/hash không có nghĩa toàn bộ nhãn đã được đọc soát thủ công.'
 ],[SRC.data,SRC.project]);
 const S=EVIDENCE.protocol.dataset_summary;
 const rows=[['Mức ảnh','Train','Validation','Test','Tổng'],...['word','line','paragraph'].map((k,i)=>[['Từ','Dòng','Đoạn'][i],number(S.split_counts.train[k]),number(S.split_counts.val[k]),number(S.split_counts.test[k]),number(S.total_by_kind[k])])];
 table(s,rows,75,235,1130,281,[235,225,225,225,220],20);
 txt(s,'Chia theo nhóm nguồn, giữ test tách khỏi quá trình học',82,550,1110,43,23,C.blue,true);
 txt(s,'Đầu vào: ảnh và nhãn Unicode. Dấu thanh và nét nối là những điểm khó.',82,602,1110,31,18,C.muted);
}
// 11 / 4. Theory, CTC and algorithms.
{
 const s=slide('CNN, mô hình chuỗi và CTC','Học ánh xạ từ ảnh sang chuỗi ký tự có độ dài thay đổi','CƠ SỞ LÝ THUYẾT VÀ THUẬT TOÁN',
 'Nguồn: Graves và cộng sự (2006); mã nguồn các kiến trúc trong project',[
  'CNN học đặc trưng nét bút và dấu. BiLSTM/BiGRU mô hình hóa quan hệ hai chiều, TCN dùng tích chập giãn, Transformer dùng attention trên đặc trưng thị giác. CTC học từ nhãn chuỗi mà không cần vị trí từng ký tự. Greedy decoding gộp các nhãn lặp kề nhau trước rồi bỏ blank. ContextHTR thêm residual CNN và self-attention trên BiLSTM. HTR–ConvText dựa trên CNN–TCN, thêm bộ dự đoán ngữ cảnh học bằng mục tiêu phụ. Các mục tiêu ngữ cảnh do LLM tạo chỉ từ tập train, không nhận test và không cần API khi suy luận.'
 ],[SRC.ctc,SRC.implementation,SRC.project]);
 const blocks=[['Ảnh chữ','Thang xám'],['CNN','Đặc trưng nét'],['Mô hình chuỗi','BiLSTM / GRU / TCN / attention'],['CTC','Chuỗi ký tự']];
 blocks.forEach(([t,b],i)=>{const x=75+i*290;box(s,t,b,x,227,250,105,i===3);if(i<3)arrow(s,x+250,278,x+290,278);});
 txt(s,'CTC học từ nhãn toàn chuỗi, không cần cắt và gán nhãn từng ký tự',80,365,1110,61,22,C.blue,true);
 panel(s,'Bốn mô hình cơ sở','CRNN–BiLSTM, CRNN–BiGRU\nCNN–TCN, CNN–Transformer',82,446,506,155);
 panel(s,'Hai hướng bổ sung','ContextHTR: residual và attention\nHTR–ConvText: mục tiêu ngữ cảnh khi train',674,446,521,163);
}
// 12 / 5. Implementation and application, frozen training protocol.
{
 const s=slide('Huấn luyện và triển khai demo','Sáu mô hình khởi tạo từ đầu, chạy trên Kaggle T4','CÀI ĐẶT VÀ BÀI TOÁN ỨNG DỤNG',
 'Nguồn: provenance, lịch sử huấn luyện và pipeline web demo của project',[
  'Mỗi mô hình chạy 5 epoch ảnh từ, sau đó 60 epoch joint ảnh dòng/đoạn. Mỗi joint epoch dùng đủ dữ liệu dòng và đoạn train. AdamW, AMP và CTC được dùng trong training. Ảnh chuẩn hóa cao 80, rộng tối đa 384 cho từ và 1536 cho dòng. Ảnh đoạn được tách dải chữ bằng ảnh, ghép logits và học trên toàn nhãn đoạn, không phải một mô hình học bố cục trang. Chọn checkpoint bằng macro CER validation của ba mức trước khi đánh giá test. Demo React + FastAPI/Gradio chạy sáu checkpoint đã tải về, mặc định BiLSTM. Có tùy chọn LLM hậu xử lý bằng văn bản cho BiLSTM, nhưng điểm test trong slide sau được đo trước bước này.'
 ],[SRC.implementation,SRC.project]);
 [['Ảnh từ','5 epoch'],['Dòng và đoạn','60 epoch joint'],['Validation','Chọn checkpoint'],['Test','Chấm điểm OCR thuần']].forEach(([t,b],i)=>{const x=75+i*290;box(s,t,b,x,234,250,103,i===2);if(i<3)arrow(s,x+250,285,x+290,285);});
 panel(s,'Cài đặt học máy','Python, PaddlePaddle, AdamW và AMP. Ảnh chuẩn hóa cao 80 pixel, giữ tỷ lệ.',82,391,510,181);
 panel(s,'Ứng dụng trên web','Tải ảnh từ, dòng hoặc đoạn. Chọn một trong sáu mô hình để xuất và sao chép văn bản.',683,391,510,181);
 txt(s,'Điểm test phản ánh OCR thuần, không dùng LLM sửa đầu ra',82,592,1110,38,20,C.blue,true);
}
// 13 / 6. Six verified test results.
{
 const s=slide('Kết quả test của sáu mô hình','CER: tỷ lệ lỗi ký tự. Macro CER: trung bình ba mức. Thấp hơn tốt hơn','KẾT QUẢ THỰC NGHIỆM',
 'Nguồn: kết quả đánh giá test của sáu checkpoint full corpus trong project',[
  'CER tính tổng khoảng cách chỉnh sửa ký tự chia tổng ký tự tham chiếu cho từng mức ảnh. Macro CER là trung bình không trọng số của CER word, line và paragraph, không phải CER gộp mọi mẫu. Test có 18.020 ảnh từ, 1.224 ảnh dòng và 191 ảnh đoạn. Mỗi kết quả gắn với checkpoint được chọn bằng validation. Không dùng hậu xử lý LLM, lexicon hoặc mô hình ngôn ngữ để tính các chỉ số này. BiLSTM tốt nhất tổng thể, TCN tốt nhất trên ảnh dòng. Một seed không đủ để khẳng định chênh lệch có ý nghĩa thống kê.'
 ],[SRC.project]);
 const order=['crnn_lstm_v1','crnn_gru_v1','context_htr_v1','cnn_tcn_v1','htr_convtext_v1','cnn_transformer_v1'];
 const rows=[['Mô hình','CER từ','CER dòng','CER đoạn','Macro CER'],...order.map(m=>{const r=EVIDENCE.models[m].result;return[modelNames[m],...['word','line','paragraph'].map(k=>percent(r.test_by_kind[k].cer)),percent(r.test_macro_cer)];})];
 table(s,rows,73,222,1134,350,[350,196,196,196,196],18);
 txt(s,'BiLSTM tốt nhất tổng thể: 12,82%. TCN tốt nhất ảnh dòng: 6,94%.',80,586,1120,41,20,C.blue,true);
}
// 14 / 7. Actual error and a balanced conclusion.
{
 const s=slide('Phân tích lỗi và đánh giá','Mô hình đã nhận dạng được chữ, nhưng lỗi dấu tiếng Việt vẫn còn','PHÂN TÍCH, ĐÁNH GIÁ',
 'Nguồn: một dự đoán sai thật trên line test của CRNN–BiLSTM, không dùng LLM',[
  'Ví dụ ảnh này có ground truth “cậu bé năm xưa, với bao nghị lực và quyết tâm, đã chiến thắng”, dự đoán đổi “bé” thành “bế”. Dấu thanh có thể làm thay đổi nghĩa dù câu vẫn có vẻ trôi chảy. Bộ dữ liệu giữ nét người viết thật nhưng ảnh đầu ra là tổng hợp, chưa chứng minh khả năng tổng quát trên mọi ảnh điện thoại hoặc tài liệu thực địa. Cần bổ sung kiểm thử ảnh chụp thực tế và chạy nhiều seed. ConvText chưa vượt BiLSTM ở macro CER, nên chưa thể khẳng định mục tiêu ngữ cảnh đem lại cải thiện. Chất lượng nhãn và lỗi tách dòng đoạn văn vẫn cần rà soát bằng ảnh.'
 ],[SRC.paper,SRC.project,SRC.implementation,'Ví dụ test: '+EVIDENCE.error_example.image]);
 await picture(s,'error.png',77,223,1120,109,'Ảnh test có lỗi nhận dạng dấu thanh');
 txt(s,'Ground truth: “cậu bé…”',84,355,535,45,23,C.ink,true);
 txt(s,'Dự đoán: “cậu bế…”',681,355,520,45,23,C.red,true);
 panel(s,'Giới hạn','Một seed, ảnh tổng hợp và lỗi dấu còn tồn tại. Chưa thể suy rộng sang mọi ảnh chụp thực tế.',84,441,515,161);
 panel(s,'Hướng cải thiện','Rà nhãn bằng ảnh, kiểm thử ảnh chụp mới và tăng cường dữ liệu phù hợp với nét chữ, nền giấy.',681,441,515,161);
}

if(p.slides.items.length!==14)throw Error('Expected 7 Hamilton + 7 OCR slides');
await fs.writeFile('ocr-outline.json',JSON.stringify(headingLog,null,2));
await fs.mkdir('renders',{recursive:true});
for(let i=7;i<14;i++){
 const img=await p.export({slide:p.slides.items[i],format:'png',scale:1.25});
 await fs.writeFile('renders/slide-'+String(i+1).padStart(2,'0')+'.png',new Uint8Array(await img.arrayBuffer()));
}
async function finalize(name,total,owners,source,receipt){
 const candidate=path.resolve(name+'-candidate.pptx');await(await PresentationFile.exportPptx(p)).save(candidate);
 const r=await finalizePresentation({workspaceDir:ROOT,candidatePath:candidate,
  finalPath:ROOT+'/final/'+name+'.pptx',pythonExecutable:PY,
  integrityValidatorPath:SKILL+'/container_tools/inspect_presentation_package_integrity.py',
  layoutValidatorPath:SKILL+'/container_tools/inspect_presentation_layout_geometry.py',
  layoutArgs:['--expected-slide-size-emu','12192000,6858000','--expected-slide-count',String(total),'--validate-bullet-geometry',
              '--cover-role',source?'preserve':'cover',...owners.flatMap(n=>['--require-native-table-slide',String(n)])],
  ...(source?{sourcePresentationPath:source}:{}),maxTotalSlideCount:total,
  fontPolicy:{basis:'design',families:[FONT]},requiredNativeTableOwnerSlides:owners,requiredNativeChartOwnerSlides:[],
  verifyArtifactToolImport:true,receiptPath:ROOT+'/build/'+receipt+'.json'});
 console.log('Validated',r.finalPath,total,'slides');
}
await finalize('Thuyet_trinh_Hamilton_va_OCR_14_slide_hoan_chinh',14,[3,4,6,10,13],SOURCE,'validation-combined-final');
p.slides.keep([7,8,9,10,11,12,13]);
await finalize('Phan_2_Hoc_may_OCR_7_slide_hoan_chinh',7,[3,6],null,'validation-part2-final');
