import customtkinter as ctk
from flask import Flask, request
from werkzeug.serving import make_server
import threading, subprocess, webbrowser, pyautogui, ctypes, json, queue, socket, secrets, hmac, time, shutil, os
from pathlib import Path
from datetime import datetime

ROOT = Path(os.environ.get('LOCALAPPDATA', str(Path.home()))) / 'MacroLink'
ROOT.mkdir(parents=True, exist_ok=True)
CONFIG = ROOT / 'config.json'
KEYFILE = ROOT / 'key.txt'
if not KEYFILE.exists():
    KEYFILE.write_text(secrets.token_hex(24), encoding='utf-8')
KEY = KEYFILE.read_text(encoding='utf-8').strip()
DEFAULTS = dict(zip('1234', ['Calculator','Google','VS Code','MATLAB']))
ACTIONS = ['Calculator','Google','VS Code','MATLAB','Notepad','Volume Up','Volume Down','Mute','Copy','Paste','Lock PC']
logs = queue.Queue()
lock = threading.Lock()
action_lock = threading.Lock()
last_seen = 0.0
server = None

def load_config():
    result = DEFAULTS.copy()
    # Import previous configuration on first launch if present.
    path = CONFIG if CONFIG.exists() else Path.cwd() / 'config.json'
    try:
        saved = json.loads(path.read_text(encoding='utf-8'))
        for k in result:
            if saved.get(k) in ACTIONS: result[k] = saved[k]
    except (OSError, ValueError, AttributeError): pass
    return result

config = load_config()

def log(msg): logs.put(f'[{datetime.now():%H:%M:%S}] {msg}')

def get_ip():
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(('192.0.2.1', 80))
            return s.getsockname()[0]
    except OSError: return 'Check ipconfig'

def execute(action):
    with action_lock:
        if action in ('Calculator','Notepad'):
            subprocess.Popen(['calc.exe' if action == 'Calculator' else 'notepad.exe'])
        elif action == 'Google': webbrowser.open('https://www.google.com')
        elif action in ('VS Code','MATLAB'):
            name = 'code' if action == 'VS Code' else 'matlab'
            path = shutil.which(name)
            if not path: raise RuntimeError(f'{name} not found in PATH')
            subprocess.Popen([path], shell=path.lower().endswith(('.cmd','.bat')))
        elif action in ('Volume Up','Volume Down','Mute'):
            pyautogui.press({'Volume Up':'volumeup','Volume Down':'volumedown','Mute':'volumemute'}[action])
        elif action in ('Copy','Paste'): pyautogui.hotkey('ctrl','c' if action == 'Copy' else 'v')
        elif action == 'Lock PC':
            if not ctypes.windll.user32.LockWorkStation(): raise RuntimeError('Lock failed')
        else: raise ValueError('Unknown action')

api = Flask(__name__)
@api.before_request
def authenticate():
    supplied = request.headers.get('X-MacroLink-Key','')
    if not hmac.compare_digest(supplied.encode('utf-8'), KEY.encode('utf-8')): return 'Unauthorized', 401

@api.post('/heartbeat')
def heartbeat():
    global last_seen
    with lock: last_seen = time.monotonic()
    return 'OK', 200

@api.post('/button')
def button():
    global last_seen
    bid = request.form.get('button')
    with lock:
        last_seen = time.monotonic()
        action = config.get(bid)
    if action not in ACTIONS: return 'Unknown Button', 400
    try:
        execute(action)
        log(f'Button {bid}: {action}')
        return action, 200
    except Exception as e:
        log(f'ERROR: {e}')
        return 'Execution Failed', 500

ctk.set_appearance_mode('dark')
ctk.set_default_color_theme('blue')
app = ctk.CTk()
app.title('MacroLink V1.1')
app.geometry('650x760')
app.minsize(560, 650)
ctk.CTkLabel(app,text='MacroLink V1.1',font=('Arial',32,'bold')).pack(pady=(18,0))
ctk.CTkLabel(app,text='Wireless PC Controller').pack()
status = ctk.CTkLabel(app,text='Server stopped',text_color='#F87171'); status.pack(pady=(12,0))
peer = ctk.CTkLabel(app,text='ESP32: Offline',text_color='#F87171'); peer.pack()
ctk.CTkLabel(app,text=f'Server: {get_ip()}:5000').pack()

def copy_key():
    app.clipboard_clear(); app.clipboard_append(KEY); log('Pairing key copied')
ctk.CTkButton(app,text='Copy pairing key',command=copy_key).pack(pady=8)
menus = []

def test(i):
    action = menus[i].get()
    def work():
        try: execute(action); log(f'TEST: {action}')
        except Exception as e: log(f'ERROR: {e}')
    threading.Thread(target=work,daemon=True).start()

for i in range(4):
    row = ctk.CTkFrame(app); row.pack(fill='x',padx=24,pady=5)
    ctk.CTkLabel(row,text=f'B{i+1} / GPIO { [25,26,27,32][i] }').pack(side='left',padx=12,pady=12)
    menu = ctk.CTkOptionMenu(row,values=ACTIONS,width=180); menu.set(config[str(i+1)]); menu.pack(side='left',padx=8); menus.append(menu)
    ctk.CTkButton(row,text='Test',width=65,command=lambda i=i:test(i)).pack(side='right',padx=10)

def save():
    global config
    data = {str(i+1): m.get() for i,m in enumerate(menus)}
    try:
        temp = CONFIG.with_suffix('.tmp'); temp.write_text(json.dumps(data,indent=2),encoding='utf-8'); temp.replace(CONFIG)
        with lock: config = data
        log('Configuration saved')
    except OSError as e: log(f'Save failed: {e}')
ctk.CTkButton(app,text='Save Configuration',command=save).pack(fill='x',padx=24,pady=10)

def start():
    global server
    if server is not None: return
    try:
        server = make_server('0.0.0.0',5000,api,threaded=True)
        threading.Thread(target=server.serve_forever,daemon=True).start()
        status.configure(text='Server running',text_color='#4ADE80'); toggle.configure(text='Stop Server'); log('Server started')
    except (Exception,SystemExit) as e:
        server = None; log(f'Cannot start server: {e}')

def stop():
    global server,last_seen
    if server is not None:
        server.shutdown(); server.server_close(); server = None
    with lock: last_seen = 0.0
    status.configure(text='Server stopped',text_color='#F87171'); toggle.configure(text='Start Server'); log('Server stopped')

toggle = ctk.CTkButton(app,text='Start Server',command=lambda: stop() if server else start()); toggle.pack(fill='x',padx=24)
ctk.CTkLabel(app,text='Activity Log',font=('Arial',16,'bold')).pack(pady=(10,0))
logbox = ctk.CTkTextbox(app,height=110); logbox.pack(fill='both',expand=True,padx=24,pady=5)
ctk.CTkButton(app,text='Clear Log',width=100,command=lambda:logbox.delete('1.0','end')).pack(pady=4)
ctk.CTkLabel(app,text='Developed by Eng.Turki07',text_color='gray').pack(pady=5)

def update():
    with lock: online = server is not None and last_seen > 0 and time.monotonic()-last_seen < 12
    peer.configure(text='ESP32: Online' if online else 'ESP32: Offline',text_color='#4ADE80' if online else '#F87171')
    while not logs.empty(): logbox.insert('end',logs.get_nowait()+'\n'); logbox.see('end')
    app.after(250,update)

def close(): stop(); app.destroy()
app.protocol('WM_DELETE_WINDOW',close)
start(); update(); app.mainloop()
