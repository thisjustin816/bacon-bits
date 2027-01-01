"""Cart report on SameBoy's own mappers and clock, on Color and monochrome."""
from pathlib import Path
import argparse,ctypes,random
from cart import place,ROMS,base,symbols
from libretro import SameBoy
a=argparse.ArgumentParser();a.add_argument('--core',type=Path,required=True);args=a.parse_args()
SIZE={'mbc5':64,'mbc3':32,'sram128':128}
for release,rom in ROMS.items():
 variant=base(release)
 for model in ('Game Boy Color','Game Boy'):
  p=SameBoy(args.core,rom,model=model);syms=symbols(rom)
  def row(y):v=p.vram();return ''.join(chr(t+32) if t<96 else '#' for t in v[0x1800+y*32:0x1814+y*32])
  def until(words):
   for _ in range(1500):
    if words in row(15):return p.tick(8)
    p.tick()
   raise AssertionError((variant,model,words,[row(y) for y in range(18)]))
  try:
   size=p.lib.retro_get_memory_size;size.argtypes=[ctypes.c_uint];size.restype=ctypes.c_size_t
   save=p.lib.retro_get_memory_data(0);count=SIZE[variant]*1024;assert size(0)==count,(variant,size(0))
   data=random.Random(3).randbytes(count);ctypes.memmove(save,data,count)
   p.tick(600)
   for _ in range(place(variant,'Report')):p.press('right');p.tick(20)
   assert p.read(syms['_selected_test'])[0]==place(variant,'Report')
   p.press('a');until('A: read save RAM');assert '8/8 good' in row(6) and ('Similar' if release==variant else 'None') in row(8),(row(6),row(8))
   p.press('a');p.tick(20);p.press('down');p.press('a');until('Nothing written')
   assert row(10)[11:19].strip()==f'All {SIZE[variant]}K',row(10)
   clock=row(12)[11:19].strip()
   if variant=='mbc3':assert clock in ('Found','Running','Unknown'),clock
   assert ctypes.string_at(save,count)==data,(variant,model,'save memory changed')
   assert not any(on for _,on in p.transitions),(variant,model,'the motor ran')
   p.image.save(Path('build')/f'sameboy-report-{release}-{"cgb" if "Color" in model else "dmg"}.png')
   print(f'SameBoy {release} {model}: 8/8 ROM banks, {SIZE[variant]} KB, save memory unchanged, motor off'+(f', clock {clock}' if variant=='mbc3' else ''))
  finally:p.close()
