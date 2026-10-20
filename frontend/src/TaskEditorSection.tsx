import { useInterfacePreference } from './InterfacePreferences';
import { useId,useState,type ReactNode } from 'react';
import { ChevronDown,ArrowUpRight,X } from 'lucide-react';
import ModalFrame from './ModalFrame';

type Props={
 title:string;
 description?:string;
 count?:string|number;
 icon?:ReactNode;
 defaultOpen?:boolean;
 children:ReactNode;
 className?:string;
 presentation?:'window'|'inline';
};

export default function TaskEditorSection({title,description,count,icon,defaultOpen=false,children,className='',presentation='window'}:Props){
 const [sections,setSections]=useInterfacePreference('sections');
 const [visible,setVisible]=useState(false);const id=useId();
 const open=sections[title]??defaultOpen;
 if(presentation==='window')return <section className={`task-section-launcher ${className}`}>
  <button type="button" className="task-section-launch" aria-label={`Abrir ${title}`} aria-haspopup="dialog" aria-expanded={visible} onClick={()=>setVisible(true)}><span className="task-section-icon">{icon}</span><span className="task-section-copy"><strong>{title}</strong>{description&&<small>{description}</small>}</span>{count!==undefined&&<span className="task-section-count">{count}</span>}<ArrowUpRight size={16}/></button>
  <ModalFrame open={visible} labelledBy={id} onClose={()=>setVisible(false)} className="task-detail-window"><section className="modal task-detail-modal"><div className="section-heading"><h2 id={id}>{visible?title:''}</h2><button type="button" className="icon-button" aria-label={`Fechar ${title}`} onClick={()=>setVisible(false)}><X size={20}/></button></div><div className="task-section-content">{children}</div><div className="modal-actions"><button type="button" onClick={()=>setVisible(false)}>Voltar à tarefa</button></div></section></ModalFrame>
 </section>;
 return <details className={`task-editor-section ${className}`.trim()} open={open} onToggle={event=>{const next=event.currentTarget.open;if(next!==open)setSections(previous=>({...previous,[title]:next}))}}>
  <summary>
   <span className="task-section-icon">{icon}</span>
   <span className="task-section-copy"><strong>{title}</strong>{description&&<small>{description}</small>}</span>
   {count!==undefined&&<span className="task-section-count">{count}</span>}
   <ChevronDown className="task-section-chevron" size={16}/>
  </summary>
  <div className="task-section-content">{children}</div>
 </details>;
}
