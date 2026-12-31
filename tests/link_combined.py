"""Run the original link behavior suites in the banked combined ROM."""
from pathlib import Path
import subprocess,shutil,sys,tempfile
from cart import place
ROOT=Path(__file__).resolve().parents[1]
d=ROOT/'build/combined-link';d.mkdir(exist_ok=True);(d/'build').mkdir(exist_ok=True)
shutil.copytree(ROOT/'vendor/link-sustain/tests',d/'tests',dirs_exist_ok=True)
shutil.copytree(ROOT/'vendor/link-sustain',d/'src',ignore=shutil.ignore_patterns('tests','Makefile'),dirs_exist_ok=True)
def patch(path,edits):
 """Apply each (old, new, count) edit, failing unless old occurs exactly count times,
 so a change to the vendored suite stops the run instead of skipping the edit."""
 text=path.read_text()
 for old,new,count in edits:
  assert text.count(old)==count,('Vendored suite changed; edit no longer applies',path.name,old,text.count(old),count)
  text=text.replace(old,new)
 path.write_text(text)
# The native suite's one instruction hook now points into ROM bank 2.
patch(d/'tests/paired.py',[('p.hook_register(0, syms["_begin_update"],','p.hook_register(syms["_begin_update"] >> 16, syms["_begin_update"] & 0xffff,',1)])
# The combined ROM shows the verdict as text on row 17, not as colored rows 2 and 3.
# Its pages end at Timing, and a stress test opens on the traffic page.
patch(d/'tests/features.py',[
 ('assert get("page") == 3','assert get("page") == 0',2),
 ('        press("right"); assert get("page") == 0\n','',1),
 ('screen_row(p, 2, 7)','screen_row(p, 17, 8)',2),
 ('has_color(screen_row(p, 3), is_red)',"verdict().startswith('FAIL')",4),
 ('has_color(screen_row(p, 3), is_green)',"verdict().startswith('PASS')",2),
 # The first B on a live link holds the picture and the next one stops it.
 ('press("b"); assert get("running") == 0','stop(); assert get("running") == 0',1),
 ('press("b"); press("start")','stop(); press("start")',2),
 ('\n    inject.sequence = -1\n',"\n    def stop():\n        while get('running'): press('b')\n    def verdict():return ''.join(chr(t+32).upper() if t<96 else '#' for t in p.memory[0,0x9a21:0x9a29])\n    inject.sequence = -1\n",1)])
with tempfile.TemporaryDirectory(prefix="bacon-link-") as temporary:
 source=Path(temporary)
 for name in ["src","tools","vendor"]:shutil.copytree(ROOT/name,source/name)
 for name in ['Makefile','VERSION']:shutil.copy(ROOT/name,source/name)
 subprocess.run(['make',f"AUTORUN={place('mbc5','Link')}",'PYTHON='+sys.executable],cwd=source,check=True)
 shutil.copy(source/'build/bacon-bits.gbc',d/'link-sustain.gbc')
 shutil.copy(source/'build/bacon-bits.noi',d/'link-sustain.noi')
for args in [['features.py'],['paired.py'],['paired.py','--stress']]:
 subprocess.run([sys.executable,'tests/'+args[0],*args[1:]],cwd=d,check=True)
print('Combined-ROM link feature and paired suites passed')
