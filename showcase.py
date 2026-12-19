"""Bundle the recorded demo and the full comparison in a single offline page."""
import html
from pathlib import Path
shell="""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>CartEdit · Interactive study</title>
<style>
*{box-sizing:border-box}body{margin:0;display:flex;flex-direction:column;height:100vh;height:100dvh;background:#f5f5ed;font:15px system-ui}
nav{padding:10px 16px;background:#103c34;display:flex;align-items:center;gap:8px;justify-content:center}
button{font:inherit;font-weight:600;cursor:pointer;border:1px solid #82a498;border-radius:9px;background:none;color:white;padding:9px 15px}
button[aria-pressed=true]{background:#d6f784;color:#103c34;border-color:#d6f784}
button:focus-visible{outline:3px solid #ffa64c;outline-offset:2px}
iframe{border:0;flex:1;width:100%;min-height:0}
@media(max-width:480px){nav{padding:8px}button{font-size:13px;padding:8px}}
</style>
<nav aria-label="Explore CartEdit">
<button aria-controls="demo" aria-pressed="true">12 recorded previews</button>
<button aria-controls="study" aria-pressed="false">894 contrast pairs</button>
</nav>
"""
for name,title,path in [('demo','Interactive basket preview','cartedit-demo.html'),('study','Compare all three models','scale-explorer.html')]:
    source=Path(path).read_text().replace('<a href=', '<a target="_blank" rel="noopener" href=')
    assert 'fetch(' not in source and 'PAIR_DATA' not in source
    hidden='hidden' if name=='study' else ''
    shell+=f'<iframe {hidden} id="{name}" title="{title}" srcdoc="{html.escape(source,quote=True)}"></iframe>\n'
shell+="""<script>
const tabs=document.querySelectorAll('nav button')
for(const tab of tabs)tab.onclick=()=>{
 for(const b of tabs){
  b.setAttribute('aria-pressed',String(tab===b))
  document.getElementById(b.getAttribute('aria-controls')).hidden=b!==tab
 }
}
</script></html>
"""
Path('CartEdit.html').write_text(shell)
