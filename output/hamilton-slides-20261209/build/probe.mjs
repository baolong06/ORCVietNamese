import {Presentation,PresentationFile} from '@oai/artifact-tool';
const p=Presentation.create({slideSize:{width:1280,height:720}});
const s=p.slides.add();s.background.fill='#EEF6FF';
const t=s.shapes.add({name:'Title',geometry:'textbox',position:{left:80,top:80,width:1100,height:120},fill:'none',line:{style:'solid',fill:'none',width:0}});
t.text='Đồ thị Hamilton và mã đi tuần';t.text.style={fontFamily:'Arial',fontSize:'32pt',color:'#1364DB',bold:true};
await(await PresentationFile.exportPptx(p)).save('probe.pptx');
console.log('EXPORT OK');
try{const r=await p.export({slide:s,format:'png',scale:1});await(await import('node:fs/promises')).writeFile('probe.png',new Uint8Array(await r.arrayBuffer()));console.log('RENDER OK');}catch(e){console.log('RENDER FAILED',e.message)}
