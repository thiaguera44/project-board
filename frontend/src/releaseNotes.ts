/** Release notes: the CHANGELOG (bundled with the app) and the GitHub release text, turned into short in-app summaries. */

export type NoteBlock={kind:'version'|'heading'|'item';text:string};

const parts=(version:string)=>version.replace(/^v/,'').split('.').map(part=>Number.parseInt(part,10)||0);
export function compareVersions(a:string,b:string){
 const left=parts(a),right=parts(b);
 for(let i=0;i<3;i++){const diff=(left[i]||0)-(right[i]||0);if(diff)return Math.sign(diff)}
 return 0;
}

const headingNames:Record<string,string>={adicionado:'Novidades',alterado:'Melhorias',corrigido:'Correções',removido:'Removido',compatibilidade:'Compatibilidade'};
// Sections that do not describe what changed for the person (how to install, links to the full list).
const skipped=/^(como instalar|instala[cç][aã]o|detalhes)/i;

/** Markdown subset used in our notes: "## / ###" headings and "- " items (continuation lines are joined). */
export function parseNotes(markdown:string):NoteBlock[]{
 const blocks:NoteBlock[]=[];let skipping=false;
 for(const raw of markdown.replace(/\r/g,'').split('\n')){
  const line=raw.trimEnd();
  const version=line.match(/^##\s+\[?v?(\d+\.\d+\.\d+)\]?\s*(?:[—–-]\s*[\d-]+)?\s*(?:·\s*(.+))?$/);
  if(version){skipping=false;blocks.push({kind:'version',text:version[2]?`Versão ${version[1]} · ${version[2]}`:`Versão ${version[1]}`});continue}
  const heading=line.match(/^#{2,4}\s+(.+)$/);
  if(heading){
   const title=heading[1].trim();skipping=skipped.test(title);
   if(!skipping&&!/^jo[aã]o runit\s+\d/i.test(title))blocks.push({kind:'heading',text:headingNames[title.toLocaleLowerCase('pt-BR')]||title});
   continue;
  }
  if(skipping||!line.trim())continue;
  const item=line.match(/^\s*[-*]\s+(.+)$/);
  if(item)blocks.push({kind:'item',text:item[1]});
  else if(/^\s{2,}\S/.test(raw)&&blocks[blocks.length-1]?.kind==='item')blocks[blocks.length-1].text+=' '+line.trim();
 }
 return blocks.filter((block,index)=>block.kind!=='heading'||blocks[index+1]?.kind==='item');
}

/** CHANGELOG entries newer than `after` (exclusive) up to `upTo` (inclusive), newest first, at most `limit` versions. */
export function changelogBetween(changelog:string,after:string,upTo:string,limit=3){
 const sections=changelog.replace(/\r/g,'').split(/\n(?=## \[)/).filter(section=>section.startsWith('## ['));
 return sections.filter(section=>{const version=section.match(/^## \[(\d+\.\d+\.\d+)\]/)?.[1]||'';return version&&compareVersions(version,upTo)<=0&&(!after||compareVersions(version,after)>0)}).slice(0,limit).join('\n');
}

/** "**bold**", "`code`" and "[text](url)" become plain pieces the component can render safely. */
export function inlinePieces(text:string):{text:string;strong?:boolean}[]{
 const clean=text.replace(/\[([^\]]+)\]\([^)]*\)/g,'$1').replace(/`([^`]+)`/g,'$1');
 return clean.split(/(\*\*[^*]+\*\*)/).filter(Boolean).map(piece=>piece.startsWith('**')&&piece.endsWith('**')?{text:piece.slice(2,-2),strong:true}:{text:piece});
}
