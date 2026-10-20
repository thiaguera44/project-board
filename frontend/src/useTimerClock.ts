import { useEffect, useState } from 'react';
import type { ActiveTimer } from './types';

export default function useTimerClock(timers:ActiveTimer[]){
 const [now,setNow]=useState(Date.now());
 const running=timers.some(timer=>!timer.paused_at);
 useEffect(()=>{
  setNow(Date.now());
  if(!running)return;
  const interval=window.setInterval(()=>setNow(Date.now()),1000);
  return()=>window.clearInterval(interval);
 },[running]);
 return (timer:ActiveTimer)=>Math.max(0,Math.floor(timer.elapsed_seconds+(timer.paused_at?0:Math.max(0,(now-new Date(timer.started_at).getTime())/1000))));
}
