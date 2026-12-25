import fs from 'node:fs/promises';
import {FileBlob,PresentationFile} from '@oai/artifact-tool';
const v2=process.argv.includes('--v2');
const out='D:/GK_ATBMHT/tmp/'+(v2?'deck23_v2':'deck23');
const deck=await PresentationFile.importPptx(await FileBlob.load('D:/GK_ATBMHT/results/deliverables/'+(v2?'23_ket_qua_Helper_V2.pptx':'23_bo_sung_ket_qua_train_validation_test.pptx')));
for(const [i,slide] of deck.slides.items.entries()){
 const png=await slide.export({format:'png',scale:.75});
 await fs.writeFile(out+`/final-${i+1}.png`,new Uint8Array(await png.arrayBuffer()));
}
const data=await deck.inspect({select:'$.slides[*]',include:['id','index','elements.name','elements.kind','elements.text','notes.text']});
await fs.writeFile(out+'/final.inspect.ndjson',data.ndjson);
console.log('Rendered all',deck.slides.items.length,'final slides.');
