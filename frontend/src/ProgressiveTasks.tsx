import { useId,useState,type ReactNode } from 'react';
import { Plus,ChevronUp } from 'lucide-react';

type Props<T>={items:T[];step:number;resetKey:string;label:string;children:(visible:T[])=>ReactNode};
export default function ProgressiveTasks<T>({items,step,resetKey,label,children}:Props<T>){
 const id=useId();const [view,setView]=useState({key:resetKey,limit:step});
 if(view.key!==resetKey)setView({key:resetKey,limit:step});
 const limit=view.key===resetKey?view.limit:step;
 const count=Math.min(limit,items.length),remaining=Math.max(0,items.length-count);
 return <><div id={id}>{children(items.slice(0,count))}</div>{items.length>step&&<div className="task-list-expansion"><small role="status">{count} de {items.length} tarefas</small><div>{remaining>0&&<button type="button" aria-label={`Mais tarefas em ${label}`} aria-controls={id} onClick={()=>setView({key:resetKey,limit:count+step})}><Plus size={14}/> Mais tarefas ({remaining})</button>}{count>step&&<button type="button" aria-label={`Reduzir tarefas em ${label}`} aria-controls={id} onClick={()=>setView({key:resetKey,limit:step})}><ChevronUp size={14}/> Mostrar menos</button>}</div></div>}</>;
}
