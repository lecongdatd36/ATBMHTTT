import fs from 'node:fs/promises';
import { FileBlob, PresentationFile } from '@oai/artifact-tool';
const output='D:/GK_ATBMHT/tmp/deck23';
await fs.mkdir(output,{recursive:true});
const deck=await PresentationFile.importPptx(await FileBlob.load('C:/Users/Admin/Downloads/23.pptx'));
await fs.writeFile(output+'/source.inspect.ndjson',(await deck.inspect({select:'$.slides[*]',include:['id','index','layout','elements.id','elements.kind','elements.name','elements.text','elements.position','elements.style']})).ndjson);
for(const [i,slide] of deck.slides.items.entries()){
  const png=await slide.export({format:'png',scale:.75});
  await fs.writeFile(output+`/source-${i+1}.png`,new Uint8Array(await png.arrayBuffer()));
  if([9,10,11,13].includes(i))await fs.writeFile(output+`/source-${i+1}.layout.json`,await (await slide.export({format:'layout',detail:'full'})).text());
}
console.log('Imported and rendered',deck.slides.items.length,'slides');
