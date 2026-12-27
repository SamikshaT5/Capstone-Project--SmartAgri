"""Build the UI and run the entire local website on one port."""
import os, sys, subprocess, shutil, venv, webbrowser, threading, time, urllib.request, secrets
from pathlib import Path
ROOT=Path(__file__).resolve().parent
os.chdir(ROOT)

def run(args,cwd=ROOT): subprocess.run(args,cwd=cwd,check=True)
def main():
    npm=shutil.which('npm.cmd' if os.name=='nt' else 'npm')
    if not npm: raise SystemExit('Install Node.js LTS first (https://nodejs.org).')
    env=ROOT/'.venv'; py=env/('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not py.exists(): venv.EnvBuilder(with_pip=True).create(env)
    stamp=env/'requirements-installed.txt'; req=ROOT/'backend/requirements.txt'
    if not stamp.exists() or stamp.read_bytes()!=req.read_bytes():
        run([str(py),'-m','pip','install','-r',str(req)]);stamp.write_bytes(req.read_bytes())
    front=ROOT/'frontend'; lock=front/'package-lock.json'; mark=front/'node_modules/.installed-lock'
    if not mark.exists() or mark.read_bytes()!=lock.read_bytes():
        run([npm,'ci'],front);mark.write_bytes(lock.read_bytes())
    run([npm,'run','build'],front)
    if not (ROOT/'.env').exists():
        (ROOT/'.env').write_text('ADMIN_TOKEN='+secrets.token_urlsafe(32)+'\nFRONTEND_ORIGINS=http://127.0.0.1:8000,http://localhost:8000,http://localhost:5173\n')
    url='http://127.0.0.1:8000'
    def open_when_ready():
        for _ in range(60):
            try:
                with urllib.request.urlopen(url+'/api/health',timeout=1): pass
                webbrowser.open(url);return
            except OSError: time.sleep(1)
    print('Website:',url,flush=True)
    threading.Thread(target=open_when_ready,daemon=True).start()
    try: run([str(py),'-m','uvicorn','app.main:app','--host','127.0.0.1','--port','8000'],ROOT/'backend')
    except KeyboardInterrupt: pass
if __name__=='__main__':main()
