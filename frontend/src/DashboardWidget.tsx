import { cloneElement, type ReactElement, type ComponentProps } from 'react';
import { GripVertical } from 'lucide-react';
import { useInterfacePreference } from './InterfacePreferences';
import { widgets } from './LayoutPreferences';
const groupOf = (name: string) => widgets.indexOf(name) < 6 ? 'indicators' : 'charts';

export default function DashboardWidget({name,children}:{name:string;children:ReactElement<ComponentProps<'section'>>}){
 const [hidden]=useInterfacePreference('dashboardHidden'),[order,setOrder]=useInterfacePreference('dashboardOrder');
 if(hidden.includes(name))return null;
 const ordered = [...order, ...widgets.filter(widget => !order.includes(widget))];
 const group = groupOf(name);
 const visible = ordered.filter(widget => groupOf(widget) === group && !hidden.includes(widget));
 const index = visible.indexOf(name);

 function move(source: string, target: string) {
  if (source === target || !visible.includes(source) || !visible.includes(target)) return;
  setOrder(current => {
   const next = [...current, ...widgets.filter(widget => !current.includes(widget))];
   const destination = next.indexOf(target);
   next.splice(next.indexOf(source), 1);
   next.splice(destination, 0, source);
   return next;
  });
 }

 return cloneElement(children, {
  className: `${children.props.className ?? ''} dashboard-widget`,
  style: {...children.props.style, order: ordered.indexOf(name)},
  children: <>
   <div className="dashboard-widget-controls">
   <button type="button" className="dashboard-grip"
    aria-label={`Reordenar ${name}. Use as setas para cima ou para baixo.`}
    title="Arraste para reordenar ou use as setas do teclado"
    onPointerDown={event => {
     if (event.button === 0) event.currentTarget.setPointerCapture(event.pointerId);
    }}
    onPointerUp={event => {
     if (!event.currentTarget.hasPointerCapture(event.pointerId)) return;
     const target = document.elementFromPoint(event.clientX, event.clientY)
      ?.closest('.dashboard-widget')?.querySelector<HTMLElement>('.dashboard-grip')?.dataset.widget;
     if (target) move(name, target);
    }}
    data-widget={name}
    onKeyDown={event => {
     if (event.key !== 'ArrowUp' && event.key !== 'ArrowDown') return;
     event.preventDefault();
     const target = visible[index + (event.key === 'ArrowUp' ? -1 : 1)];
     if (target) move(name, target);
    }}><GripVertical size={16}/></button>
   <button type="button" aria-label={`Subir ${name}`} title="Subir painel" disabled={index <= 0} onClick={() => move(name, visible[index - 1])}>↑</button>
   <button type="button" aria-label={`Descer ${name}`} title="Descer painel" disabled={index >= visible.length - 1} onClick={() => move(name, visible[index + 1])}>↓</button>
   </div>
   {children.props.children}
  </>,
 });
}
