"""Launch João RunIt (formerly Project Board) as a local Windows desktop application."""

import os
import re
import base64
import json
from datetime import date
from html import escape
from pathlib import Path
import subprocess
import sys
from threading import Event, Lock, Thread, Timer
import time
from urllib.request import urlopen

import uvicorn
import webview
from updater import APP_VERSION, check_latest_release, download_executable, version_tuple


def show_windows_notification(title: str, message: str) -> bool:
    xml = (f'<toast><visual><binding template="ToastGeneric"><text>João RunIt · {escape(title)}</text>'
           f'<text>{escape(message)}</text></binding></visual></toast>')
    xml_base64 = base64.b64encode(xml.encode('utf-8')).decode('ascii')
    script = f"""
[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null
[Windows.Data.Xml.Dom.XmlDocument, Windows.Data.Xml.Dom.XmlDocument, ContentType = WindowsRuntime] > $null
$content = [Text.Encoding]::UTF8.GetString([Convert]::FromBase64String('{xml_base64}'))
$document = [Windows.Data.Xml.Dom.XmlDocument]::new()
$document.LoadXml($content)
$toast = [Windows.UI.Notifications.ToastNotification]::new($document)
[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('Microsoft.WindowsPowerShell').Show($toast)
"""
    encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
    try:
        completed = subprocess.run(
            ['powershell.exe', '-NoProfile', '-NonInteractive', '-EncodedCommand', encoded],
            capture_output=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0), timeout=10,
        )
        return completed.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def notification_worker(base_url: str, data_dir: Path, stop: Event) -> None:
    from app.notifications import mark_notified, notification_events

    state_path = data_dir / 'notification_state.json'
    try:
        state = json.loads(state_path.read_text(encoding='utf-8')) if state_path.is_file() else {}
    except (OSError, ValueError, TypeError):
        state = {}
    while not stop.is_set():
        try:
            with urlopen(f'{base_url}/api/settings', timeout=5) as response:
                settings = json.load(response)
            with urlopen(f'{base_url}/api/board', timeout=5) as response:
                board = json.load(response)
            events, state = notification_events(board, state, date.today(), reminder_hours=int(settings.get('timer_reminder_hours', 3)))
            if settings.get('notifications_enabled', True):
                for event in events:
                    if show_windows_notification(event['title'], event['message']):
                        mark_notified(state, event['key'])
            state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding='utf-8')
        except (OSError, ValueError, TypeError):
            pass
        stop.wait(60)


TIMER_BAR_SIZE = (520, 48)


class TimerBarApi:
    """Calls from the timer bar page. Attributes starting with _ stay hidden from JavaScript."""

    def __init__(self, owner: 'DesktopApi') -> None:
        self._owner = owner

    def fit_height(self, height: int, grow_up: bool = False) -> bool:
        return self._owner.fit_timer(height, grow_up)

    def open_app(self) -> bool:
        return self._owner.open_main_window()

    def place(self, x: int, y: int) -> bool:
        return self._owner.place_timer(x, y)

    def close_bar(self) -> bool:
        return self._owner.close_timer()


def timer_bar_position(saved: dict, screens: list) -> tuple[int, int] | None:
    """Saved position when it is still on a connected screen; otherwise None (the page places the bar)."""
    width, height = TIMER_BAR_SIZE
    x, y = saved.get('x'), saved.get('y')
    if isinstance(x, int) and isinstance(y, int):
        for screen in screens:
            if screen.x <= x <= screen.x + screen.width - 80 and screen.y <= y <= screen.y + screen.height - height:
                return x, y
    return None


def round_corners(window) -> None:
    """Windows 11 rounded corners for the frameless bar (ignored on older Windows)."""
    try:
        import ctypes
        hwnd = window.native.Handle.ToInt32()
        preference = ctypes.c_int(2)  # DWMWCP_ROUND
        ctypes.windll.dwmapi.DwmSetWindowAttribute(hwnd, 33, ctypes.byref(preference), ctypes.sizeof(preference))
    except Exception:
        pass


class DesktopApi:
    def __init__(self, base_url: str, data_dir: Path | None = None) -> None:
        self.base_url = base_url
        self.attachments_dir = (data_dir or Path.cwd()) / 'attachments'
        self._position_file = (data_dir or Path.cwd()) / 'timer-position.json'
        self._timer_window = None
        self._timer_lock = Lock()  # the page and the local API may ask for the bar at the same time
        self._timer_background = ''
        self._timer_placed = False
        self._save_position = None

    def show_timer(self, background: str = '') -> bool:
        """Opens the compact timer bar that stays on top of the other windows.

        background is the app surface color, so the window does not flash another color while loading.
        Without it (a request from the local API) the last color the page sent is used.
        """
        with self._timer_lock:
            return self._show_timer(background)

    def _show_timer(self, background: str) -> bool:
        if re.fullmatch(r'#[0-9a-fA-F]{6}', background or ''):
            self._timer_background = background
        if self._timer_window is not None:
            self._timer_window.show()
            self._timer_window.restore()
            return True
        try:
            saved = json.loads(self._position_file.read_text(encoding='utf-8'))
        except (OSError, ValueError):
            saved = {}
        try:
            screens = webview.screens
        except Exception:
            screens = []
        position = timer_bar_position(saved if isinstance(saved, dict) else {}, screens)
        self._timer_placed = position is not None
        x, y = position if position else (None, None)
        width, height = TIMER_BAR_SIZE
        window = webview.create_window(
            'Cronômetro · João RunIt', f'{self.base_url}/timer', js_api=TimerBarApi(self),
            width=width, height=height, x=x, y=y, min_size=(320, 40), resizable=False,
            frameless=True, easy_drag=False, shadow=True, on_top=True,
            background_color=self._timer_background or '#ffffff',
        )
        self._timer_window = window
        window.events.shown += lambda *args: round_corners(window)
        window.events.moved += self._timer_moved
        window.events.closed += lambda *args: self._timer_closed(window)
        return True

    def _timer_closed(self, window) -> None:
        # A late event from an old bar must not forget the one opened after it.
        if self._timer_window is window:
            self._timer_window = None

    def timer_is_open(self) -> bool:
        return self._timer_window is not None

    def _timer_moved(self, *args) -> None:
        # Moving fires many events while dragging: save once it settles.
        if len(args) < 2:
            return
        position = {'x': int(args[0]), 'y': int(args[1])}
        if self._save_position is not None:
            self._save_position.cancel()

        def save() -> None:
            try:
                self._position_file.write_text(json.dumps(position), encoding='utf-8')
            except OSError:
                pass

        self._save_position = Timer(0.6, save)
        self._save_position.daemon = True
        self._save_position.start()

    def fit_timer(self, height: int, grow_up: bool = False) -> bool:
        """Grows the window for the timer list; near the bottom of the screen it grows upward."""
        window = self._timer_window
        if window is None:
            return False
        from webview.window import FixPoint
        anchor = (FixPoint.SOUTH if grow_up else FixPoint.NORTH) | FixPoint.WEST
        try:
            window.resize(TIMER_BAR_SIZE[0], max(TIMER_BAR_SIZE[1], min(int(height), 600)), anchor)
        except (TypeError, ValueError):
            return False
        return True

    def place_timer(self, x: int, y: int) -> bool:
        """First opening without a saved position: the page sends the corner of its own screen."""
        window = self._timer_window
        if window is None or self._timer_placed:
            return False
        self._timer_placed = True
        try:
            window.move(int(x), int(y))
        except (TypeError, ValueError):
            return False
        return True

    def open_main_window(self) -> bool:
        main = webview.windows[0] if webview.windows else None
        if main is None:
            return False
        main.show()
        main.restore()
        return True

    def close_timer(self) -> bool:
        with self._timer_lock:
            window = self._timer_window
            if window is not None:
                window.destroy()
                self._timer_closed(window)
        return True

    def check_update(self) -> dict:
        try:
            return {'status': 'ok', 'installed': installed_copy(), **check_latest_release(APP_VERSION, installed_copy())}
        except Exception:
            return {'status': 'error', 'current_version': APP_VERSION, 'message': 'Não foi possível consultar novas versões agora.'}

    def install_update(self, asset_url: str, version: str, digest: str = '') -> dict:
        if not getattr(sys, 'frozen', False):
            return {'status': 'error', 'message': 'A instalação automática está disponível no executável publicado.'}
        version_tuple(version)
        updates_dir = self.attachments_dir.parent / 'updates'
        if installed_copy():
            # Installed copy: run the new setup silently once this window closes; setup reopens the app.
            downloaded = download_executable(asset_url, updates_dir / f'JoaoRunIt-Setup-{version}.exe', digest)
            script = f"""
$processId = {os.getpid()}
$setup = '{str(downloaded).replace("'", "''")}'
Wait-Process -Id $processId -ErrorAction SilentlyContinue
Start-Process -FilePath $setup -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES', '/NORESTART'
"""
        else:
            downloaded = download_executable(asset_url, updates_dir / f'JoaoRunIt-{version}.exe', digest)
            current = Path(sys.executable).resolve()
            script = f"""
$processId = {os.getpid()}
$source = '{str(downloaded).replace("'", "''")}'
$target = '{str(current).replace("'", "''")}'
Wait-Process -Id $processId -ErrorAction SilentlyContinue
$backup = $target + '.anterior'
Remove-Item -LiteralPath $backup -Force -ErrorAction SilentlyContinue
Move-Item -LiteralPath $target -Destination $backup -Force
Move-Item -LiteralPath $source -Destination $target -Force
Start-Process -FilePath $target
"""
        encoded = base64.b64encode(script.encode('utf-16-le')).decode('ascii')
        subprocess.Popen(['powershell.exe', '-NoProfile', '-NonInteractive', '-WindowStyle', 'Hidden', '-EncodedCommand', encoded], creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
        def close_after_response():
            time.sleep(1)
            if webview.windows:
                webview.windows[0].destroy()
        Thread(target=close_after_response, daemon=True).start()
        return {'status': 'installing'}

    def save_csv(self, filename: str, content: str) -> bool:
        safe_name = ''.join(character for character in filename if character not in '<>:"/\\|?*').strip() or 'relatorio.csv'
        if not safe_name.lower().endswith('.csv'):
            safe_name += '.csv'
        selected = webview.windows[0].create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=safe_name,
            file_types=('Arquivo CSV (*.csv)',),
        )
        if not selected:
            return False
        Path(selected[0]).write_text(content, encoding='utf-8-sig')
        return True

    def save_pdf(self, filename: str, content: str) -> bool:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4, landscape
        from reportlab.lib.styles import getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

        safe_name = ''.join(character for character in filename if character not in '<>:"/\\|?*').strip() or 'relatorio.pdf'
        if not safe_name.lower().endswith('.pdf'):
            safe_name += '.pdf'
        selected = webview.windows[0].create_file_dialog(webview.FileDialog.SAVE, save_filename=safe_name, file_types=('Arquivo PDF (*.pdf)',))
        if not selected:
            return False
        data = json.loads(content)
        styles = getSampleStyleSheet()
        document = SimpleDocTemplate(str(selected[0]), pagesize=landscape(A4), rightMargin=14*mm, leftMargin=14*mm, topMargin=12*mm, bottomMargin=12*mm)
        story = [Paragraph(escape(str(data.get('title', 'Relatório'))), styles['Title']), Paragraph(f"Gerado em {escape(str(data.get('generated_at', '')))}", styles['Normal']), Spacer(1, 4*mm)]
        filters = data.get('filters', {})
        story.extend([Paragraph(f"<b>Período:</b> {escape(str(filters.get('period', '')))} &nbsp;&nbsp; <b>Projeto:</b> {escape(str(filters.get('project', '')))}", styles['Normal']), Spacer(1, 5*mm)])

        def add_table(title, headers, rows, widths=None):
            story.extend([Paragraph(escape(title), styles['Heading2']), Spacer(1, 1.5*mm)])
            if not rows:
                story.extend([Paragraph('Nenhum registro encontrado.', styles['Normal']), Spacer(1, 4*mm)])
                return
            values = [[Paragraph(f'<b>{escape(str(cell))}</b>', styles['BodyText']) for cell in headers]]
            values += [[Paragraph(escape(str(cell)), styles['BodyText']) for cell in row] for row in rows]
            table = Table(values, colWidths=widths, repeatRows=1, hAlign='LEFT')
            table.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#6f4d42')),('TEXTCOLOR',(0,0),(-1,0),colors.white),('GRID',(0,0),(-1,-1),.35,colors.HexColor('#d7dfe4')),('VALIGN',(0,0),(-1,-1),'TOP'),('LEFTPADDING',(0,0),(-1,-1),6),('RIGHTPADDING',(0,0),(-1,-1),6),('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),('ROWBACKGROUNDS',(0,1),(-1,-1),[colors.white,colors.HexColor('#f6f7f8')])]))
            story.extend([table, Spacer(1, 5*mm)])

        add_table('Resumo', ['Indicador', 'Valor'], data.get('summary', []), [75*mm, 45*mm])
        add_table('Estimado x realizado', ['Tarefa', 'Projeto', 'Estimado', 'Realizado', 'Diferença'], data.get('comparisons', []), [70*mm, 55*mm, 30*mm, 30*mm, 30*mm])
        add_table('Tarefas atrasadas', ['Tarefa', 'Projeto', 'Prazo', 'Dias'], data.get('overdue', []), [85*mm, 65*mm, 35*mm, 25*mm])
        add_table('Produtividade diária', ['Data', 'Tempo realizado'], data.get('productivity', []), [60*mm, 60*mm])
        add_table('Lançamentos de horas', ['Data', 'Projeto', 'Tarefa', 'Observação', 'Horas'], data.get('entries', []), [28*mm, 45*mm, 55*mm, 75*mm, 25*mm])
        document.build(story)
        return True

    def save_backup(self, filename: str, content: str) -> bool:
        safe_name = ''.join(character for character in filename if character not in '<>:"/\\|?*').strip() or 'project-board-backup.json'
        if not safe_name.lower().endswith('.json'):
            safe_name += '.json'
        selected = webview.windows[0].create_file_dialog(
            webview.FileDialog.SAVE,
            save_filename=safe_name,
            file_types=('Backup do João RunIt (*.json)',),
        )
        if not selected:
            return False
        Path(selected[0]).write_text(content, encoding='utf-8')
        return True

    def load_backup(self) -> str | None:
        selected = webview.windows[0].create_file_dialog(
            webview.FileDialog.OPEN,
            allow_multiple=False,
            file_types=('Backup do João RunIt (*.json)',),
        )
        if not selected:
            return None
        path = Path(selected[0])
        if path.stat().st_size > 200 * 1024 * 1024:
            raise ValueError('O arquivo de backup ultrapassa o limite de 200 MB.')
        return path.read_text(encoding='utf-8-sig')

    def open_attachment(self, stored_name: str) -> bool:
        if stored_name != Path(stored_name).name:
            return False
        path = self.attachments_dir / stored_name
        if not path.is_file():
            return False
        os.startfile(path)
        return True


def installed_copy() -> bool:
    """True when running from a copy made by the setup program (it leaves its uninstaller next to the app)."""
    return bool(getattr(sys, 'frozen', False)) and (Path(sys.executable).resolve().parent / 'unins000.exe').exists()


def main() -> None:
    app_data = Path(os.environ.get('LOCALAPPDATA', Path.home() / 'AppData' / 'Local'))
    # The data folder keeps its original name so existing installs keep their database after the rename.
    data_dir = app_data / 'Project Board'
    data_dir.mkdir(parents=True, exist_ok=True)
    os.environ['PROJECT_BOARD_DATA_DIR'] = str(data_dir)
    os.environ['PROJECT_BOARD_DESKTOP'] = '1'

    # Keep the backend importable both from the repository and a PyInstaller bundle.
    root = Path(getattr(sys, '_MEIPASS', Path(__file__).resolve().parent))
    sys.path.insert(0, str(root / 'backend'))
    from app.main import app
    from app.routers.desktop_window import register_timer_bar

    config = uvicorn.Config(app, host='127.0.0.1', port=0, log_level='warning', access_log=False)
    server = uvicorn.Server(config)
    thread = Thread(target=server.run, daemon=True)
    thread.start()
    for _ in range(100):
        if server.started and server.servers:
            break
        if not thread.is_alive():
            raise RuntimeError('Não foi possível iniciar a API local.')
        time.sleep(0.1)
    else:
        raise RuntimeError('A API local demorou demais para iniciar.')

    port = server.servers[0].sockets[0].getsockname()[1]
    base_url = f'http://127.0.0.1:{port}'
    notification_stop = Event()
    notification_thread = Thread(target=notification_worker, args=(base_url, data_dir, notification_stop), daemon=True)
    notification_thread.start()
    try:
        api = DesktopApi(base_url, data_dir)
        main_window = webview.create_window('João RunIt', f'{base_url}/', width=1280, height=800, min_size=(900, 600), js_api=api)
        # Only after the main window is up: the bar is a child window and needs its GUI loop.
        main_window.events.shown += lambda *args: register_timer_bar(api)
        webview.start()
    finally:
        register_timer_bar(None)
        notification_stop.set()
        notification_thread.join(timeout=2)
        server.should_exit = True
        thread.join(timeout=5)


if __name__ == '__main__':
    main()
