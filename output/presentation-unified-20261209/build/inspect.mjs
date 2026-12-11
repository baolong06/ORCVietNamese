import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const source='C:/Users/LuongBaoLong/Desktop/Slide_Hamilton_va_OCR_20261209/Thuyet_trinh_Hamilton_va_OCR_14_slide.pptx';
const p=await PresentationFile.importPptx(await FileBlob.load(source));
console.log('MASTERS',p.masters.items.map(m=>({id:m.id,name:m.name,shapes:m.shapes.items.filter(s=>String(s.text)).map(s=>({id:s.id,name:s.name,text:String(s.text)}))})));
for(const i of [0,1,2,6,7,13]){
 console.log('SLIDE',i+1,'layout',p.slides.items[i].layout.name);
 console.log(p.slides.items[i].shapes.items.map(s=>({id:s.id,name:s.name,text:String(s.text),position:s.position})));
}
