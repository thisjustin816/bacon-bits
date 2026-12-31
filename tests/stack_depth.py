"""Measure how deep the stack grows and keep it clear of static WRAM.

GBDK starts the stack at $E000 and static WRAM ends at s__HEAP_END. After boot
the suite fills the gap between them with $A5, runs every instrument, and
finds the lowest byte that changed. tools/check_build.py holds static WRAM
below STACK_FLOOR, and this suite requires the measured stack to stay above it.
"""
import argparse,json,re
from pathlib import Path
from cart import ORDER,Cart,ROMS,ROOT,base
a=argparse.ArgumentParser();a.add_argument('--variant',choices=list(ROMS));a.add_argument('--rom',type=Path);args=a.parse_args()
FLOOR=int(re.search(r'^STACK_FLOOR=(0x[\da-f]+)',(ROOT/'tools/check_build.py').read_text(),re.M)[1],16)
FILL=0xa5
results={}
for variant in ROMS:
 if args.variant and args.variant!=variant:continue
 for cgb in [True,False]:
  c=Cart(args.rom or ROMS[variant],cgb=cgb)
  try:
   heap=c.syms['s__HEAP_END'];sp=c.p.register_file.SP
   assert heap<sp<=0xe000,(hex(heap),hex(sp))
   # Leave the live frames above SP alone.
   c.p.memory[heap:sp-32]=[FILL]*(sp-32-heap)
   def opened(title):assert title in c.row(4),(title,c.text())
   def leave():c.leave();assert c.get('selected_test')<len(ORDER[variant])
   c.go('Platform');c.press('a',after=120);opened('Platform');c.press('select');c.press('right');c.press('a');c.press('b',after=60);leave()
   c.go('Link');c.press('a',after=60);c.press('a',after=60);opened('Link');c.press('down');c.press('right');c.press('start',after=90)
   for _ in range(4):c.press('right')
   c.press('a');c.press('select');c.press('b');c.press('start',after=40);leave()
   c.go('Report');c.press('a',after=30);opened('Cart report')
   for _ in range(800):
    if 'A: read' in c.row(15):break
    c.tick(2)
   c.tick(8);c.press('a');c.press('down');c.press('a',after=700);assert 'Nothing written' in c.row(15),c.text()
   c.press('select');c.press('select');c.press('b',after=40)
   for name in ('Rumble','Clock'):
    if name in c.order:c.go(name)
   if base(variant)=='mbc3':c.preset(1);opened('Clock');c.press('a',after=200);c.press('select');c.press('a',after=40);c.press('b',after=40)
   elif base(variant)=='mbc5':c.press('a',after=90);opened('Rumble');c.press('start',after=120);c.press('start',after=40);leave()
   c.go('Audio');c.preset(4);opened('Audio');c.press('a',after=120);c.press('select');c.press('right');c.press('select');c.press('b',after=40)
   c.go('Buttons');c.preset(1);opened('Buttons');c.hold(['up','right'],30);c.tick(20);leave()
   c.go('Display');c.preset(1);opened('Display');c.press('a',after=90);c.press('right',after=90);c.press('b',after=30);c.press('b',after=40)
   c.go('SRAM');c.preset(2);opened('SRAM');c.press('a');c.press('down');c.press('a')
   for _ in range(1000):
    if 'SRAM result' in c.text():break
    c.tick(8)
   assert 'SRAM result' in c.text(),c.text()
   c.press('b');c.press('b',after=40)
   c.go('Burn in');c.preset(4);opened('Burn in');c.press('a',after=600);c.press('b',after=40);c.press('b',after=40)
   if 'Cart LED' in c.order:c.go('Cart LED');c.press('a',after=30);opened('Cart LED');c.press('a',after=30);c.press('a',after=150);c.press('b',after=40)
   c.go('Infrared');c.press('a',after=30);opened('Infrared')
   if cgb:c.press('down');c.press('a',after=30);c.press('a',after=150)
   c.press('b',after=40)
   c.go('Flicker');c.preset(1);opened('Flicker');c.press('a',after=120);c.press('b',after=10);c.press('b',after=60)
   c.go('Printer');c.preset(1);opened('Printer');c.press('a',after=60);c.press('select');c.press('a',after=60);c.press('b',after=40)
   c.go('Slowdown');c.preset(3);opened('Slowdown');c.press('a',after=120);c.press('b',after=30);c.press('start');c.press('a',after=60);leave()
   if base(variant)!=variant:c.go('Big ROM');c.press('a',after=30);opened('Big ROM');c.press('a',after=700);c.press('select');c.press('right');c.press('b',after=40)
   gap=bytes(c.p.memory[heap:sp-32])
   lowest=heap+next((i for i,b in enumerate(gap) if b!=FILL),len(gap))
   name=f'{variant}-{"cgb" if cgb else "dmg"}'
   results[name]={'stack_start':hex(sp),'lowest_write':hex(lowest),'depth':sp-lowest,'static_end':hex(heap)}
   print(name,results[name],flush=True)
   assert lowest>FLOOR,(name,'Stack reached the static WRAM floor',hex(lowest),hex(FLOOR))
  finally:c.close()
(ROOT/'build/stack-depth.json').write_text(json.dumps(results,indent=1)+'\n')
deepest=max(r['depth'] for r in results.values())
print(f'Deepest stack {deepest} bytes; floor {hex(FLOOR)} leaves {min(int(r["lowest_write"],16) for r in results.values())-FLOOR} bytes spare')
