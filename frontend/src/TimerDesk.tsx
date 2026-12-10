import { useState } from 'react';
import { Clock3, PictureInPicture2 } from 'lucide-react';
import type { ActiveTimer, Task } from './types';
import TimerElapsed from './TimerElapsed';
import useTimerClock from './useTimerClock';

type Props = {
  /** Hours after which a running timer is flagged as possibly forgotten (0 = off). */
  reminderHours?: number;
  timers: ActiveTimer[];
  tasks: Task[];
  busy: boolean;
  onPause: (id: number) => void;
  onResume: (id: number) => void;
  onStop: (id: number) => void;
  onDiscard: (id: number) => void;
  onFloat: () => void;
};

export default function TimerDesk({ reminderHours = 3, timers, tasks, busy, onPause, onResume, onStop, onDiscard, onFloat }: Props) {
  const [expanded, setExpanded] = useState(false);
  const elapsed = useTimerClock(timers);
  const forgotten = (timer: ActiveTimer) => reminderHours > 0 && !timer.paused_at && elapsed(timer) >= reminderHours * 3600;
  // A possibly forgotten timer is shown first, even when the list is collapsed.
  const ordered = [...timers].sort((a, b) => Number(forgotten(b)) - Number(forgotten(a)));
  const shown = expanded ? ordered : ordered.slice(0, 1);
  return <section className="timer-desk" aria-label="Cronômetros">
    {shown.map(timer => <div className="timer-desk-row" key={timer.task_id}>
      <Clock3 size={16} aria-hidden="true"/>
      <strong>{timer.task_title || tasks.find(task => task.id === timer.task_id)?.title || 'Tarefa'}</strong>
      <TimerElapsed timer={timer}/>
      {timer.paused_at && <small>Pausado</small>}
      {forgotten(timer) && <small className="timer-reminder" role="status">Ligado há mais de {reminderHours} h. Ainda está nela?</small>}
      <button type="button" disabled={busy} onClick={() => (timer.paused_at ? onResume : onPause)(timer.task_id)}>
        {timer.paused_at ? 'Retomar' : 'Pausar'}
      </button>
      <button type="button" disabled={busy} onClick={() => onStop(timer.task_id)}>Parar e registrar</button>
      {expanded && <button type="button" disabled={busy} onClick={() => onDiscard(timer.task_id)}>Descartar</button>}
    </div>)}
    <div className="timer-desk-actions">
      {timers.length > 0 && <button type="button" aria-expanded={expanded} onClick={() => setExpanded(value => !value)}>
        {expanded ? 'Recolher' : timers.length > 1 ? `Ver ${timers.length} cronômetros` : 'Mais opções'}
      </button>}
      <button type="button" onClick={onFloat}><PictureInPicture2 size={14}/> Fixar na tela</button>
    </div>
  </section>;
}
