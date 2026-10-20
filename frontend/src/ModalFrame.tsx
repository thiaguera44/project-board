import { useLayoutEffect, useRef, useState, type ReactNode } from 'react';

let openCount=0;
let previousOverflow='';

function formSnapshot(root: HTMLElement) {
  return JSON.stringify(Array.from(root.querySelectorAll<HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement>('input[name]:not([type=file]),select[name],textarea[name],textarea[data-draft],input[data-draft]')).map(field => [field.name, field.type === 'checkbox' || field.type === 'radio' ? (field as HTMLInputElement).checked : field.value]));
}

type Props = { children: ReactNode; labelledBy: string; onClose: () => void; busy?: boolean; dismissible?: boolean; guardChanges?: boolean; open?: boolean; className?: string };

export default function ModalFrame({children,labelledBy,onClose,busy=false,dismissible=true,guardChanges=false,open=true,className=''}:Props) {
  const dialog = useRef<HTMLDialogElement>(null);
  const initial = useRef('');
  const [confirming,setConfirming] = useState(false);
  useLayoutEffect(() => {
    if(!open)return;
    const element = dialog.current!;
    const previous = document.activeElement as HTMLElement | null;
    if(openCount++===0){previousOverflow=document.body.style.overflow;document.body.style.overflow='hidden';}
    initial.current = formSnapshot(element);
    element.showModal();
    (element.querySelector<HTMLElement>('input:not([type=hidden]):not([disabled]),select:not([disabled]),textarea:not([disabled])') || element.querySelector<HTMLElement>('button:not([disabled])'))?.focus();
    return () => {
      element.close();
      if(--openCount===0)document.body.style.overflow=previousOverflow;
      if(previous?.isConnected) previous.focus();
    };
  }, [open]);
  function requestClose() {
    if(busy || !dismissible) return;
    if(guardChanges && dialog.current && formSnapshot(dialog.current) !== initial.current) setConfirming(true);
    else onClose();
  }
  return <dialog ref={dialog} className={`modal-shell ${className}`} aria-labelledby={labelledBy} onCancel={event=>{event.preventDefault();event.stopPropagation();requestClose()}} onKeyDown={event=>{
    if(event.key!=='Tab'||(event.target as Element).closest('dialog')!==event.currentTarget)return;
    const controls=Array.from(event.currentTarget.querySelectorAll<HTMLElement>('button,input,select,textarea,summary,a[href],[tabindex]')).filter(element=>!element.matches(':disabled')&&element.tabIndex>=0&&element.getClientRects().length>0);
    const first=controls[0],last=controls[controls.length-1];
    if(!first){event.preventDefault();return;}
    if(event.shiftKey&&document.activeElement===first){event.preventDefault();last.focus();}
    else if(!event.shiftKey&&document.activeElement===last){event.preventDefault();first.focus();}
  }}>
    <div className="modal-backdrop" onClick={event=>{if(event.target===event.currentTarget)requestClose()}} onClickCapture={event=>{
      if((event.target as Element).closest('[data-close-modal]')) {event.preventDefault();event.stopPropagation();requestClose();}
    }}>{children}</div>
    {confirming && <ModalFrame labelledBy="discard-title" onClose={()=>setConfirming(false)}>
      <section className="modal"><h2 id="discard-title">Descartar alterações?</h2><p>Há alterações não salvas neste formulário.</p><div className="modal-actions"><button type="button" autoFocus onClick={()=>setConfirming(false)}>Continuar editando</button><button type="button" className="danger" onClick={onClose}>Descartar e fechar</button></div></section>
    </ModalFrame>}
  </dialog>;
}
