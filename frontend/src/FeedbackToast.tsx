import { useEffect,useState } from 'react';
import { X } from 'lucide-react';
export default function FeedbackToast(){
 const [message,setMessage]=useState('');
 useEffect(()=>{let timer:ReturnType<typeof setTimeout>;const show=(event:Event)=>{clearTimeout(timer);setMessage((event as CustomEvent<string>).detail);timer=setTimeout(()=>setMessage(''),5000)};window.addEventListener('workspace-feedback',show);return()=>{clearTimeout(timer);window.removeEventListener('workspace-feedback',show)}},[]);
 if(!message)return null;
 return <div className="feedback-toast" role="status"><span>{message}</span><button type="button" aria-label="Fechar confirmação" onClick={()=>setMessage('')}><X size={14}/></button></div>;
}
