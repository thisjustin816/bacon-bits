"""Shared PyBoy driver for suites that navigate the cartridge by its symbols."""
from pathlib import Path
import re,shutil,sys,tempfile
from pyboy import PyBoy
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'tools'))
from cards import CARDS
ROMS={'mbc5':ROOT/'build/bacon-bits.gbc','mbc3':ROOT/'build/mbc3/bacon-bits.gbc','sram128':ROOT/'build/mbc5-sram128/bacon-bits.gbc','mbc3_2m':ROOT/'build/mbc3-2m/bacon-bits.gbc','mbc5_8m':ROOT/'build/mbc5-8m/bacon-bits.gbc'}

# Each release's cards in browser order, and the place of one in it.
ORDER={'mbc5':CARDS['mbc5'],'mbc3':CARDS['mbc3'],'sram128':CARDS['sram128'],'mbc3_2m':CARDS['mbc3_large'],'mbc5_8m':CARDS['mbc5_large']}
def place(variant,name):return ORDER[variant].index(name)
def variant_of(rom):
 """The release a ROM belongs to, by its header's cartridge type and its size."""
 data=Path(rom).read_bytes();small={0x10:'mbc3',0x1b:'sram128'}.get(data[0x147],'mbc5')
 return next((large for large,name in BASE.items() if name==small and len(data)>0x20000),small)

# The release each large build adds its test data to.
BASE={'mbc3_2m':'mbc3','mbc5_8m':'mbc5'}
def base(variant):return BASE.get(variant,variant)

def symbols(rom):
 return {n:int(v,16) for n,v in re.findall(r'^DEF (\S+) (0x[\da-fA-F]+)$',Path(rom).with_suffix('.noi').read_text(),re.M)}

class Cart:
 """One fresh PyBoy instance on a private copy of the ROM, booted to the browser."""
 def __init__(self,rom,cgb=True,sound=False,variant=None):
  self.rom=Path(rom);self.order=ORDER[variant or variant_of(rom)];self.syms=symbols(rom);self.folder=tempfile.TemporaryDirectory()
  path=Path(self.folder.name)/'cart.gbc';shutil.copy(self.rom,path)
  self.p=PyBoy(str(path),window='null',sound_emulated=sound,cgb=cgb);self.p.set_emulation_speed(0);self.p.tick(240,True)
 def get(self,name,size=1):
  at=self.syms['_'+name];return int.from_bytes(bytes(self.p.memory[at:at+size]),'little')
 def tick(self,frames=1):self.p.tick(frames,True)
 def press(self,key,held=8,after=24):self.p.button_press(key);self.tick(held);self.p.button_release(key);self.tick(after)
 def hold(self,keys,frames):
  for key in keys:self.p.button_press(key)
  self.tick(frames)
  for key in keys:self.p.button_release(key)
 def tiles(self,y):return list(self.p.memory[0,0x9800+y*32:0x9814+y*32])
 def row(self,y):return ''.join(chr(t+32) if t<96 else '#' for t in self.p.memory[0,0x9800+y*32:0x9814+y*32])
 def text(self):return '\n'.join(self.row(y) for y in range(18))
 def go(self,name):
  """Move to a card by its label."""
  test=self.order.index(name)
  for _ in range(15):
   if self.get('selected_test')==test:return
   self.press('right')
  raise AssertionError(('Browser never reached',name))
 def preset(self,choice):
  """Open the selected test and pick preset 1-4; 0 keeps the current settings."""
  self.press('a');assert 'presets' in self.row(4),self.text()
  first=1 if 'Manual' in self.text() else 0
  for _ in range(choice-first if choice>=first else 4):self.press('down')
  self.press('a')
 def leave(self):
  """Open the return dialog with the four-button chord and choose Test menu."""
  self.hold(['a','b','start','select'],70);self.tick(30);self.press('down');self.press('a');self.tick(40)
 def close(self):self.p.stop(save=False);self.folder.cleanup()
