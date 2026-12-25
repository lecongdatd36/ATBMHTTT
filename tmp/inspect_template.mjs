import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';
const deck=await PresentationFile.importPptx(await FileBlob.load('D:/GK_ATBMHT/CK_Squid_DOI.pptx'));
const out='D:/GK_ATBMHT/tmp/template';await fs.mkdir(out,{recursive:true});
const inspect=await deck.inspect({kind:'slide,textbox,shape,image,table,chart,layout',maxChars:1000000});
await fs.writeFile(out+'/inspect.ndjson',inspect.ndjson);
for (const [i,slide] of deck.slides.items.entries()) {
  const png=await deck.export({slide,format:'png',scale:1});
  await fs.writeFile(out+`/slide_${String(i+1).padStart(2,'0')}.png`,new Uint8Array(await png.arrayBuffer()));
}
console.log('Rendered',deck.slides.items.length);
