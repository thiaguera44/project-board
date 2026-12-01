import { clockTime } from './boardConfig';
import type { ActiveTimer } from './types';
import useTimerClock from './useTimerClock';

export default function TimerElapsed({ timer }: { timer: ActiveTimer }) {
  const elapsed = useTimerClock([timer]);
  return <span className="timer-elapsed">{clockTime(elapsed(timer))}</span>;
}
