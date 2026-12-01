import { useEffect, useRef, type Dispatch, type SetStateAction } from 'react';
import { apiRequest } from './api';
import type { ActiveTimer, Board } from './types';

/**
 * Keeps the timers in step with the floating timer window and other tabs.
 *
 * - Polls only while the window is visible (no requests while minimized).
 * - Uses a ref for the current timers, so the interval is not recreated on
 *   every timer change.
 * - Reloads the whole board only when a timer disappeared (it became hours).
 */
export default function useTimerSync(board:Board,setBoard:Dispatch<SetStateAction<Board>>,paused:boolean,intervalMs=2500){
 const timers=useRef(board.active_timers);
 timers.current=board.active_timers;
 useEffect(()=>{
  if(paused)return;
  let active=true,polling=false;
  async function sync(){
   if(polling||(typeof document!=='undefined'&&document.visibilityState==='hidden'))return;
   polling=true;
   try{
    const next:ActiveTimer[]=await apiRequest('/timers');
    if(!active||!Array.isArray(next))return;
    const current=timers.current;
    if(current.some(timer=>!next.some(item=>item.task_id===timer.task_id))){
     const fresh:Board=await apiRequest('/board');
     if(active)setBoard(fresh);
    }else if(JSON.stringify(next)!==JSON.stringify(current)){
     setBoard(previous=>({...previous,active_timers:next}));
    }
   }catch{/* The next poll retries. */}
   finally{polling=false}
  }
  const interval=window.setInterval(()=>void sync(),intervalMs);
  const onVisible=()=>{if(document.visibilityState==='visible')void sync()};
  window.addEventListener('focus',sync);
  document.addEventListener('visibilitychange',onVisible);
  return()=>{active=false;window.clearInterval(interval);window.removeEventListener('focus',sync);document.removeEventListener('visibilitychange',onVisible)};
 },[paused,setBoard,intervalMs]);
}
