import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const p=await PresentationFile.importPptx(await FileBlob.load('../final/Phan_1_Do_thi_Hamilton_Ma_di_tuan_trinh_chieu.pptx'));
console.log('SLIDES',p.slides.items.length,p.slides.items[0].id);
console.log('BODYLAYOUT',p.slides.items[1].layout.id,p.slides.items[1].layout.name);
console.log('SLOTS',p.slides.items[1].layout.placeholders.getAll().map(s=>({name:s.name,index:s.placeholderIndex,type:s.placeholderType})));
console.log('COVER',p.slides.items[0].shapes.items.map(s=>({name:s.name,text:String(s.text)})));
for(const s of [...p.slides.items].slice(1))p.delete(s.id);
console.log('AFTER DELETE',p.slides.items.length);
