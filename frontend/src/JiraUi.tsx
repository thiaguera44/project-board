import type { KeyboardEvent, ReactNode } from 'react';
import { AlertTriangle, CheckCircle2, CircleDashed, Clock3, HelpCircle } from 'lucide-react';
import './jira.css';

/** Situação de um envio ao Jira, com rótulo, ícone e tom de cor. A cor nunca é o único sinal: sempre há texto e ícone. */
export const syncStates:Record<string,{label:string;tone:'info'|'success'|'danger'|'warning'|'neutral'}>={
 pending:{label:'Pendente',tone:'info'},
 failed:{label:'Falhou',tone:'danger'},
 uncertain:{label:'Conferir no Jira',tone:'warning'},
 sent:{label:'Enviado',tone:'success'},
};
const stateIcons={info:Clock3,success:CheckCircle2,danger:AlertTriangle,warning:HelpCircle,neutral:CircleDashed};

export function StatePill({state,label}:{state:string;label?:string}){
 const meta=syncStates[state]||{label:label||state,tone:'neutral' as const},Icon=stateIcons[meta.tone];
 return <span className={`jira-pill tone-${meta.tone}`}><Icon size={12} aria-hidden/>{label||meta.label}</span>;
}

export function IssueKey({value}:{value:string}){
 return value?<span className="jira-key">{value}</span>:null;
}

/** Contadores por situação que também funcionam como filtro da lista abaixo. */
export function StateFilters({counts,value,onChange,label='Filtrar por situação'}:{counts:Record<string,number>;value:string;onChange:(state:string)=>void;label?:string}){
 const total=Object.values(counts).reduce((sum,count)=>sum+count,0);
 const options=[['',{label:'Todas',tone:'neutral'}] as const,...Object.entries(syncStates)];
 return <div className="jira-state-filters" role="group" aria-label={label}>
  {options.map(([key,meta])=>{const count=key?counts[key]||0:total;return <button type="button" key={key||'all'} className={`tone-${meta.tone}`} aria-pressed={value===key} onClick={()=>onChange(key)}>
   <strong>{count}</strong><span>{meta.label}</span></button>})}
 </div>;
}

/** Linha de lista padronizada: chave do Jira, título, detalhes, situação e ações. */
export function JiraRow({issueKey,title,meta,state,stateLabel,children,actions}:{issueKey?:string;title:ReactNode;meta?:ReactNode;state?:string;stateLabel?:string;children?:ReactNode;actions?:ReactNode}){
 return <article className={'jira-row'+(state?` state-${state}`:'')}>
  <div className="jira-row-main">
   <div className="jira-row-title">{issueKey&&<IssueKey value={issueKey}/>}<strong>{title}</strong></div>
   {meta&&<p className="jira-row-meta">{meta}</p>}
   {children}
  </div>
  {(state||actions)&&<div className="jira-row-side">{state&&<StatePill state={state} label={stateLabel}/>}{actions&&<div className="jira-row-actions">{actions}</div>}</div>}
 </article>;
}

export type JiraTab={id:string;label:string;icon:ReactNode;badge?:number;badgeTone?:'danger'|'info'};

/** Abas acessíveis (setas, Home e End) para as áreas de configuração do Jira. */
export function JiraTabs({tabs,value,onChange,idPrefix}:{tabs:JiraTab[];value:string;onChange:(id:string)=>void;idPrefix:string}){
 function onKey(event:KeyboardEvent<HTMLDivElement>){
  const index=tabs.findIndex(tab=>tab.id===value);
  const next=event.key==='ArrowRight'?index+1:event.key==='ArrowLeft'?index-1:event.key==='Home'?0:event.key==='End'?tabs.length-1:null;
  if(next===null)return;
  event.preventDefault();
  const tab=tabs[(next+tabs.length)%tabs.length];
  onChange(tab.id);
  requestAnimationFrame(()=>document.getElementById(`${idPrefix}-tab-${tab.id}`)?.focus());
 }
 return <div className="jira-tabs" role="tablist" aria-label="Áreas do Jira" onKeyDown={onKey}>
  {tabs.map(tab=><button type="button" role="tab" key={tab.id} id={`${idPrefix}-tab-${tab.id}`} aria-controls={`${idPrefix}-panel-${tab.id}`} aria-selected={value===tab.id} tabIndex={value===tab.id?0:-1} onClick={()=>onChange(tab.id)}>
   {tab.icon}<span>{tab.label}</span>{Boolean(tab.badge)&&<em className={`jira-tab-badge tone-${tab.badgeTone||'info'}`} aria-label={`${tab.badge} itens de atenção`}>{tab.badge}</em>}
  </button>)}
 </div>;
}

/** Interruptor com aparência de chave, mas um checkbox nativo por baixo (teclado e leitores de tela funcionam igual). */
export function JiraSwitch({checked,disabled,onChange,label,hint}:{checked:boolean;disabled?:boolean;onChange:(value:boolean)=>void;label:ReactNode;hint?:ReactNode}){
 return <label className="jira-switch"><input type="checkbox" role="switch" checked={checked} disabled={disabled} onChange={event=>onChange(event.target.checked)}/><i aria-hidden/><span><strong>{label}</strong>{hint&&<small>{hint}</small>}</span></label>;
}

export const siteHost=(site:string)=>site.replace(/^https?:\/\//,'').replace(/\/$/,'');

/** "há 5 min", "há 2 h", ou data e hora quando passa de um dia. */
export function relativeTime(value:string){
 if(!value)return 'ainda não';
 const diff=(Date.now()-new Date(value).getTime())/60000;
 if(Number.isNaN(diff))return 'ainda não';
 if(diff<1)return 'agora há pouco';
 if(diff<60)return `há ${Math.round(diff)} min`;
 if(diff<24*60)return `há ${Math.round(diff/60)} h`;
 return new Date(value).toLocaleString('pt-BR',{day:'2-digit',month:'2-digit',hour:'2-digit',minute:'2-digit'});
}
