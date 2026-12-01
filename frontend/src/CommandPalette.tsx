import { useMemo, useState, type KeyboardEvent, type ReactNode } from 'react';
import { CornerDownLeft, Search } from 'lucide-react';
import ModalFrame from './ModalFrame';

export type Command = { id: string; group: string; label: string; hint?: string; icon?: ReactNode; keywords?: string; run: () => void };

/** Lowercase and strip accents, so "revisao" finds "Revisão". */
export const normalize = (value: string) => value.normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();

/**
 * Every word of the query must appear in the label, hint or keywords.
 * Label matches come first; each group is capped so one long list does not bury the others.
 */
export function filterCommands(commands: Command[], query: string, perGroup = 6): Command[] {
  const words = normalize(query).split(/\s+/).filter(Boolean);
  const scored = commands.flatMap(command => {
    const label = normalize(command.label);
    const all = `${label} ${normalize(command.hint || '')} ${normalize(command.keywords || '')}`;
    if (!words.every(word => all.includes(word))) return [];
    const score = !words.length ? 0 : label.startsWith(words[0]) ? 0 : words.every(word => label.includes(word)) ? 1 : 2;
    return [{ command, score }];
  });
  const counts = new Map<string, number>();
  const groups = [...new Set(commands.map(command => command.group))];
  return scored
    .sort((a, b) => groups.indexOf(a.command.group) - groups.indexOf(b.command.group) || a.score - b.score)
    .filter(({ command }) => { const used = counts.get(command.group) || 0; counts.set(command.group, used + 1); return used < perGroup; })
    .map(({ command }) => command);
}

type Props = { commands: Command[]; onClose: () => void };

/** Ctrl+K quick search: pages, actions, tasks and projects in one list, driven by the keyboard. */
export default function CommandPalette({ commands, onClose }: Props) {
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const results = useMemo(() => filterCommands(commands, query), [commands, query]);
  const current = Math.min(active, Math.max(results.length - 1, 0));
  function choose(command?: Command) { if (!command) return; onClose(); command.run(); }
  function onKey(event: KeyboardEvent<HTMLInputElement>) {
    if (event.key === 'ArrowDown') { event.preventDefault(); setActive((current + 1) % Math.max(results.length, 1)); }
    else if (event.key === 'ArrowUp') { event.preventDefault(); setActive((current - 1 + results.length) % Math.max(results.length, 1)); }
    else if (event.key === 'Enter') { event.preventDefault(); choose(results[current]); }
  }
  let lastGroup = '';
  return <ModalFrame labelledBy="palette-title" onClose={onClose} className="palette-shell">
    <section className="command-palette">
      <h2 id="palette-title" className="sr-only">Busca rápida</h2>
      <label className="palette-input"><Search size={17} aria-hidden="true" />
        <input role="combobox" aria-expanded="true" aria-controls="palette-list" aria-activedescendant={results[current] ? `palette-${results[current].id}` : undefined} aria-label="Buscar páginas, ações, tarefas e projetos" placeholder="Ir para, criar ou encontrar…" value={query} autoComplete="off" onChange={event => { setQuery(event.target.value); setActive(0); }} onKeyDown={onKey} />
        <kbd>Esc</kbd>
      </label>
      <ul id="palette-list" role="listbox" aria-label="Resultados">
        {results.map((command, position) => {
          const heading = command.group !== lastGroup ? command.group : '';
          lastGroup = command.group;
          return <li key={command.id} role="presentation">
            {heading && <div className="palette-group" role="presentation">{heading}</div>}
            <div id={`palette-${command.id}`} role="option" aria-selected={position === current} className="palette-option" onMouseMove={() => setActive(position)} onMouseDown={event => event.preventDefault()} onClick={() => choose(command)}>
              <span className="palette-icon">{command.icon}</span>
              <span className="palette-label">{command.label}{command.hint && <small>{command.hint}</small>}</span>
              {position === current && <CornerDownLeft size={14} aria-hidden="true" />}
            </div>
          </li>;
        })}
        {!results.length && <li className="palette-empty" role="presentation">Nada encontrado para “{query}”.</li>}
      </ul>
      <footer className="palette-footer"><span><kbd>↑</kbd><kbd>↓</kbd> navegar</span><span><kbd>Enter</kbd> abrir</span></footer>
    </section>
  </ModalFrame>;
}
