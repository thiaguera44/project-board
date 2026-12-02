import type { ReactElement } from 'react';
import { Download, Sparkles, X } from 'lucide-react';
import ModalFrame from './ModalFrame';
import { inlinePieces, parseNotes } from './releaseNotes';

/** Release notes rendered from our markdown subset, as React elements (no HTML from the network is injected). */
export function ReleaseNotesBody({markdown,empty='Sem descrição para esta versão.'}:{markdown:string;empty?:string}){
 const blocks=parseNotes(markdown);
 if(!blocks.some(block=>block.kind==='item'))return <p className="subtle">{empty}</p>;
 const out:ReactElement[]=[];let items:ReactElement[]=[];
 const flush=()=>{if(items.length){out.push(<ul key={`list-${out.length}`}>{items}</ul>);items=[]}};
 blocks.forEach((block,index)=>{
  if(block.kind==='item'){items.push(<li key={index}>{inlinePieces(block.text).map((piece,i)=>piece.strong?<strong key={i}>{piece.text}</strong>:<span key={i}>{piece.text}</span>)}</li>);return}
  flush();
  out.push(block.kind==='version'?<h3 key={index} className="release-version">{block.text}</h3>:<h4 key={index}>{block.text}</h4>);
 });
 flush();
 return <div className="release-notes">{out}</div>;
}

type Props={
 mode:'available'|'installed';
 version:string;
 markdown:string;
 busy?:boolean;
 canInstall?:boolean;
 onInstall?:()=>void;
 onClose:()=>void;
};

/** "New version available" (before installing) or "What's new" (first start after an update). */
export default function ReleaseNotesDialog({mode,version,markdown,busy=false,canInstall=false,onInstall,onClose}:Props){
 const available=mode==='available';
 return <ModalFrame labelledBy="release-notes-title" onClose={onClose}><section className="modal release-dialog">
  <div className="section-heading"><h2 id="release-notes-title"><Sparkles size={18} aria-hidden/> {available?`Nova versão ${version} disponível`:`Novidades da versão ${version}`}</h2><button type="button" className="icon-button" aria-label="Fechar" data-close-modal onClick={onClose}><X size={20}/></button></div>
  <p className="profile-help">{available?'Veja o que melhorou antes de instalar. O app fecha, atualiza e abre de novo sozinho; seus dados são mantidos.':'O João RunIt foi atualizado. Resumo do que mudou:'}</p>
  <div className="release-scroll"><ReleaseNotesBody markdown={markdown}/></div>
  <div className="modal-actions">{available?<><button type="button" disabled={busy} data-close-modal onClick={onClose}>Depois</button>{canInstall&&<button type="button" className="primary" disabled={busy} onClick={onInstall}><Download size={15}/> {busy?'Instalando…':'Baixar e instalar'}</button>}</>
   :<button type="button" className="primary" data-close-modal onClick={onClose}>Entendi</button>}</div>
 </section></ModalFrame>;
}
