import { useEffect } from 'react';

export default function SpatialAmbience() {
  useEffect(() => {
    const surface = document.querySelector<HTMLElement>('.app');
    const finePointer = window.matchMedia('(hover: hover) and (pointer: fine)');
    const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
    if (!surface || !finePointer.matches || reducedMotion.matches) return;

    let frame = 0;
    let targetX = window.innerWidth * 0.62;
    let targetY = window.innerHeight * 0.18;
    let currentX = targetX;
    let currentY = targetY;

    const render = () => {
      currentX += (targetX - currentX) * 0.12;
      currentY += (targetY - currentY) * 0.12;
      surface.style.setProperty('--spot-x', `${currentX}px`);
      surface.style.setProperty('--spot-y', `${currentY}px`);
      if (Math.abs(targetX - currentX) > 0.2 || Math.abs(targetY - currentY) > 0.2) {
        frame = requestAnimationFrame(render);
      } else {
        frame = 0;
      }
    };

    const move = (event: PointerEvent) => {
      targetX = event.clientX;
      targetY = event.clientY;
      if (!frame) frame = requestAnimationFrame(render);
    };
    const reset = () => {
      targetX = window.innerWidth * 0.62;
      targetY = window.innerHeight * 0.18;
      if (!frame) frame = requestAnimationFrame(render);
    };

    window.addEventListener('pointermove', move, { passive: true });
    document.documentElement.addEventListener('mouseleave', reset);
    return () => {
      window.removeEventListener('pointermove', move);
      document.documentElement.removeEventListener('mouseleave', reset);
      if (frame) cancelAnimationFrame(frame);
    };
  }, []);

  return null;
}
