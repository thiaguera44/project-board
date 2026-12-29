"""Pinned timer bar controls for other programs on this computer; only the desktop app registers them."""
from typing import Protocol
from fastapi import APIRouter, HTTPException

router = APIRouter(prefix='/api/desktop')

class TimerBar(Protocol):
    def show_timer(self, background: str = '') -> bool: ...
    def close_timer(self) -> bool: ...
    def timer_is_open(self) -> bool: ...

_timer_bar: TimerBar | None = None

def register_timer_bar(timer_bar: TimerBar | None) -> None:
    global _timer_bar
    _timer_bar = timer_bar

def timer_bar() -> TimerBar:
    if _timer_bar is None: raise HTTPException(404,'O cronômetro fixo só existe no aplicativo desktop do João RunIt.')
    return _timer_bar

# Plain functions on purpose: FastAPI runs them in a worker thread, so waiting for the window never blocks the API.
@router.get('/timer-window')
def timer_window_state(): return {'open':timer_bar().timer_is_open()}

@router.post('/timer-window')
def open_timer_window():
    bar=timer_bar()
    try: bar.show_timer()
    except Exception as error: raise HTTPException(503,'Não foi possível abrir o cronômetro fixo.') from error
    return {'ok':True}

@router.delete('/timer-window')
def close_timer_window():
    bar=timer_bar()
    try: bar.close_timer()
    except Exception as error: raise HTTPException(503,'Não foi possível fechar o cronômetro fixo.') from error
    return {'ok':True}
