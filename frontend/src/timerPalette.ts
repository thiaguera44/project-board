/** Colors shared with the pinned timer bar (public/timer.html), which runs in its own window. */
export const TIMER_PALETTE_KEY = 'joao-runit:timer-palette';

export type TimerPalette = {
  mode: 'light' | 'dark';
  surface: string;
  subtle: string;
  foreground: string;
  muted: string;
  border: string;
  primary: string;
  primaryForeground: string;
  soft: string;
  danger: string;
};

/** Reads the resolved theme colors from the app root, so the bar matches the theme, mode and visual style. */
export function readTimerPalette(app: Element, mode: 'light' | 'dark'): TimerPalette {
  const css = getComputedStyle(app);
  const read = (name: string) => css.getPropertyValue(name).trim();
  return {
    mode,
    surface: read('--surface'),
    subtle: read('--surface-subtle'),
    foreground: read('--foreground'),
    muted: read('--muted'),
    border: read('--border'),
    primary: read('--primary'),
    primaryForeground: read('--primary-foreground'),
    soft: read('--soft-accent'),
    danger: read('--danger'),
  };
}

/** Same origin as the bar: it reads this on load and follows changes through the storage event. */
export function publishTimerPalette(palette: TimerPalette) {
  try { localStorage.setItem(TIMER_PALETTE_KEY, JSON.stringify(palette)); } catch { /* storage unavailable */ }
}
