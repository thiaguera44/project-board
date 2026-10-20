import { useEffect, useState } from 'react';
import { ArchiveRestore, Trash2 } from 'lucide-react';
import { apiRequest } from './api';
import ModalFrame from './ModalFrame';
import PagedList from './PagedList';

type Item={id:number;kind:'task'|'project';title:string;deleted_at:string};
export default function TrashPage({onChanged}:{onChanged:()=>Promise<void>}){
 const [items,setItems]=useState<Item[]>([]),[busy,setBusy]=useState(false),[error,setError]=useState(''),[message,setMessage]=useState(''),[removing,setRemoving]=useState<Item|null>(null);
 async function load(){setItems(await apiRequest('/trash'))}
 useEffect(()=>{void load().catch(e=>setError((e as Error).message))},[]);
 async function restore(item:Item){setBusy(true);setError('');setMessage('');try{const result=await apiRequest(`/trash/${item.id}/restore`,'POST');await onChanged();await load();setMessage('Item recuperado.'+(result.warnings.length?' '+result.warnings.join(' '):''))}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 async function purge(){if(!removing)return;setBusy(true);setError('');try{await apiRequest(`/trash/${removing.id}`,'DELETE');setRemoving(null);await load();setMessage('Item excluído definitivamente. Horas e histórico preservados.')}catch(e){setError((e as Error).message)}finally{setBusy(false)}}
 return <section className="panel"><div className="section-heading"><div><h3>Lixeira</h3><p className="subtle">Recupere itens removidos. As horas e o histórico permanecem disponíveis.</p></div><Trash2 size={20}/></div>{error&&<p className="error" role="alert">{error}</p>}{message&&<p role="status">{message}</p>}<PagedList items={items} searchText={item=>item.title} render={item=><div className="archive-row" key={item.id}><Trash2 size={18}/><div><strong>{item.title}</strong><p>{item.kind==='task'?'Tarefa':'Projeto'} · Removido em {new Date(item.deleted_at).toLocaleString('pt-BR')}</p></div><div className="entry-actions"><button disabled={busy} onClick={()=>void restore(item)}><ArchiveRestore size={15}/> Recuperar</button><button disabled={busy} className="danger" aria-label={'Excluir definitivamente '+item.title} onClick={()=>setRemoving(item)}><Trash2 size={15}/></button></div></div>}/>{removing&&<ModalFrame labelledBy="purge-title" busy={busy} onClose={()=>setRemoving(null)}><section className="modal"><h2 id="purge-title">Excluir definitivamente?</h2><p>“{removing.title}” será removido da lixeira. Os anexos também serão apagados. Esta ação não pode ser desfeita.</p>{error&&<p className="error" role="alert">{error}</p>}<div className="modal-actions"><button autoFocus disabled={busy} onClick={()=>setRemoving(null)}>Cancelar</button><button className="danger" disabled={busy} onClick={()=>void purge()}>{busy?'Excluindo…':'Excluir definitivamente'}</button></div></section></ModalFrame>}</section>;
}
