import { createContext, useContext, useEffect, useRef, useState, type ReactNode, type SetStateAction } from 'react';
import type { SavedFilter } from './taskFilters';
import { apiRequest } from './api';

export type Preferences = { navGroups:Record<string,boolean>;favorites:string[];cardFields:Record<string,boolean>;cardMode:'compact'|'detailed';density:'compact'|'comfortable';visualStyle:'tech'|'classic';dashboardHidden:string[];dashboardOrder:string[]; assigneeFilter:string; specialFilter:string; savedFilters:SavedFilter[]; page:string; collapsed:boolean; query:string; project:string; priority:string; status:string; labelFilter:string; calendarView:'month'|'week'; sections:Record<string,boolean>; lastSeenVersion:string; dismissedUpdate:string };
const defaults:Preferences = {navGroups:{},favorites:[],cardFields:{assignee:true,due:true,estimate:false,labels:true,integrations:true,checklist:true,comments:true},cardMode:'detailed',density:'comfortable',visualStyle:'tech',dashboardHidden:[],dashboardOrder:[],assigneeFilter:'',specialFilter:'',savedFilters:[],page:'Hoje',collapsed:false,query:'',project:'',priority:'',status:'',labelFilter:'',calendarView:'month',sections:{},lastSeenVersion:'',dismissedUpdate:''};
const Context = createContext<{values:Preferences;set:<K extends keyof Preferences>(key:K,value:SetStateAction<Preferences[K]>)=>void}>({values:defaults,set:()=>{}});

export function InterfacePreferencesProvider({children}:{children:ReactNode}) {
  const [values,setValues] = useState(defaults);
  const [loaded,setLoaded] = useState(false);
  const [error,setError] = useState('');
  const dirty = useRef(false);
  const pending = useRef<Preferences|null>(null);
  const saving = useRef(false);
  useEffect(()=>{
    let active=true;
    apiRequest('/preferences').then(result=>{if(active)setValues({...defaults,...result,cardFields:{...defaults.cardFields,...result.cardFields}})}).catch(()=>{if(active)setError('Não foi possível carregar suas preferências.')}).finally(()=>{if(active)setLoaded(true)});
    return()=>{active=false};
  },[]);
  async function savePending() {
    if(saving.current)return;
    saving.current=true;
    while(pending.current) {
      const next=pending.current;pending.current=null;
      try {await apiRequest('/preferences','PUT',next);setError('')}
      catch {setError('Não foi possível salvar suas preferências. Faça uma nova alteração para tentar novamente.');}
    }
    saving.current=false;
  }
  useEffect(()=>{
    if(!loaded||!dirty.current)return;
    pending.current=values;
    const timer=window.setTimeout(()=>{void savePending()},300);
    const flush=()=>{if(pending.current)void fetch('/api/preferences',{method:'PUT',headers:{'Content-Type':'application/json'},body:JSON.stringify(pending.current),keepalive:true})};
    window.addEventListener('pagehide',flush);
    return()=>{window.clearTimeout(timer);window.removeEventListener('pagehide',flush)};
  },[values,loaded]);
  function set<K extends keyof Preferences>(key:K,value:SetStateAction<Preferences[K]>) {
    dirty.current=true;
    setValues(previous=>({...previous,[key]:typeof value==='function'?(value as (previous:Preferences[K])=>Preferences[K])(previous[key]):value}));
  }
  return <Context.Provider value={{values,set}}>{loaded?children:<p role="status">Carregando seu espaço de trabalho…</p>}{error&&<div className="preference-notice" role="status">{error}<button type="button" aria-label="Fechar aviso de preferências" onClick={()=>setError('')}>×</button></div>}</Context.Provider>;
}

export function useInterfacePreference<K extends keyof Preferences>(key:K):[Preferences[K],(value:SetStateAction<Preferences[K]>)=>void] {
  const {values,set}=useContext(Context);
  return [values[key],value=>set(key,value)];
}
