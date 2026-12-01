import { useEffect,useId,useRef,useState,type ReactNode } from 'react';
import { Plus,ChevronUp } from 'lucide-react';

type Props<T>={items:T[];step:number;resetKey:string;label:string;children:(visible:T[])=>ReactNode};
export default function ProgressiveTasks<T>({items,step,resetKey,label,children}:Props<T>){
 const id=useId();const sentinel=useRef<HTMLDivElement>(null);const [view,setView]=useState({key:resetKey,limit:step});
 if(view.key!==resetKey)setView({key:resetKey,limit:step});
 const limit=view.key===resetKey?view.limit:step;
 const count=Math.min(limit,items.length),remaining=Math.max(0,items.length-count);
 useEffect(()=>{const node=sentinel.current;if(!node||!remaining||!('IntersectionObserver'in window))return;const observer=new IntersectionObserver(([entry])=>{if(entry.isIntersecting)setView(current=>current.key===resetKey?{key:resetKey,limit:Math.min(items.length,current.limit+step)}:{key:resetKey,limit:step})},{rootMargin:'180px 0px'});observer.observe(node);return()=>observer.disconnect()},[items.length,remaining,resetKey,step]);
 return <><div id={id}>{children(items.slice(0,count))}</div>{items.length>step&&<div className="task-list-expansion" ref={sentinel}><small role="status">{count} de {items.length} tarefas renderizadas</small><div>{remaining>0&&<button type="button" aria-label={`Mais tarefas em ${label}`} aria-controls={id} onClick={()=>setView({key:resetKey,limit:count+step})}><Plus size={14}/> Carregar mais ({remaining})</button>}{count>step&&<button type="button" aria-label={`Reduzir tarefas em ${label}`} aria-controls={id} onClick={()=>setView({key:resetKey,limit:step})}><ChevronUp size={14}/> Recolher</button>}</div></div>}</>;
}
