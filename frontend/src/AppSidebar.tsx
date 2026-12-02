import type { ReactNode } from 'react';
import { Archive, ChevronRight, Clock3, Columns3, FolderKanban, Home, Palette, Plug, Settings, Trash2 } from 'lucide-react';
import type { BoardLabel } from './types';
import brandImage from './brand.png';

/** Main areas. Each groups the pages shown as tabs inside it. */
export const areas=[
 {name:'Hoje',icon:Home,pages:['Hoje']},
 {name:'Tarefas',icon:Columns3,pages:['Quadro Kanban','Tarefas']},
 {name:'Horas',icon:Clock3,pages:['Horas registradas','Revisão diária']},
 {name:'Projetos',icon:FolderKanban,pages:['Projetos','Relatórios']},
 {name:'Jira',icon:Plug,pages:['Integrações','Sincronizações']},
] as const;
/** Pages of earlier versions that no longer exist, and where they open now. */
export const pageAlias:Record<string,string>={Dashboard:'Hoje','Calendário':'Quadro Kanban',Etiquetas:'Hoje','Histórico':'Hoje'};

type Props={savedFilters?:ReactNode;page:string;boardName:string;profileName:string;taskCount:number;jiraPending?:number;labels?:BoardLabel[];priority?:string;status?:string;labelFilter?:string;onPage:(value:string)=>void;onCustomize:()=>void;onProfile:()=>void;onPriority?:(value:string)=>void;onStatus?:(value:string)=>void;onLabel?:(value:string)=>void;onClear?:()=>void;initials:(value:string)=>string};

export default function AppSidebar(props:Props){
 const current=areas.find(area=>(area.pages as readonly string[]).includes(props.page))?.name;
 return <aside id="workspace-sidebar"><button className="brand" onClick={props.onCustomize} aria-label="Personalizar aparência"><img className="brand-icon brand-avatar" src={brandImage} alt="" width={38} height={38}/><span className="brand-copy"><strong>{props.boardName}</strong><small>SEU ESPAÇO DE TRABALHO</small></span><Palette size={15}/></button><button className="workspace" onClick={props.onProfile} aria-label="Editar meu perfil"><span className="avatar">{props.initials(props.profileName)}</span><span className="workspace-name">{props.profileName||'Seu nome'}<small>Editar perfil</small></span><ChevronRight size={15}/></button>
  <nav aria-label="Navegação principal">{areas.map(area=>{const Icon=area.icon;const active=current===area.name;return <div className="nav-item" key={area.name}><button aria-label={area.name==='Tarefas'?`Tarefas ${props.taskCount}`:area.name==='Jira'&&props.jiraPending?`Jira ${props.jiraPending} pendentes`:area.name} className={active?'active':''} aria-current={active?'page':undefined} onClick={()=>props.onPage(area.pages[0])}><Icon size={18}/>{area.name}{area.name==='Tarefas'&&<span className="nav-count">{props.taskCount}</span>}{area.name==='Jira'&&Boolean(props.jiraPending)&&<span className="nav-count nav-alert" title="Registros de horas pendentes de envio">{props.jiraPending}</span>}</button></div>})}</nav>
  <section className="nav-settings" aria-label="Configurações"><p className="nav-label"><Settings size={12}/> Configurações</p>
   <button className={props.page==='Arquivados'?'active':''} aria-current={props.page==='Arquivados'?'page':undefined} onClick={()=>props.onPage('Arquivados')}><Archive size={15}/>Arquivados</button>
   <button className={props.page==='Lixeira'?'active':''} aria-current={props.page==='Lixeira'?'page':undefined} onClick={()=>props.onPage('Lixeira')}><Trash2 size={15}/>Lixeira</button>
   <button onClick={props.onCustomize}><Palette size={15}/>Personalizar</button>
  </section>
  <div className="sidebar-footer"><span className="online-dot"/> Organização que vira resultado.<small>{props.boardName}</small></div></aside>;
}
