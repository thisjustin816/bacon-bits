"""Open every release entry on both CGB and DMG without automatic outputs."""
from pathlib import Path
from pyboy import PyBoy
from cart import ORDER,ROMS,base
from header import pyboy_header,vram_header
import re,tempfile,shutil
ROOT=Path(__file__).resolve().parents[1]
for release,rom in ROMS.items():
 variant=base(release)
 syms={n:int(v,16) for n,v in re.findall(r'^DEF (\S+) (0x[\da-fA-F]+)$',rom.with_suffix('.noi').read_text(),re.M)}
 for cgb in [True,False]:
  with tempfile.TemporaryDirectory() as td:
   for selected in range(len(ORDER[release])):
    f=Path(td)/f'{selected}.gbc';shutil.copy(rom,f);p=PyBoy(str(f),window='null',sound_emulated=False,cgb=cgb);p.set_emulation_speed(0)
    def press(k):p.button_press(k);p.tick(8,True);p.button_release(k);p.tick(24,True)
    def get(n):return p.memory[syms['_'+n]]
    def text():return '\n'.join(''.join(chr(t+32).upper() if t<96 else '#' for t in p.memory[0,0x9800+y*32:0x9814+y*32]) for y in range(18))
    try:
     p.tick(240,True)
     for _ in range(selected):press('right')
     name=ORDER[release][selected];assert get('selected_test')==selected;press('a');p.tick(90,True)
     if 'PRESETS' in text():press('a');p.tick(60,True)
     assert pyboy_header(p,cgb),(variant,cgb,selected,text())
     assert len(p.screen.image.convert('RGB').getcolors(65536))>=2,(variant,cgb,selected)
     if name=='Link':assert not get('running')
     if name in ('Rumble','Clock'):assert name.upper() in text()
     if name=='Audio':assert not get('tone_playing')
     if name=='Display':assert not get('display_running')
     if name=='SRAM':assert not get('ram_stage') and get('ram_banks')=={'mbc5':8,'mbc3':4,'sram128':16}[variant]
     if name=='Burn in':
      assert not get('burn_running');press('select');assert ('RTC' in text() and 'MOTOR' not in text()) if variant=='mbc3' else ('NONE' in text() and 'MOTOR FR' not in text()) if variant=='sram128' else 'MOTOR FR' in text()
     if name=='Cart LED':assert not get('led_active')
     if name=='Flicker':assert not get('flicker_running')
     if name=='Printer':assert 'PRINTER' in text() and get('prn_state')==0
     if name=='Slowdown':assert 'SLOWDOWN' in text() and not get('slow_running')
     if name=='Big ROM':assert 'BIG ROM' in text() and 'NOT RUN' in text()
     if name=='Report':assert 'CART REPORT' in text() and 'NOT READ' in text()
     if name=='Infrared':assert not get('ir_running') and ('NO CGB IR PORT' in text() if not cgb else 'INFRARED' in text())
     p.screen.image.save(ROOT/'build'/f'variant-{release}-{cgb}-{selected}.png')
    finally:p.stop(save=False)
  print(f'{release} {"CGB" if cgb else "DMG"}: all {len(ORDER[release])} routes use the shared UI; outputs and destructive tests remain stopped')
