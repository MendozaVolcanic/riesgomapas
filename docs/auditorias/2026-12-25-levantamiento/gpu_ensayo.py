"""Corre la e2e móvil con y sin GPU, sin tocar el repositorio: parcha launch()."""
import sys,time,threading,runpy,psutil,re,io,contextlib,os
modo=sys.argv[1]; os.chdir(sys.argv[2]); sys.path.insert(0,'tests')
import playwright.sync_api as PA
from playwright._impl._browser_type import BrowserType as BT
o=BT.launch
async def launch(self,**k):
    if modo=='gpu': k['args']=[*(k.get('args') or []),'--use-angle=d3d11','--enable-gpu','--ignore-gpu-blocklist']
    return await o(self,**k)
BT.launch=launch
with PA.sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(); print(modo,'dibujador:',pg.evaluate("()=>{const g=document.createElement('canvas').getContext('webgl');const e=g.getExtension('WEBGL_debug_renderer_info');return g.getParameter(e.UNMASKED_RENDERER_WEBGL)}")); b.close()
cpu={}; fin=False
def mide():
    yo=psutil.Process()
    while not fin:
        for q in yo.children(recursive=True):
            try: t=q.cpu_times(); cpu[(q.pid,q.create_time())]=t.user+t.system
            except psutil.Error: pass
        time.sleep(.5)
h=threading.Thread(target=mide); h.start(); t=time.time(); sys.argv=['tests/auditoria_e2e.py','--solo','movil']; buf=io.StringIO()
try:
    with contextlib.redirect_stdout(buf): runpy.run_path('tests/auditoria_e2e.py',run_name='__main__')
except SystemExit: pass
fin=True; h.join(); x=buf.getvalue()
print(modo,f'reloj {time.time()-t:.0f} s, CPU del navegador {sum(cpu.values()):.0f} s'); print('\n'.join(l for l in x.splitlines() if re.search(r'AUDITORÍA|ALTA|clic en|MEDIA',l)))
