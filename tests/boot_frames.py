"""From power-on, the header is either absent or whole on every frame."""
from pathlib import Path
import sys
from pyboy import PyBoy
from cart import ROMS
for rom in [Path(sys.argv[1])] if len(sys.argv)>1 else ROMS.values():
 for cgb in (True,False):
  p=PyBoy(str(rom),window='null',sound_emulated=False,cgb=cgb);p.set_emulation_speed(0);started=[]
  p.hook_register(0,0x100,started.append,1);frames=[]
  try:
   for _ in range(400):
    p.tick(1,True)
    if started:frames.append(p.screen.image.convert('RGB').crop((0,0,160,24)).tobytes())
   whole=frames[-1];first=frames.index(whole);assert first<120,first
   # Before it: one flat color, or what the boot ROM left there.
   for n,frame in enumerate(frames[:first]):
    assert len(set(zip(*[iter(frame)]*3)))==1 or frame==frames[0],(rom.parent.name,cgb,'Half-drawn header',n)
   assert all(frame==whole for frame in frames[first:]),(rom.parent.name,cgb,'Header changed after it was shown')
  finally:p.stop(save=False)
print('The header appears whole on every release, in color and monochrome')
