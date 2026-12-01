import type { ReactNode } from 'react';
import { SlidersHorizontal,Bell, BellRing, ChevronRight, PanelLeftClose, PanelLeftOpen, Search } from 'lucide-react';



type Props={timers?:ReactNode;activity?:ReactNode;filterCount:number;onFilters:()=>void;page:string;query:string;profileName:string;alertCount:number;collapsed:boolean;initials:(value:string)=>string;onQuery:(value:string)=>void;onToggle:()=>void;onNotifications:()=>void;onProfile:()=>void;onPalette?:()=>void};



export default function AppHeader(props:Props){

 return <header><div className="breadcrumb"><button className="icon-button" aria-label={props.collapsed?"Expandir menu":"Recolher menu"} aria-expanded={!props.collapsed} aria-controls="workspace-sidebar" onClick={props.onToggle}>{props.collapsed?<PanelLeftOpen size={19}/>:<PanelLeftClose size={19}/>}</button><span>Meu espaço</span><ChevronRight size={13}/><strong>{props.page}</strong></div><div className="header-right"><div className="search"><Search size={16}/><input maxLength={200} placeholder="Buscar projetos, tarefas..." aria-label="Buscar projetos e tarefas" value={props.query} onChange={e=>props.onQuery(e.target.value)}/>{props.onPalette&&<button type="button" className="palette-hint" title="Busca rápida (Ctrl+K)" aria-label="Abrir busca rápida" onClick={props.onPalette}><kbd>Ctrl K</kbd></button>}</div>{props.activity}<button className="filter-trigger" onClick={props.onFilters}><SlidersHorizontal size={16}/> Filtrar tarefas{props.filterCount>0&&<span>{props.filterCount}</span>}</button><button className="notification-button" aria-label={props.alertCount?`${props.alertCount} avisos de prazo`:'Sem avisos de prazo'} title="Avisos de prazo" onClick={props.onNotifications}>{props.alertCount?<BellRing size={17}/>:<Bell size={17}/>} {props.alertCount>0&&<span>{props.alertCount}</span>}</button><button className="avatar small-avatar avatar-button" aria-label="Editar meu perfil" title={props.profileName||'Meu perfil'} onClick={props.onProfile}>{props.initials(props.profileName)}</button></div>{props.timers}</header>;

}
