import '@testing-library/jest-dom/vitest';
import { afterEach,vi } from 'vitest';
import { cleanup } from '@testing-library/react';
// jsdom has no native dialog/layout engine. Only these browser primitives
// are supplied; the app's form state and focus handling run normally.
HTMLDialogElement.prototype.showModal=function(){this.setAttribute('open','');};
HTMLDialogElement.prototype.close=function(){this.removeAttribute('open');};
Object.defineProperty(HTMLElement.prototype,'getClientRects',{value(){return this.hidden?[]:[{width:100,height:30}];},configurable:true});
afterEach(()=>{cleanup();vi.useRealTimers();vi.unstubAllGlobals();});
